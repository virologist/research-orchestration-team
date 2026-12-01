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
