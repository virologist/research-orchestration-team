#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rot.py — Research Orchestration Toolkit（科研编排团统一 CLI 入口）

一条命令完成过去需要照抄 18 行清单的重复确定性操作，并落盘结构化证据：

    python3 scripts/rot.py check      全部门禁逐条独立 rc + 证据报告
    python3 scripts/rot.py verify     文档 ↔ 仓库实际 全量差集（发布契约第 5 条脚本化）
    python3 scripts/rot.py selftest   超时策略注入式负例自测
    python3 scripts/rot.py sample     对真实任务产出跑 A1–A9 断言
    python3 scripts/rot.py feedback   反馈记录完整性 / 规则膨胀 / 认可样例状态
    python3 scripts/rot.py roadmap    打印工作地图摘要
    python3 scripts/rot.py report     汇总最近一次检查报告与四种状态
    python3 scripts/rot.py observe    真实运行观测：计划 vs 实到对账 + 4 metrics 采集情况

纪律：
  - 逐条独立取 rc，绝不把多条命令串成一条只看整体 rc（沙箱截断会伪装成全绿）。
  - 跳过（SKIP）不计入通过，状态标「尚未验证」。
  - rc≠0/1 先查命令、路径、参数，不直接归因为门禁失效。
  - 语义与价值判断不进自动断言；程序只登记人工确认点。

退出码：0 通过 / 1 校验失败 / 2 文件不存在 / 3 参数缺失。
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

MARKERS = ("workmap.json", ".codebuddy-plugin")
S = "skills/research-orchestration-workflow/scripts"
PLATFORM_STEPS = {"Checkout", "Setup Python", "Set up job", "Post Setup Python",
                  "Post Checkout", "Complete job"}
REPORT_DIR = Path(".harness-runs/verify")


def find_root(start: Path | None = None) -> Path | None:
    """向上逐层探测包根，禁用 parents[N] 硬索引（跨平台布局差异会 IndexError）。"""
    p = (start or Path(__file__).resolve()).absolute()
    for cand in [p, *p.parents]:
        if all((cand / m).exists() for m in MARKERS):
            return cand
    return None


def git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


# ── 门禁注册表：与 workmap.json 的 gates.static / structural 一一对应 ──────
GATES: list[tuple[str, list[str], int]] = [
    ("manifest_check", ["scripts/manifest_check.py"], 0),
    ("manifest_check_selftest", ["scripts/manifest_check_selftest.py"], 0),
    ("protocol_envelope", [f"{S}/protocol_check.py", "envelope"], 0),
    ("protocol_conflict", [f"{S}/protocol_check.py", "conflict"], 0),
    ("protocol_integration", [f"{S}/protocol_check.py", "integration"], 0),
    ("protocol_check_selftest", [f"{S}/protocol_check_selftest.py"], 0),
    ("phase_normalization", ["scripts/test_phase_normalization.py"], 0),
    ("harness_eval", ["scripts/harness_eval.py"], 0),
    ("harness_eval_selftest", ["scripts/harness_eval_selftest.py"], 0),
    ("routing_eval", ["scripts/routing_eval.py"], 0),
    ("routing_eval_selftest", ["scripts/routing_eval_selftest.py"], 0),
    ("vendor_core", ["tests/test_vendor_core.py"], 0),
    ("state_ceilings", ["tests/test_state_ceilings.py"], 0),
    ("state_io_guards", ["tests/test_state_io_guards.py"], 0),
    ("lead_source_of_truth", ["tests/test_lead_source_of_truth.py"], 0),
    ("state_runtime_sequencing", ["tests/test_state_runtime_sequencing.py"], 0),
    ("state_file_robustness", ["tests/test_state_file_robustness.py"], 0),
    ("observe_spawn_ledger", ["tests/test_observe_and_spawn_ledger.py"], 0),
    ("lead_member_coverage", ["tests/test_team_lead_member_coverage.py"], 0),
    ("topic_scoring_edge", [f"{S}/topic_scoring.py", "--topic", "边界探针",
                             "--originality", "11", "--feasibility", "7",
                             "--value-density", "9", "--data-availability", "7",
                             "--competition", "6", "--cognition", "8",
                             "--resource-fit", "7", "--sustainability", "7"], 1),
    ("workmap_check", ["scripts/workmap_check.py"], 0),
    ("workmap_check_selftest", ["scripts/workmap_check.py", "--self-test"], 0),
    ("sample_check_selftest", ["scripts/sample_check.py", "--self-test"], 0),
    ("feedback_check", ["scripts/rot.py", "feedback"], 0),
]

# check 流之外的独立门禁（各自有独立 CI step / 独立子命令，不在 GATES 串行流内）。
# 登记在此处是为了让「门禁全集」在一处可派生——workmap_check.py 的 W9 由
# GATES ∪ OUTSIDE_GATES 派生期望集合，避免出现「workmap 登记了但代码里查不到」
# 的幽灵门禁（与团队规模 6→8→12 三次漏同步同族：登记处与实现处脱钩）。
OUTSIDE_GATES: list[str] = [
    "rot_verify",   # scripts/rot.py verify —— 文档 ↔ 仓库全量差集核对（V0–V11）
]

# 慢门禁单独给更长超时：批量串行时 IO 竞争会让耗时长命令撞上默认阈值，
# 产生「超时假失败」（实测 manifest_check_selftest 单独 138s / 批量 240s+ 被判 rc=137）。
# 超时依然不算通过（rc=137 → 尚未验证），只是不再因阈值过紧误伤慢门禁。
SLOW_TIMEOUTS = {"manifest_check_selftest": 900, "harness_eval_selftest": 900}
DEFAULT_TIMEOUT = 240
SLOW_GATES = {"manifest_check_selftest", "harness_eval_selftest"}


def timeout_policy_errors(source: str | None = None) -> list[str]:
    """静态校验「慢门禁超时策略」未被削弱。source 可注入，供 --self-test 用。

    只做 AST 字面量读取与语义断言，零 IO、不执行被测代码；返回问题列表，空 = 合格。
    """
    src = source if source is not None else Path(__file__).read_text(encoding="utf-8")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [f"源码无法解析: {e}"]
    consts: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in ("SLOW_TIMEOUTS", "DEFAULT_TIMEOUT"):
                    try:
                        consts[t.id] = ast.literal_eval(node.value)
                    except ValueError:
                        return [f"{t.id} 不是字面量常量，无法静态校验"]
    errs: list[str] = []
    default = consts.get("DEFAULT_TIMEOUT")
    slow = consts.get("SLOW_TIMEOUTS")
    if not isinstance(default, int) or default < 240:
        errs.append("DEFAULT_TIMEOUT 缺失或低于 240s 基线")
    if not isinstance(slow, dict) or not slow:
        errs.append("SLOW_TIMEOUTS 缺失或为空（慢门禁会重新撞上统一阈值）")
    elif SLOW_GATES - set(slow):
        errs.append(f"慢门禁未被超时策略覆盖：{sorted(SLOW_GATES - set(slow))}")
    elif isinstance(default, int) and any(v <= default for v in slow.values()):
        errs.append("慢门禁超时未大于 DEFAULT_TIMEOUT（批量 IO 竞争下仍会假失败）")
    # 语义红线：超时与 --fast 跳过都不得计为通过。
    # 断言缩到目标分支区块取文（全文扫会被另一分支的合法「尚未验证」掩护，FM-R1-04 同族）；
    # 用行级正则锚定，避免命中本函数/自检 cases 里的同名字符串字面量（锚点命中自身定义）。
    def branch(start_pat: str, end_pat: str) -> str:
        m = re.search(start_pat, src, re.M)
        if not m:
            return ""
        e = re.search(end_pat, src[m.end():], re.M)
        return src[m.start(): m.end() + (e.start() if e else 0)]

    to_blk = branch(r"^[ \t]+except subprocess\.TimeoutExpired:[ \t]*$", r"^def ")
    if '"status": "尚未验证"' not in to_blk:
        errs.append("超时分支不再标「尚未验证」（可能把超时当成通过）")
    fast_blk = branch(r"^[ \t]+if fast and name in slow:[ \t]*$", r"^[ \t]+continue[ \t]*$")
    if '"status": "尚未验证"' not in fast_blk or "不计入通过" not in fast_blk:
        errs.append("--fast 跳过项不再标「尚未验证」（可能把跳过当成通过）")
    return errs


def run_cmd(root: Path, args: list[str], timeout: int | None = None) -> dict:
    """执行一条命令，独立取 rc，返回结构化证据。"""
    timeout = DEFAULT_TIMEOUT if timeout is None else timeout
    rel = args[0]
    f = root / rel
    if not f.is_file():
        return {"rc": 2, "duration_s": 0.0, "status": "尚未验证",
                "evidence": f"文件不存在：{rel}", "cmd": "python3 " + " ".join(args)}
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, *args], cwd=root, capture_output=True,
                           text=True, timeout=timeout)
        dur = round(time.time() - t0, 2)
        lines = [x.strip() for x in (p.stdout + "\n" + p.stderr).splitlines() if x.strip()]
        tail = " | ".join(lines[-3:])[:400]
        return {"rc": p.returncode, "duration_s": dur, "cmd": "python3 " + " ".join(args),
                "evidence": tail,
                "evidence_sha256": hashlib.sha256((p.stdout + p.stderr).encode("utf-8", "replace")).hexdigest()[:16]}
    except subprocess.TimeoutExpired:
        return {"rc": 137, "duration_s": round(time.time() - t0, 2),
                "status": "尚未验证", "evidence": f"TIMEOUT >{timeout}s（未执行完，不算通过）",
                "cmd": "python3 " + " ".join(args)}


def _run_host_guard(root: Path, json_only: bool = False) -> None:
    """check 前置接入宿主接管看门狗（R2 修复，2026-11-16）。

    背景：宿主（WorkBuddy ExpertPluginService）会分钟级反复删除包根
    settings.json（11-15 / 11-16 跨会话实测 5+ 次），C12 判红连锁导致
    19/22 或 21/22 NOT GREEN。此处先 detect/repair/report，再跑门禁。

    加载纪律：以路径加载 host_guard.py（runpy），不假设包结构；guard
    自身故障（文件缺失 / 语法错误 / 运行异常）只打印警告不阻断 check
    ——修复工具不能变成新的单点故障。GATES 列表、超时策略、输出格式
    均不受本函数影响。
    """
    guard_path = root / "scripts" / "host_guard.py"
    if not guard_path.is_file():
        if not json_only:
            print("[host-guard] 警告：scripts/host_guard.py 不存在，跳过接管预检")
        return
    try:
        import runpy
        guard = runpy.run_path(str(guard_path))
        rc, msg = guard["run_guard"](root)
        if not json_only:
            print(msg)
            if rc == 1:
                print("[host-guard] 警告：settings.json 修复失败，后续 C12 可能判红")
    except Exception as exc:  # guard 故障不得阻断 check 主流程
        if not json_only:
            print(f"[host-guard] 警告：看门狗加载/执行失败（{type(exc).__name__}: {exc}），"
                  "继续执行门禁")


def cmd_check(root: Path, fast: bool = False, json_only: bool = False) -> int:
    report = {"schema": "rot-check-report/v1",
              "timestamp": datetime.now().isoformat(timespec="seconds"),
              "root": str(root), "git_head": git(root, "rev-parse", "--short", "HEAD"),
              "mode": "fast" if fast else "full", "items": [], "summary": {}}
    if not json_only:
        print("=== rot.py check · 全仓门禁逐条独立执行 ===")
    # 前置宿主接管预检：settings.json 被宿主删除时先自愈，避免 C12 连锁判红
    _run_host_guard(root, json_only=json_only)
    slow = {"manifest_check_selftest", "harness_eval_selftest"}
    ok = True
    for name, args, expected in GATES:
        if fast and name in slow:
            item = {"id": name, "expected_rc": expected, "rc": None, "status": "尚未验证",
                    "evidence": "--fast 跳过（未执行，不计入通过）", "cmd": "python3 " + " ".join(args),
                    "duration_s": 0.0}
            report["items"].append(item)
            if not json_only:
                print(f"[SKIP] {name:<30} 尚未验证（--fast）")
            continue
        r = run_cmd(root, args, timeout=SLOW_TIMEOUTS.get(name, DEFAULT_TIMEOUT))
        r.update({"id": name, "expected_rc": expected})
        r["status"] = "自动验证通过" if r["rc"] == expected else "自动验证未通过"
        if r["rc"] not in (0, 1) and r["rc"] is not None:
            r["status"] = "尚未验证"  # rc=2/3/127/137 先查命令，不算门禁失败
        report["items"].append(r)
        ok &= (r["status"] == "自动验证通过")
        if not json_only:
            mark = "OK " if r["status"] == "自动验证通过" else "BAD"
            print(f"[{mark}] {name:<30} rc={str(r['rc']):<3} 期望={expected:<2} "
                  f"{r['duration_s']:>6.1f}s  {r['evidence'][:95]}")
    passed = sum(1 for x in report["items"] if x["status"] == "自动验证通过")
    skipped = sum(1 for x in report["items"] if x["status"] == "尚未验证")
    report["summary"] = {"total": len(GATES), "passed": passed, "skipped": skipped,
                         "failed": len(GATES) - passed - skipped, "all_green": ok and skipped == 0,
                         "note": "结构化门禁通过 ≠ 任务产出质量通过；A10/A11 与 CK 人工确认点仍需人工复核"}
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    (out / "latest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    (out / f"report-{stamp}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if not json_only:
        print(f"\n汇总：{passed} 自动验证通过 / {report['summary']['failed']} 未通过 / {skipped} 尚未验证")
        print(f"结构化证据已落盘：{out / 'latest.json'}")
        print("RESULT: " + ("ALL GREEN" if report["summary"]["all_green"] else "NOT GREEN"))
    return 0 if report["summary"]["all_green"] else 1


def ck_line(lines: list[str], code: str, cond: bool, msg: str) -> bool:
    lines.append(f"[{'OK ' if cond else 'BAD'}] {code} {msg}")
    return cond


def cmd_selftest(root: Path) -> int:
    """注入式负例：破坏统一 CLI 的超时策略，断言静态校验逐条判红。"""
    full = Path(__file__).read_text(encoding="utf-8")
    # 切掉自检函数自身再注入，否则锚点可能命中 cases 里的字面量 → 静默 no-op 误报门禁失效。
    # 用行级正则定位（字符串字面量中的同名片段不处于行首，不会被命中）。
    m1 = re.search(r"^def cmd_selftest\(", full, re.M)
    m2 = re.search(r"^def cmd_verify\(", full, re.M)
    src = (full[:m1.start()] + full[m2.start():]) if m1 and m2 and m2.start() > m1.start() else full
    cases = [
        ("清空慢门禁超时表", 'SLOW_TIMEOUTS = {"manifest_check_selftest": 900, "harness_eval_selftest": 900}',
         "SLOW_TIMEOUTS = {}", "SLOW_TIMEOUTS 缺失或为空"),
        ("慢门禁超时降到默认阈值", '"manifest_check_selftest": 900',
         '"manifest_check_selftest": 240', "未大于 DEFAULT_TIMEOUT"),
        ("超时被当成通过", '"status": "尚未验证", "evidence": f"TIMEOUT',
         '"status": "自动验证通过", "evidence": f"TIMEOUT', "超时分支不再标「尚未验证」"),
        ("--fast 跳过被当成通过", '"evidence": "--fast 跳过（未执行，不计入通过）"',
         '"evidence": "--fast 已通过"', "--fast 跳过项不再标「尚未验证」"),
    ]
    print("=== rot.py selftest · 超时策略注入式负例 ===")
    ok = True
    for label, anchor, mutated, expect in cases:
        if anchor not in src:
            print(f"[BAD] {label:<24} 锚点未命中（注入静默 no-op）")
            ok = False
            continue
        errs = timeout_policy_errors(src.replace(anchor, mutated, 1))
        hit = any(expect in e for e in errs)
        print(f"[{'OK ' if hit else 'BAD'}] {label:<24} 期望命中「{expect}」；实际 {errs[:2]}")
        ok &= hit
    base = timeout_policy_errors(src)
    ok &= not base
    print(f"[{'OK ' if not base else 'BAD'}] 未注入的正例应零错误；实际 {base}")
    print("SELFTEST: " + ("ALL GREEN" if ok else "FAILED"))
    return 0 if ok else 1


def v4_set_check(wm: dict, steps: list[str], platform_steps: set[str]) -> tuple[bool, str]:
    """R4：V4 从「数量巧合」升级为 step↔gate 双向集合相等断言。

    背景（审计 R4 / 数字巧合盲区）：旧 V4 只判 `gates_n == expect_n`（CI 有效
    step 数 == workmap 登记 gate 数）。曾出现 25 step − 2 平台 = 23 == 登记
    23 而判绿，但集合并不对应（protocol 三子门禁共用一个 step、两个 heredoc
    smoke step 无独立 gate）——增删 step 时仍会再次假绿。本函数改为三条断言：

      1. CI 有效 step 集合 == ci_step_map 键集合（新增/改名/删除 step 立即红）；
      2. ci_step_map 映射的真实 gate 集合 == workmap.gates 登记全集（漏登/多登红）；
      3. 每个 step 的映射非空、无重复 gate（映射本身结构合法）。

    `@smoke:` 前缀的值是 heredoc 冒烟 step 的辅助标签，不计入登记 gate 集合。
    返回 (是否全过, 单行诊断)，诊断里保留数量信息供人读，但数量不参与判定。
    """
    mapped: dict = wm.get("ci_step_map")
    if not isinstance(mapped, dict) or not mapped:
        return False, "V4 FAIL: workmap.json 缺 ci_step_map（R4 集合映射契约未登记）"

    eff_steps = set(steps) - set(platform_steps)
    map_keys = set(mapped.keys())
    only_ci = sorted(eff_steps - map_keys)      # CI 有、映射无 → 新增/改名 step 未登记
    only_map = sorted(map_keys - eff_steps)     # 映射有、CI 无 → 删除 step 未同步

    registered = (set(wm.get("gates", {}).get("static", []))
                  | set(wm.get("gates", {}).get("structural", []))
                  | set(wm.get("gates", {}).get("documentation", [])))
    flat = [g for gs in mapped.values() for g in gs]
    real_gates = {g for g in flat if not str(g).startswith("@smoke:")}
    only_reg = sorted(registered - real_gates)  # 登记有、映射无 → gate 无 CI step 盯防
    only_mapg = sorted(real_gates - registered)  # 映射有、登记无 → 幽灵 gate

    bad_shape = sorted(k for k, gs in mapped.items()
                       if not isinstance(gs, list) or not gs
                       or len(gs) != len(set(gs)))

    ok = not (only_ci or only_map or only_reg or only_mapg or bad_shape)
    if ok:
        n_smoke = len(flat) - len(real_gates)
        return True, (f"CI step↔gate 集合双向相等：{len(eff_steps)} step / "
                      f"{len(real_gates)} gate（+{n_smoke} smoke 标签）"
                      f"——新增/改名/删 step 或 gate 漂移均会判红")
    bits = []
    if only_ci: bits.append(f"CI 有映射无 {only_ci}")
    if only_map: bits.append(f"映射有 CI 无 {only_map}")
    if only_reg: bits.append(f"登记有映射无 {only_reg}")
    if only_mapg: bits.append(f"映射有登记无 {only_mapg}")
    if bad_shape: bits.append(f"映射结构非法 {bad_shape}")
    return False, "V4 FAIL: " + "；".join(bits)


def v11_count_check(root: Path, rd: str,
                    measured: dict[str, tuple[int, int]] | None = None,
                    disk_overrides: dict[str, str] | None = None,
                    ) -> tuple[bool, str]:
    """V11：当前态计数一致性——README 声明值 ↔ 脚本实测值。

    背景（审计 P1-3）：本仓库 README 到处写死「manifest 94 项 / routing 51 项 /
    protocol 37 项 / selftest 31 条」这类计数。这些数字**只靠人记**，没有任何门禁
    盯着——脚本增删用例后 README 不改，全部门禁照样绿，用户读到的是过期数字。
    这与「团队规模 6→8→12 三次漏同步分发描述」是同一类病：声明处与实现处脱钩。

    本函数做两件事：
      1. 实测：对每个计数项跑对应脚本，从输出里抓 `N/M` 标记取 N；
      2. 比对：在 README 的**当前态段落**（「门禁体系现状」）里找对应声明，与实测值比对。

    三个作用域纪律（FM-R1-04 同族：断言前提需先界定范围）：
      - 只在「门禁体系现状」段落里找声明——「版本历史」段引用旧数字属合法历史描述，
        全文扫会把合法记录误判为口径矛盾；
      - 抓 `N/M` 标记时按**每个探针指定的取法**取——各脚本输出里 frac 的含义不同
        （protocol envelope 的 37/37 主套件在前、12/12 legacy fixture 回归在后；
        routing selftest 的 51/51 是它内部跑被测脚本的结果、12/12 才是自身用例数），
        统一取第一个或最后一个都会取错；
      - 脚本 rc≠0 / 找不到标记一律判红——不能因为「测不出来」就放行。

    `measured` 参数（P1-3 测试加速）：可选注入 `{probe_key: (n, m)}` 实测结果，
    用于负例测试复用一次全量探针的结果。不传则照常跑子脚本。**只在测试里用**——
    生产路径（cmd_verify）永远不传，避免「注入假实测值绕过门禁」的口子。
    注入值仍要过「n == m 自洽」与 README 声明比对两道关，不能凭空放行。

    `disk_overrides` 参数（声明位探针的测试注入口，2026-12-04）：声明位探针读的
    是 CONTRIBUTING / WORKMAP / agents / SKILL 等**磁盘文件**而非传入的 `rd`——
    若负例测试只篡改 `rd`，探针读磁盘原文件仍然全绿，负例「误绿」且全量探针被
    无辜连坐红（实测踩过）。注入口形态 `{相对路径字符串: 虚拟文件内容}`，探针
    读声明位时优先取注入值、缺路径再落磁盘。**只在测试里用**——生产路径
    （cmd_verify）永远不传，语义与 `measured` 相同：注入不能替探针放行，
    只能替「读文件」这一步提供虚拟素材，比对逻辑原样生效。

    返回 (是否全过, 单行诊断)。
    """
    # ── 探针定义 ──────────────────────────────────────────────────────
    # (键, 展示名, 命令, 取 frac 的方式, README 声明模板)
    #   frac 取法：("first",) 取首个 frac；("last",) 取末个 frac；("max",) 取分子最大者
    #
    #   声明模板的 `{0}`/`{1}` = N/M。README 里同一数字有两种写法：
    #     表格段：`信封 **37**`（单个加粗数字）
    #     命令清单段：`冲突仲裁 5/5`（N/M 形式）
    #   命令清单段的 N/M 形式更稳定（与脚本输出同构、可机器比对），
    #   故模板一律用 N/M，并把比对范围放在「健康检查」命令清单区块内。
    probes: list[tuple[str, str, list[str], tuple, str]] = [
        ("routing", "routing_eval", ["scripts/routing_eval.py"], ("max",),
         "路由结构一致性 R1-R6"),
        ("protocol_env", "protocol envelope",
         [f"{S}/protocol_check.py", "envelope"], ("first",),
         "v2.4 主套件 37 + legacy 12"),
        ("protocol_conf", "protocol conflict",
         [f"{S}/protocol_check.py", "conflict"], ("first",), "冲突仲裁 {0}/{1}"),
        ("protocol_int", "protocol integration",
         [f"{S}/protocol_check.py", "integration"], ("first",), "集成仿真 {0}/{1}"),
        # 模板必须带**专属上下文词**：README 里同形 N/M 不止一处
        # （manifest 与 harness 都是「N/N 条行为均符合预期」，protocol selftest 是
        # 「N/N 全过」），裸 `{0}/{1}` 会在自身声明被删后误命中别人的同形数字 →
        # 假绿（P1-3 测试 B4 实锤：删掉 protocol 的 14/14 后仍判绿，因为它匹配到了
        # harness 的 14/14）。每项都锚定到各自脚本名 / 独有措辞，杜绝交叉命中。
        ("manifest_st", "manifest selftest",
         ["scripts/manifest_check_selftest.py"], ("last",),
         "manifest_check_selftest.py        # 注入式负例自测：{0}/{1} 条行为均符合预期"),
        ("harness_st", "harness selftest",
         ["scripts/harness_eval_selftest.py"], ("last",),
         "harness_eval_selftest.py          # harness 注入式负例自测：{0}/{1} 条行为均符合预期"),
        ("routing_st", "routing selftest",
         ["scripts/routing_eval_selftest.py"], ("last",),
         "routing_eval_selftest.py          # 路由注入式负例自测: {0}/{1} PASS"),
        ("protocol_st", "protocol selftest",
         [f"{S}/protocol_check_selftest.py"], ("last",),
         "协议注入式负例自测 {0} 条（{0}/{1} 全过）"),
    ]

    # 比对范围：README「健康检查」命令清单区块（机器可读的 N/M 形式）
    # + 「门禁体系现状」段（表格里的 **N** 形式）
    try:
        cur = rd[rd.index("## 门禁体系现状"):rd.index("## 适用场景")]
    except ValueError:
        cur = ""
    try:
        cmdblk = rd[rd.index("# 3. 健康检查"):rd.index("> **validate_expert.py 的已知限制**")]
    except ValueError:
        cmdblk = ""

    frac_re = re.compile(r"(\d+)\s*/\s*(\d+)")
    bad: list[str] = []
    details: list[str] = []
    for key, label, cmd, pick, tmpl in probes:
        if measured is not None and key in measured:
            n, m = (str(x) for x in measured[key])
        else:
            try:
                r = subprocess.run(["python3", *cmd], cwd=str(root),
                                   capture_output=True, text=True, timeout=900)
            except (OSError, subprocess.TimeoutExpired) as e:
                bad.append(f"{label} 实测失败({type(e).__name__})")
                continue
            out = r.stdout + r.stderr
            if r.returncode != 0:
                bad.append(f"{label} 脚本 rc={r.returncode}")
                continue
            fracs = frac_re.findall(out)
            if not fracs:
                bad.append(f"{label} 输出中找不到 N/M 计数标记")
                continue
            mode = pick[0]
            if mode == "first":
                n, m = fracs[0]
            elif mode == "last":
                n, m = fracs[-1]
            else:                               # max：取分子最大者（子集干扰）
                n, m = max(fracs, key=lambda p: int(p[0]))
        if n != m:
            bad.append(f"{label} 自报 {n}//{m} 不自洽")
            continue
        needle = tmpl.format(n, m)
        # 模板里带 {0}/{1} → 要求 README 出现该 N/M；否则是固定文案探针，
        # 另用「实测数字 + 上下文词」去比对（表格里的 **N** 形式）
        if "{0}" in tmpl:
            if needle not in cmdblk:
                bad.append(f"{label} 实测 {n} 项，README 命令清单未找到「{needle}」")
                continue
        else:
            # 表格形式：找 `**N**` 且与上下文关键词同现
            pat = re.compile(rf"\*\*{re.escape(n)}\*\*[^|\n]*")
            hits = [m.group(0) for m in pat.finditer(cur)]
            if not hits:
                bad.append(f"{label} 实测 {n} 项，README 当前态段落未找到「**{n}**」")
                continue
        details.append(f"{label}={n}")

    # 成员数：真值源 = manifest members[]；README 声明在「团队成员」段的表格行数
    try:
        plug = json.loads((root / ".codebuddy-plugin/plugin.json").read_text(encoding="utf-8"))
        n_members = len(plug.get("members", []))
    except (OSError, json.JSONDecodeError):
        n_members = -1
    if n_members < 0:
        bad.append("成员数真值源读取失败")
    else:
        try:
            mem_sec = rd[rd.index("## 团队成员"):rd.index("## 核心工作流")]
        except ValueError:
            mem_sec = ""
        # 成员表行数 = 以 `|` 开头且含中文职责描述的数据行（排除表头/分隔行）
        rows = [l for l in mem_sec.splitlines()
                if l.strip().startswith("|")
                and not re.match(r"^\|[\s\-:|]+\|$", l.strip())
                and "角色" not in l]
        if len(rows) != n_members:
            bad.append(f"成员数实测 {n_members}，README「团队成员」表实列 {len(rows)} 行——"
                       f"成员增删未同步人读视图")
        else:
            details.append(f"members={n_members}")

    # CI 门禁 step 数：真值源 = workflow 的非平台 step 数，README 声明在当前态段落
    try:
        wf = (root / ".github/workflows/validate.yml").read_text(encoding="utf-8")
        steps = [l.strip()[8:] for l in wf.splitlines() if l.strip().startswith("- name:")]
        n_steps = len(set(steps) - PLATFORM_STEPS)
    except OSError:
        n_steps = -1
        wf_text = ""
    else:
        wf_text = wf
    if n_steps < 0:
        bad.append("CI step 数读取失败")
    else:
        if f"**{n_steps} 个门禁 step**" not in cur:
            bad.append(f"CI 门禁 step 实测 {n_steps}，README 当前态段落未找到"
                       f"「**{n_steps} 个门禁 step**」")
        else:
            details.append(f"ci_steps={n_steps}")

    # ── 声明位探针（V11 盲区收编，2026-12-04 内测轮 P1）──────────────────
    # 背景：内测实测 7 处「当前态」计数漂移全部落在 V11 原扫描范围之外——
    # 结构树注释、CONTRIBUTING、WORKMAP、成员 MD、SKILL.md。V11 原设计只盯
    # README「门禁体系现状」段 +「健康检查」命令清单段，这些声明位漏检。
    # 本段把 5 个门禁计数在 7 个声明位的存在性收进自动探针，锚串全部由
    # 真值源（GATES / OUTSIDE_GATES / workmap gates / PLATFORM_STEPS）派生，
    # 禁魔数：门禁增删后锚串自动跟随，漂移在 verify 即红。
    # 注意：这 7 处声明写的是**总数口径**（24 门禁 / 25 step / 20 静态），
    # 与上面 10 项探针的「单项计数」互补，二者合起来才是完整覆盖。
    # 口径（与 workmap.json gates 分组对齐，W9 派生同源）：
    #   check 总数   = len(GATES)（check 流串行门禁，含 4 条结构自测与 feedback）
    #   文档差集     = OUTSIDE_GATES（rot_verify，CI 第 25 个 step）
    #   静态 20      = GATES 中非结构检查者；结构 4 = manifest/protocol/workmap/sample
    #                  四个 selftest + workmap_check——分组真值源是 workmap gates，
    #                  此处只做「代码表 vs workmap 登记」交叉自检，不自造分组。
    ov = disk_overrides or {}
    try:
        wm_text = ov.get("workmap.json") or (root / "workmap.json").read_text(encoding="utf-8")
        wm_data = json.loads(wm_text)
        g = wm_data["gates"]
        n_static = len(set(g["static"]))
        n_struct = len(set(g["structural"]))
        n_doc = len(set(g["documentation"]))
        n_total_wm = len(set(g["static"]) | set(g["structural"]) | set(g["documentation"]))
        n_check = len(GATES)
        n_total = n_check + len(OUTSIDE_GATES)   # check 流 24 + verify 1 = 25
    except (OSError, json.JSONDecodeError, KeyError):
        n_static = n_struct = n_doc = n_total_wm = n_check = n_total = -1
    if n_total < 0:
        bad.append("workmap gates 分组读取失败（声明位探针无真值源）")
    else:
        # 交叉自检：代码注册表与 workmap 登记数必须同源一致，不一致先红这里
        if n_total != n_total_wm:
            bad.append(f"门禁真值源自相矛盾：GATES∪OUTSIDE_GATES = {n_total} 条 "
                       f"≠ workmap gates 全集 {n_total_wm} 条")
        # 7 个声明位 × 期望锚串（锚串与当前文档实际措辞逐字对应）
        decl_sites: list[tuple[str, Path, list[str]]] = [
            ("README 结构树 validate.yml 注释", root / "README.md", [
                f"{n_total} 门禁 step（{n_static} 静态 + {n_struct} 结构 + {n_doc} 文档差集"]),
            ("CONTRIBUTING CI step 声明", root / "CONTRIBUTING.md", [
                f"CI 共 {n_total} 个门禁 step（{n_static} 静态 + {n_struct} 结构"]),
            ("CONTRIBUTING check 推荐语", root / "CONTRIBUTING.md", [
                f"一条命令跑完 {n_check} 条门禁（含第 {n_check} 条 feedback_check）"]),
            ("WORKMAP check 命令注释", root / "WORKMAP.md", [
                f"{n_static} 条静态门禁 + {n_struct} 条结构检查"]),
            ("release-engineer.md 发布硬证明", root / "agents/release-engineer.md", [
                f"rot.py check`（{n_check} 门禁）"]),
            ("team-lead.md 验证段", root / "agents/research-orchestration-team-team-lead.md", [
                f"一条命令复跑 {n_check} 条门禁"]),
            ("SKILL.md 统一 CLI 行", root / "skills/research-orchestration-workflow/SKILL.md", [
                f"rot.py check`（{n_check} 条门禁"]),
        ]
        for site, path, needles in decl_sites:
            rel = path.relative_to(root).as_posix()
            # README 走传入的 `rd`（与上面 10 项探针同素材，负例经 rd 注入即可测）；
            # 其余文件读磁盘，测试经 disk_overrides 注入虚拟素材。优先级：overrides > rd > 磁盘。
            try:
                text = ov.get(rel) or (rd if rel == "README.md" else path.read_text(encoding="utf-8"))
            except OSError:
                bad.append(f"声明位不可读: {path.name}")
                continue
            hits = [nd for nd in needles if nd not in text]
            if hits:
                bad.append(f"{site} 未找到「{hits[0]}」——门禁计数漂移或措辞变动未同步")
            else:
                details.append(f"decl:{site.split()[0]}")

    if bad:
        return False, "V11 FAIL: " + "；".join(bad)
    return True, (f"当前态计数与脚本实测一致（{len(details)} 项："
                  f"{', '.join(details)}）——版本历史段旧数字已豁免")


def cmd_verify(root: Path) -> int:
    """文档 ↔ 仓库实际 全量差集核对：把 README 发布契约第 5 条变成程序检查。"""
    print("=== rot.py verify · 全量文档差集核对（FM-R2-07 根治项）===")
    lines: list[str] = []
    ok = True
    tp_errs = timeout_policy_errors()
    ok &= ck_line(lines, "V0", not tp_errs,
                  f"统一 CLI 慢门禁超时策略未被削弱 {tp_errs or 'OK'}")
    rd = (root / "README.md").read_text(encoding="utf-8")
    cb = (root / "CONTRIBUTING.md").read_text(encoding="utf-8")
    ch = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    wm = json.loads((root / "workmap.json").read_text(encoding="utf-8"))

    tests = sorted(p.name for p in (root / "tests").glob("*.py"))
    miss = [n for n in tests if n not in rd or n not in cb]
    ok &= ck_line(lines, "V1", not miss, f"tests/ {len(tests)} 个文件均在 README 结构树与 CONTRIBUTING 命令清单 {miss or 'OK'}")

    scripts = sorted(p.name for p in (root / "scripts").glob("*.py"))
    miss2 = [n for n in scripts if n not in rd]
    ok &= ck_line(lines, "V2", not miss2, f"scripts/ {len(scripts)} 个脚本均在 README 结构树 {miss2 or 'OK'}")

    core = ["workmap.json", "WORKMAP.md", "feedback/RULES.md", "feedback/RECORDS.jsonl",
            "test-prompts.json"]
    miss3 = [n for n in core if n.split("/")[-1] not in rd and n not in rd]
    ok &= ck_line(lines, "V3", not miss3, f"新增核心交付物均在 README 登记 {miss3 or 'OK'}")

    wf = (root / ".github/workflows/validate.yml").read_text(encoding="utf-8")
    steps = [l.strip()[8:] for l in wf.splitlines() if l.strip().startswith("- name:")]
    v4_ok, v4_msg = v4_set_check(wm, steps, PLATFORM_STEPS)
    ok &= ck_line(lines, "V4", v4_ok, v4_msg)

    v1 = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    v2 = json.loads((root / ".codebuddy-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    m = re.search(r"> \*\*版本\*\*：([\d.]+)", rd)
    ok &= ck_line(lines, "V5", v1 == v2 == m.group(1) == wm["version"],
                  f"四处版本一致 {v1}/{v2}/{m.group(1) if m else '?'}/{wm['version']}")

    hist = [tuple(int(x) for x in mm.groups()) for mm in
            re.finditer(r"- \*\*v(\d+)\.(\d+)\.(\d+)\*\*", rd)]
    ok &= ck_line(lines, "V6", hist == sorted(hist) and f"## [{v1}]" in ch,
                  f"README 版本历史 {len(hist)} 条严格升序；CHANGELOG 有 [{v1}] 段")

    st = (root / "docs/harness-iteration-loop.md").read_text(encoding="utf-8")
    ok &= ck_line(lines, "V7", "起始状态" in st and "FM-R2-07" in st,
                  "状态文件 §10 入口轮次与最新失败模式已登记")

    le = (root / "skills/research-orchestration-workflow/references/LEARNING.md").read_text(encoding="utf-8")
    ok &= ck_line(lines, "V8", "FM-R2-07" in le and (root / "feedback/RECORDS.jsonl").is_file(),
                  "LEARNING 回流与结构化反馈记录均在位")

    ok &= ck_line(lines, "V9", "5. **全量文档差集核对" in rd,
                  "README 发布契约第 5 条在位（本命令即其实现）")

    cmds = [l for l in cb.splitlines() if l.startswith("python3 ")]
    # 只在「命令清单区块」内检查旧计数；版本历史里引用旧数字属合法历史描述，
    # 全文扫会把合法记录误判为口径矛盾（FM-R1-04 同族：验收前提需先界定范围）。
    try:
        blk = rd[rd.index("# 3. 健康检查"):rd.index("> **validate_expert.py 的已知限制**")]
    except ValueError:
        blk = ""
    ok &= ck_line(lines, "V10", "rot.py check" in cb and len(cmds) >= 18 and bool(blk)
                  and "集成仿真 10/10" in blk and "协议注入式负例自测 14 条" in blk
                  and "9/9" not in blk,
                  f"统一入口在 CONTRIBUTING、本地命令 {len(cmds)} 条、命令清单区块计数口径无矛盾")

    v11_ok, v11_msg = v11_count_check(root, rd)
    ok &= ck_line(lines, "V11", v11_ok, v11_msg)

    for l in lines:
        print("  " + l)
    print("VERIFY: " + ("ALL GREEN" if ok else "FAILED"))
    return 0 if ok else 1


VALID_TYPES = {"tool_fix", "program_check", "accepted_example", "long_term_rule", "single_request"}
VALID_STATUS = {"自动验证通过", "AI 评估通过", "人工确认通过", "尚未验证", "archived"}
REQUIRED_FIELDS = ("id", "type", "source", "evidence", "conversion", "check", "status", "created")

# ── F7 授权锚点护栏 ──────────────────────────────────────────────────────────
# 原 F7 一刀切禁止认可样例状态行写「人工确认通过」，防的是 AI 自盖人工确认章。
# 2026-11-30 用户明示授权代裁 EX/TP 后，需要一条「有据可查」的合法路径：
#   状态行标人工确认通过时，必须携带一个 RECORDS.jsonl 里真实存在的
#   single_request + 人工确认通过 记录 id（如 FB-20261130-01）。
# 无锚点 / 锚点类型不符 / 锚点不存在仍 FAIL —— 原防护强度不降，只开了审计路径。
CONFIRM_ANCHOR_RE = re.compile(r"FB-\d{8}-\d{2}")
# 只读状态值的开头（沿用原 F7 语义）：正文里「未标人工确认通过」这类否定陈述
# 不得被误判成已确认——必须状态值开头就是该标签才算。
CONFIRMED_STATUS_RE = re.compile(r"^\*\*状态\*\*：\s*\*{0,2}人工确认通过([^\n]*)", re.M)


def accepted_confirmation_errors(samples: list[tuple[str, str]], records: list[dict]) -> list[str]:
    """F7 纯函数：校验样例「人工确认通过」状态是否有真实用户授权锚点。

    - samples: [(样例文件名, 全文), ...]
    - records: RECORDS.jsonl 解析后的记录列表
    - 返回问题列表，空 = 合格。零 IO、可注入，供独立负例测试直接调用。
    """
    authorized = {
        r.get("id") for r in records
        if r.get("type") == "single_request" and r.get("status") == "人工确认通过"
    }
    errs: list[str] = []
    for name, text in samples:
        m = CONFIRMED_STATUS_RE.search(text)
        if not m:
            continue  # 状态值开头不是「人工确认通过」→ 原样放行，不算冒充
        ids = set(CONFIRM_ANCHOR_RE.findall(m.group(1)))
        if not ids:
            errs.append(f"{name}: 状态行标人工确认通过但无授权锚点 id")
        elif not (ids & authorized):
            errs.append(
                f"{name}: 授权锚点 {sorted(ids)} 不在 RECORDS 的 single_request/人工确认通过 记录中"
            )
    return errs


def cmd_feedback(root: Path) -> int:
    """反馈记录完整性与规则膨胀检查（F1–F8）。"""
    print("=== rot.py feedback · 反馈记录与规则膨胀检查 ===")
    lines: list[str] = []
    ok = True
    p = root / "feedback/RECORDS.jsonl"
    if not p.is_file():
        print("  [BAD] F1 RECORDS.jsonl 不存在")
        return 1
    recs = []
    bad = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            recs.append(r)
            if any(k not in r for k in REQUIRED_FIELDS):
                bad.append(f"line {i} 缺字段")
        except json.JSONDecodeError as e:
            bad.append(f"line {i} 非法 JSON: {e}")
    ok &= ck_line(lines, "F1", not bad, f"{len(recs)} 条记录字段齐全 {bad or 'OK'}")
    ids = [r.get("id") for r in recs]
    ok &= ck_line(lines, "F2", len(ids) == len(set(ids)), "id 唯一")
    ok &= ck_line(lines, "F3", all(r.get("type") in VALID_TYPES for r in recs),
                  "type 均在白名单（工具修复/程序检查/认可样例/长期规则/单次要求）")
    ok &= ck_line(lines, "F4", all(r.get("status") in VALID_STATUS for r in recs),
                  "status 均为四种状态之一或 archived")

    missing = [f"{r['id']}->{r['check']}" for r in recs
               if r.get("type") in ("tool_fix", "program_check", "long_term_rule")
               and (not r.get("check") or not (root / r["check"]).is_file())]
    ok &= ck_line(lines, "F5", not missing, f"承接检查路径真实存在 {missing or 'OK'}")

    cap = int(re.search(r"(\d+)", wm_rule_cap(root)).group(1))
    active = [r for r in recs if r.get("type") == "long_term_rule" and r.get("status") != "archived"]
    ok &= ck_line(lines, "F6", len(active) <= cap, f"长期规则 {len(active)}/{cap} 条，未超上限")

    ex = sorted((root / "feedback/accepted").glob("*.md"))
    shape_ok = all(all(k in f.read_text(encoding="utf-8") for k in
                       ("来源与证据", "为什么算好", "可复跑", "状态")) for f in ex)
    # F7：授权锚点校验（替代原「一刀切禁标」）。无锚点/锚点无效仍 FAIL，防护不降。
    conf_errs = accepted_confirmation_errors(
        [(f.name, f.read_text(encoding="utf-8")) for f in ex], recs
    )
    ok &= ck_line(lines, "F7", len(ex) >= 3 and shape_ok and not conf_errs,
                  f"认可样例 {len(ex)} 个、四段结构齐全、人工确认均有真实授权锚点 {conf_errs or 'OK'}")

    ru = (root / "feedback/RULES.md").read_text(encoding="utf-8")
    ok &= ck_line(lines, "F8", all(k in ru for k in ("工具修复", "程序检查", "认可样例", "文字规则", "上限 24 条")),
                  "RULES.md 转化优先级与上限在位")
    for l in lines:
        print("  " + l)
    print("FEEDBACK: " + ("ALL GREEN" if ok else "FAILED"))
    return 0 if ok else 1


def wm_rule_cap(root: Path) -> str:
    d = json.loads((root / "workmap.json").read_text(encoding="utf-8"))
    return d["feedback"]["rule_cap"]


def cmd_roadmap(root: Path) -> int:
    d = json.loads((root / "workmap.json").read_text(encoding="utf-8"))
    print(f"工作地图 {d['version']} · {d['purpose']}")
    print("\n任务：")
    for t in d["tasks"]:
        print(f"  {t['id']} {t['name']:<14} 阶段 {'→'.join(t['phases']):<28} "
              f"验收 {','.join(t['acceptance']):<22} 人工点 {','.join(t['human_gates']) or '—'}")
    print("\n人工确认点（程序不代替）：")
    for k, v in d["human_gates"].items():
        print(f"  {k:<10} {v['when']} → {v['what']}（{v['skippable']}）")
    print("\n状态：" + " / ".join(d["status_labels"]))
    return 0


def cmd_observe(root: Path, workspace: str, task_id: str | None,
                json_out: str | None) -> int:
    """真实运行观测（P0-1）：把已跑过的运行变成可证伪的数据。

    只读——不改任何状态文件、不动他团产物。缺字段 rc=1 并如实报「未采集」，
    不用 0 冒充；工作区/任务不存在 rc=2，不静默返回空。
    """
    import importlib.util
    obs_path = root / "scripts" / "observe.py"
    if not obs_path.is_file():
        print(f"❌ 观测模块不存在: {obs_path}", file=sys.stderr)
        return 2
    spec = importlib.util.spec_from_file_location("rot_observe", obs_path)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:
        print(f"❌ 观测模块加载失败: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    ws = Path(workspace).expanduser().resolve()
    if not ws.is_dir():
        print(f"❌ 工作区不存在: {ws}", file=sys.stderr)
        return 2

    rd = mod.runs_dir(ws)
    if not rd.is_dir():
        print(f"❌ 该工作区没有 .harness-runs/ 运行记录: {rd}", file=sys.stderr)
        print("   （真实运行产物落在项目工作区，不在专家包内）", file=sys.stderr)
        return 2

    if task_id:
        td = rd / task_id
        if not td.is_dir():
            print(f"❌ 任务目录不存在: {td}", file=sys.stderr)
            return 2
        result = mod.scan_task(td)
        result = {"workspace": str(ws), "mode": "task", **result}
    else:
        result = mod.scan_workspace(ws)
        result = {"mode": "workspace", **result}

    # 缺字段判定：4 metrics 未采全，或计划成员未交付 → rc=1（如实报，不粉饰）
    gaps: list[str] = []
    if task_id:
        if result["metrics_missing"]:
            gaps.append("metrics 未采全: " + ", ".join(result["metrics_missing"]))
        if result["missing_members"]:
            gaps.append("计划已派但未交付: " + ", ".join(result["missing_members"]))
    else:
        s = result["summary"]
        if s["planned_but_undelivered"]:
            gaps.append(f"计划已派但未交付合计 {s['planned_but_undelivered']} 项")
        if s["tasks_with_state"] == 0:
            gaps.append("无任务带状态文件，观测面为空")

    payload = {**result, "gaps": gaps}
    if json_out:
        out = Path(json_out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        print(f"✅ 观测结果已落盘: {out}")
    else:
        _print_observe(payload)
    return 1 if gaps else 0


def _print_observe(p: dict) -> None:
    """人类可读渲染（不依赖 JSON 输出路径，便于直接看）。"""
    if p.get("mode") == "task":
        print(f"=== 观测 · 任务 {p['task_id']} ===")
        print(f"  工作区     : {p['workspace']}")
        print(f"  状态       : {p['status']} / phase={p['phase']} / turn={p['turn']}")
        print(f"  状态文件   : {'有' if p['state_exists'] else '缺失（未采集）'}")
        m = p.get("metrics")
        print(f"  4 metrics  : {json.dumps(m, ensure_ascii=False) if m else 'null（未 finish / 未采集）'}")
        if p["metrics_missing"]:
            print(f"    ⚠️ 未采集: {', '.join(p['metrics_missing'])}")
        print(f"  计划成员   : {', '.join(p['planned_members']) or '—（无 COLLAPSE 计划记录）'}")
        print(f"  实际交付   : {', '.join(p['delivered_members']) or '—'}")
        if p["missing_members"]:
            print(f"    ❌ 派了未交付: {', '.join(p['missing_members'])}")
        if p["unexpected_members"]:
            print(f"    ℹ️ 未在计划内: {', '.join(p['unexpected_members'])}")
        print(f"  spawn 账本 : {p['spawn_ledger_entries']} 条"
              + (f"（{', '.join(p['spawned_members'])}）" if p["spawned_members"] else "（未启用）"))
        if p["foreign_members"]:
            print(f"  他团成员   : {', '.join(sorted(p['foreign_members']))}（只读，未改动）")
    else:
        s = p["summary"]
        print(f"=== 观测 · 工作区 {p['workspace']} ===")
        print(f"  任务目录   : {s['task_count']}（带状态 {s['tasks_with_state']}，"
              f"带 metrics {s['tasks_with_metrics']}，带 spawn 账本 {s['tasks_with_spawn_ledger']}）")
        print(f"  ROT 成员   : {len(s['rot_member_ids'])} 名 / {s['rot_artifact_files']} 文件 "
              f"→ {', '.join(s['rot_member_ids']) or '—'}")
        print(f"  他团成员   : {len(s['foreign_member_ids'])} 名 / {s['foreign_artifact_files']} 文件"
              f"（只读，未改动）")
        print(f"  计划未交付 : {s['planned_but_undelivered']} 项")
    if p.get("gaps"):
        print("  ⚠️ 观测缺口（rc=1，如实上报，不补造）:")
        for g in p["gaps"]:
            print(f"     - {g}")


def cmd_report(root: Path) -> int:
    p = root / REPORT_DIR / "latest.json"
    if not p.is_file():
        print("尚未生成检查报告，请先跑 python3 scripts/rot.py check")
        return 2
    r = json.loads(p.read_text(encoding="utf-8"))
    print(f"最近报告 {r['timestamp']} · HEAD {r['git_head']} · 模式 {r['mode']}")
    for label in ("自动验证通过", "自动验证未通过", "尚未验证"):
        items = [x["id"] for x in r["items"] if x["status"] == label]
        print(f"  {label}: {len(items)}" + (f"  {items}" if label != "自动验证通过" else ""))
    print("  人工确认通过: 0（本工具无权标注；A10/A11 与 CK 点须由用户确认）")
    print("  证据文件: " + str(p))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="科研编排团统一 CLI 入口",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="全仓门禁逐条独立 rc + 结构化证据落盘")
    c.add_argument("--fast", action="store_true", help="跳过两条耗时 selftest（标尚未验证，不计通过）")
    c.add_argument("--json-only", action="store_true", help="只落盘，不打印明细")
    sub.add_parser("verify", help="文档 ↔ 仓库实际 全量差集核对")
    sub.add_parser("selftest", help="统一 CLI 超时策略注入式负例自测")
    s = sub.add_parser("sample", help="对真实任务产出跑 A1–A9 断言")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--json", dest="json_out")
    sub.add_parser("feedback", help="反馈记录完整性与规则膨胀检查")
    sub.add_parser("roadmap", help="打印工作地图摘要")
    sub.add_parser("report", help="汇总最近检查报告的四种状态")
    ob = sub.add_parser("observe", help="真实运行观测：计划 vs 实到对账 + 4 metrics 采集情况")
    ob.add_argument("--workspace", required=True, help="项目工作区根（运行产物所在处）")
    ob.add_argument("--task-id", default=None, help="只观测单个任务；缺省则扫描整个工作区")
    ob.add_argument("--json", dest="json_out", default=None, help="以 JSON 落盘")
    a = ap.parse_args()
    root = find_root()
    if root is None:
        print("❌ 未找到包根（workmap.json + .codebuddy-plugin）", file=sys.stderr)
        return 2
    if a.cmd == "check":
        return cmd_check(root, fast=a.fast, json_only=a.json_only)
    if a.cmd == "verify":
        return cmd_verify(root)
    if a.cmd == "selftest":
        return cmd_selftest(root)
    if a.cmd == "feedback":
        return cmd_feedback(root)
    if a.cmd == "roadmap":
        return cmd_roadmap(root)
    if a.cmd == "report":
        return cmd_report(root)
    if a.cmd == "observe":
        return cmd_observe(root, a.workspace, a.task_id, a.json_out)
    if a.cmd == "sample":
        rd = Path(a.run_dir).resolve()
        if not rd.is_dir():
            print(f"❌ 产出目录不存在：{rd}", file=sys.stderr)
            return 2
        args = ["scripts/sample_check.py", "--run-dir", str(rd)]
        if a.json_out:
            args += ["--json", str(Path(a.json_out).resolve())]
        r = run_cmd(root, args)
        print(r["evidence"])
        return 0 if r["rc"] == 0 else 1
    return 3


if __name__ == "__main__":
    sys.exit(main())
