#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_observe_and_spawn_ledger.py —— P0-1 观测层 + P0-3 token 口径的注入式负例自测

覆盖：
  A. observe.py 纯函数：产出分类、计划抽取、跨团队归属
  B. observe.py 端到端：任务/工作区扫描、缺字段如实上报
  C. log_spawn.py：白名单拦截、账本落盘、缺产物 rc=3
  D. state_io：tokens_used 未上报 = null（不冒充 0）、status 只读无副作用

纪律：本文件**自包含**——不依赖本机私有环境、不依赖仓库外的真实工作区，
所有夹具在临时目录里现造（沿用本包「测试自包含」铁律）。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_IO = ROOT / "skills/research-orchestration-workflow/scripts/state_io.py"
OBSERVE = ROOT / "scripts/observe.py"
LOG_SPAWN = ROOT / "scripts/log_spawn.py"

_passed = 0
_failed: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    global _passed
    if cond:
        _passed += 1
        print(f"  [OK ] {name}")
    else:
        _failed.append(f"{name}: {detail}")
        print(f"  [FAIL] {name}  {detail}")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_state_io(*args: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(STATE_IO), *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


# ── A. observe.py 纯函数 ────────────────────────────────────────────────────
def test_observe_pure() -> None:
    print("\n[A] observe.py 纯函数")
    obs = load_module(OBSERVE, "rot_observe_pure")

    # A1 成员产出识别：两种合法命名
    check("A1a spawn__ 形态识别",
          obs.classify_artifact(Path("spawn__methodological-reviewer.md"))
          == "methodological-reviewer")
    check("A1b taskid__ 形态识别",
          obs.classify_artifact(Path("T-20261127-003__consistency-auditor.md"))
          == "consistency-auditor")
    # A2 非成员产出必须被排除（这是首轮误判「他团 138 文件」的根因）
    for bad in ("task_package.md", "cp-007.md", "R1_ADOPTED.md",
                "ALIGN_ACK.md", "interventions.md", "notes.md"):
        check(f"A2 非成员产出被排除 {bad}",
              obs.classify_artifact(Path(bad)) is None)
    # A3 计划成员抽取（含 [stats] 后缀归一）
    st = {"notes": [{"phase": "COLLAPSE",
                      "note": "COLLAPSE: 6 members (a-b, c[stats], d); serial only"}]}
    planned = obs.planned_members(st)
    check("A3 计划成员抽取+去括号", planned == ["a-b", "c", "d"], str(planned))
    # A4 非 COLLAPSE 阶段备注不当作计划
    check("A4 非 COLLAPSE 备注不抽计划",
          obs.planned_members({"notes": [{"phase": "EXECUTE", "note": "x members (a)"}]}) == [])
    # A5 计划抽取失败时返回空而非猜
    check("A5 无计划记录返回空（不补造）", obs.planned_members({}) == [])
    # A6 跨团队归属：白名单外必须算他团
    check("A6 ROT 成员在白名单内", "methodological-reviewer" in obs.ROT_MEMBER_IDS)
    check("A6 他团成员不在白名单", "literature-scout" not in obs.ROT_MEMBER_IDS)
    check("A6 白名单成员数=12", len(obs.ROT_MEMBER_IDS) == 12,
          str(len(obs.ROT_MEMBER_IDS)))


# ── B. observe.py 端到端 ───────────────────────────────────────────────────
def make_task(base: Path, task_id: str, *, planned: str | None,
              delivered: list[str], metrics: dict | None,
              spawn: list[str] | None = None, foreign: list[str] | None = None) -> Path:
    td = base / ".harness-runs" / task_id
    td.mkdir(parents=True, exist_ok=True)
    notes = []
    if planned:
        notes.append({"ts": "2026-12-01T00:00:00", "phase": "COLLAPSE", "note": planned})
    state = {
        "version": 1, "task_id": task_id, "created_at": "2026-12-01T00:00:00",
        "updated_at": "2026-12-01T01:00:00", "status": "running",
        "abort_reason": None, "phase": "EXECUTE", "turn": 3,
        "checkpoints": [], "perception": {},
        "budget": {"turns_used": 3, "turns_max": 30, "tokens_used": None,
                   "tokens_max": 200000, "max_time_sec": 1800,
                   "started_at": "2026-12-01T00:00:00", "failures": 0,
                   "max_failures": 5},
        "notes": notes, "metrics": metrics,
    }
    (td / "_state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    for m in delivered:
        (td / f"{task_id}__{m}.md").write_text(f"# {m}\n", encoding="utf-8")
    for m in foreign or []:
        (td / f"{task_id}__{m}.md").write_text(f"# {m}\n", encoding="utf-8")
    if spawn:
        lines = [json.dumps({"ts": "2026-12-01T00:00:01", "task_id": task_id,
                             "member": m, "agent_task_id": f"agent-{m}",
                             "subagent_type": "general-purpose",
                             "spawn_file": str(td / f"spawn__{m}.md")},
                            ensure_ascii=False) for m in spawn]
        (td / "spawn_manifest.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return td


def test_observe_e2e() -> None:
    print("\n[B] observe.py 端到端")
    obs = load_module(OBSERVE, "rot_observe_e2e")
    # 用真实 ROT 成员 ID 做夹具：归属判定按 12 ID 白名单执行，
    # 用假名会被正确地判成「他团成员」——那正是 B9 要验的行为。
    A, Bm, Cm = "methodological-reviewer", "consistency-auditor", "synthesis-integrator"
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        make_task(base, "T-001",
                  planned=f"COLLAPSE: 3 members ({A}, {Bm}, {Cm})",
                  delivered=[A], metrics=None,
                  spawn=[A], foreign=["literature-scout"])
        make_task(base, "T-002", planned=None,
                  delivered=[Bm], metrics={"success_rate": 1,
                  "avg_tool_calls_per_task": 5, "retries_per_task": 0,
                  "next_actions_presence_rate": 1.0})

        res = obs.scan_workspace(base)
        s = res["summary"]
        check("B1 任务数正确", s["task_count"] == 2, str(s["task_count"]))
        check("B2 带状态任务数", s["tasks_with_state"] == 2)
        check("B3 带 metrics 任务数", s["tasks_with_metrics"] == 1)
        check("B4 带 spawn 账本任务数", s["tasks_with_spawn_ledger"] == 1)

        t1 = res["tasks"][0]
        check("B5 计划成员被抽出", t1["planned_members"] == [A, Bm, Cm],
              str(t1["planned_members"]))
        check("B6 实到成员正确", t1["delivered_members"] == [A],
              str(t1["delivered_members"]))
        check("B7 派了未交付被识别", t1["missing_members"] == [Bm, Cm],
              str(t1["missing_members"]))
        check("B8 metrics 未采全被列出",
              set(t1["metrics_missing"]) == set(obs.METRIC_KEYS))
        check("B9 他团成员被区分", list(t1["foreign_members"]) == ["literature-scout"],
              str(list(t1["foreign_members"])))
        check("B9b 计划里的非白名单成员不得算 ROT 实到",
              "alpha" not in t1["delivered_members"])
        check("B10 spawn 账本被读取", t1["spawn_ledger_entries"] == 1)

        t2 = res["tasks"][1]
        check("B11 无计划记录时不猜", t2["planned_members"] == [])
        check("B12 无计划则无未交付误报", t2["missing_members"] == [])
        check("B13 metrics 齐全则无缺口", t2["metrics_missing"] == [])

        # B14 工作区不存在 → exists=False，不抛异常
        empty = obs.scan_workspace(base / "nope")
        check("B14 不存在的工作区优雅返回", empty["exists"] is False)


# ── C. log_spawn.py ────────────────────────────────────────────────────────
def test_log_spawn() -> None:
    print("\n[C] log_spawn.py")
    ls = load_module(LOG_SPAWN, "rot_log_spawn")
    check("C1 member 白名单接受合法值", ls.validate_member("methodological-reviewer"))
    check("C2 member 白名单拒绝路径穿越", not ls.validate_member("../evil"))
    check("C3 member 白名单拒绝斜杠", not ls.validate_member("a/b"))
    check("C4 member 白名单拒绝大写", not ls.validate_member("Alpha"))
    check("C5 task_id 白名单接受合法值", ls.validate_task_id("T-20261127-003"))
    check("C6 task_id 白名单拒绝 ..", not ls.validate_task_id("../../etc"))
    check("C7 task_id 白名单拒绝斜杠", not ls.validate_task_id("a/b"))

    with tempfile.TemporaryDirectory() as td:
        rd = Path(td) / "run"
        # C8 非法 member → rc=2
        p = subprocess.run([sys.executable, str(LOG_SPAWN), str(rd), "T-001",
                            "../evil", "agent-x"], capture_output=True, text=True)
        check("C8 非法 member rc=2", p.returncode == 2, f"rc={p.returncode}")
        # C9 非法 task_id → rc=2
        p = subprocess.run([sys.executable, str(LOG_SPAWN), str(rd), "../x",
                            "alpha", "agent-x"], capture_output=True, text=True)
        check("C9 非法 task_id rc=2", p.returncode == 2, f"rc={p.returncode}")
        # C10 装配产物缺失 → rc=3 但账本仍留痕
        p = subprocess.run([sys.executable, str(LOG_SPAWN), str(rd), "T-001",
                            "alpha", "agent-x"], capture_output=True, text=True)
        check("C10 缺产物 rc=3", p.returncode == 3, f"rc={p.returncode}")
        mf = rd / "spawn_manifest.jsonl"
        check("C11 缺产物仍留痕", mf.is_file() and mf.read_text().count("\n") == 1)
        # C12 产物齐备 → rc=0
        (rd / "spawn__alpha.md").write_text("# x\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(LOG_SPAWN), str(rd), "T-001",
                            "alpha", "agent-y"], capture_output=True, text=True)
        check("C12 产物齐备 rc=0", p.returncode == 0, f"rc={p.returncode}")
        lines = [json.loads(l) for l in mf.read_text().splitlines() if l.strip()]
        check("C13 账本累计 2 条", len(lines) == 2, str(len(lines)))
        check("C14 账本字段齐全",
              all(set(e) == {"ts", "task_id", "member", "agent_task_id",
                             "subagent_type", "spawn_file"} for e in lines))


# ── D. state_io：tokens 口径 + status 只读 ──────────────────────────────────
def test_state_io_tokens_and_status() -> None:
    print("\n[D] state_io tokens 口径 + status 只读")
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        # D1 init 后 tokens_used 必须是 null（不是 0）
        rc, _ = run_state_io("init", "--task-id", "T-TOK", "--workspace", str(ws))
        check("D1 init rc=0", rc == 0, f"rc={rc}")
        sp = ws / ".harness-runs" / "T-TOK" / "_state.json"
        st = json.loads(sp.read_text(encoding="utf-8"))
        check("D2 init 后 tokens_used=null", st["budget"]["tokens_used"] is None,
              repr(st["budget"]["tokens_used"]))

        # D3 旧文件（tokens_used=0）读出后归一为 null
        st["budget"]["tokens_used"] = 0
        sp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        rc, out = run_state_io("status", "--task-id", "T-TOK", "--workspace", str(ws))
        check("D3 旧 0 归一为 null 后 status rc=0", rc == 0, f"rc={rc}")
        check("D4 status 展示 null 而非 0", "tokens null/" in out, out[:200])

        # D5 上报后落真实值
        rc, _ = run_state_io("budget", "--task-id", "T-TOK", "--workspace", str(ws),
                             "--tokens", "42000")
        check("D5 budget --tokens rc=0", rc == 0, f"rc={rc}")
        st = json.loads(sp.read_text(encoding="utf-8"))
        check("D6 上报后 tokens_used=42000", st["budget"]["tokens_used"] == 42000)

        # D7 status 绝无副作用：sha256 前后一致
        before = hashlib.sha256(sp.read_bytes()).hexdigest()
        run_state_io("status", "--task-id", "T-TOK", "--workspace", str(ws))
        after = hashlib.sha256(sp.read_bytes()).hexdigest()
        check("D7 status 只读（sha256 不变）", before == after)

        # D8 status 对不存在的任务 rc=2（不静默返回空）
        rc, _ = run_state_io("status", "--task-id", "T-NOPE", "--workspace", str(ws))
        check("D8 不存在任务 rc=2", rc == 2, f"rc={rc}")

        # D9 status --json 可导出
        outp = ws / "st.json"
        rc, _ = run_state_io("status", "--task-id", "T-TOK", "--workspace", str(ws),
                             "--json", str(outp))
        check("D9 status --json rc=0", rc == 0 and outp.is_file())
        if outp.is_file():
            d = json.loads(outp.read_text(encoding="utf-8"))
            check("D10 JSON 含 budget.tokens_used",
                  "tokens_used" in d.get("budget", {}))

        # D11 预算触顶判定不受 null 影响（None 不得被当成触顶）
        rc, out = run_state_io("status", "--task-id", "T-TOK", "--workspace", str(ws))
        check("D11 null 不引发预算告警", "预算触顶" not in out, out[:200])


def main() -> int:
    print("=== P0-1 观测层 / P0-3 token 口径 注入式负例自测 ===")
    test_observe_pure()
    test_observe_e2e()
    test_log_spawn()
    test_state_io_tokens_and_status()
    total = _passed + len(_failed)
    print(f"\nOBSERVE/SPAWN: {_passed}/{total} passed")
    if _failed:
        print("FAILED:")
        for f in _failed:
            print("  - " + f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
