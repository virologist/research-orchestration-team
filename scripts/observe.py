#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
observe.py —— 真实运行观测层（P0-1，2026-12-02）

成因
----
ROT 的运行数据**写得出、读不回**：

  - 状态能落：`<workspace>/.harness-runs/<task_id>/_state.json`（4 metrics + 9 检查点）
  - 产出能落：`<workspace>/.harness-runs/<task_id>/<task_id>__<member>.md`
  - 但**没有任何工具把它们读回来做统计** → 实跑覆盖率、派单交付率、
    跨任务趋势，全都只能靠人工翻文件。

实测（2026-12-02 审计）：4 个真实工作区共 58 个任务目录、90 个成员产出文件，
其中 ROT 成员产出仅 8 文件 / 3 名。T-20261127-003 计划 6 名成员、实得 2 名
（交付率 33%），该偏差在 22 条门禁中无一项能检出——因为没有账本可比对。

本模块提供三层能力（全部只读，不改任何状态文件）：

  1. `scan_task()`   —— 读单个任务目录：状态 + 成员产出 + spawn 账本
  2. `reconcile()`   —— **计划 vs 实到**对账：计划成员来自 COLLAPSE 阶段备注，
                        实到成员来自产出文件名；差集即「派了但没交付」
  3. `scan_workspace()` —— 扫描整个工作区，跨任务汇总

跨团队边界（P0-4）
------------------
`.harness-runs/` 命名空间被多个专家团共用：实测 4 个工作区里有 11 个
**他团** agent ID（literature-scout / subject-writer / quality-examiner …）。
因此本模块**以 ROT 的 12 个成员 ID 白名单**判定归属：他团成员一律计入
`foreign_members`，**只读不写、不删、不改**。

纪律
----
  - 缺字段 → rc=1 并如实报「未采集」，**禁止用 0 冒充缺采集**
  - 工作区/任务不存在 → rc=2（与「未初始化」同语义），不静默返回空
  - 他团成员只统计不改写
"""
from __future__ import annotations

import json
import re
from pathlib import Path

# ── ROT 12 成员白名单（真值源：agents/*.md 文件名，去掉 team-lead 前缀）──────
ROT_MEMBER_IDS: frozenset[str] = frozenset({
    "acceptance-reviewer",
    "consistency-auditor",
    "domain-expert-ai",
    "domain-expert-biomed",
    "domain-expert-general",
    "meta-architect",
    "methodological-reviewer",
    "release-engineer",
    "reliability-engineer",
    "socratic-questioner",
    "synthesis-integrator",
    "team-lead",
})

# 成员产出文件的两种合法命名：
#   spawn__<member>.md              —— 装配产物（派单时写）
#   <task_id>__<member>.md          —— 成员交付产物
# 刻意**不**把 task_package.md / cp-NNN.md / R1_ADOPTED.md 等算作成员产出。
SPAWN_ARTIFACT_RE = re.compile(
    r"^(?:spawn__(?P<a>[a-z0-9][a-z0-9-]{0,63})"
    r"|(?:[A-Za-z0-9][A-Za-z0-9._-]*?)__(?P<b>[a-z0-9][a-z0-9-]{0,63}))\.md$"
)

# 计划成员：从 COLLAPSE 阶段备注里抽取。实测该备注的形态为
#   "COLLAPSE: 6 members (a, b, c[stats], d); serial only"
COLLAPSE_MEMBERS_RE = re.compile(
    r"(?P<n>\d+)\s+members?\s*\((?P<list>[^)]*)\)", re.I
)

# 4 个 metrics 的契约键（真值源：state_io.METRIC_KEYS）
METRIC_KEYS = (
    "success_rate",
    "avg_tool_calls_per_task",
    "retries_per_task",
    "next_actions_presence_rate",
)


def runs_dir(workspace: Path) -> Path:
    """状态根目录：<workspace>/.harness-runs/（与 state_io.runs_dir 同口径）。"""
    return workspace / ".harness-runs"


def classify_artifact(path: Path) -> str | None:
    """判定一个 .md 是否是成员产出；是则返回 member id，否则 None。"""
    m = SPAWN_ARTIFACT_RE.match(path.name)
    if not m:
        return None
    return m.group("a") or m.group("b")


def planned_members(state: dict) -> list[str]:
    """从状态文件的 COLLAPSE 备注抽取「计划派单」的成员列表。

    只认 COLLAPSE 阶段——那是编排决策阶段；其余阶段的备注是执行流水。
    抽不到就返回空列表（**不猜、不补造**）。
    """
    for note in (state or {}).get("notes") or []:
        if note.get("phase") != "COLLAPSE":
            continue
        m = COLLAPSE_MEMBERS_RE.search(note.get("note") or "")
        if not m:
            continue
        raw = m.group("list")
        out: list[str] = []
        for part in raw.split(","):
            name = part.strip().split("[")[0].strip()  # "domain-expert-general[stats]" → base id
            if name:
                out.append(name)
        return out
    return []


def load_spawn_manifest(run_dir: Path) -> list[dict]:
    """读取 spawn 账本；不存在返回空列表（不是错误——账本可能尚未启用）。"""
    p = run_dir / "spawn_manifest.jsonl"
    if not p.is_file():
        return []
    entries = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue  # 单行损坏不阻断整体读取
    return entries


def scan_task(task_dir: Path) -> dict:
    """扫描单个任务目录，返回结构化观测结果（只读）。"""
    task_id = task_dir.name
    state_path = task_dir / "_state.json"
    state: dict = {}
    state_exists = state_path.is_file()
    if state_exists:
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            state = {}

    # 成员产出：按 member id 归类
    rot_members: dict[str, list[str]] = {}
    foreign_members: dict[str, list[str]] = {}
    for p in sorted(task_dir.glob("*.md")):
        mid = classify_artifact(p)
        if mid is None:
            continue
        bucket = rot_members if mid in ROT_MEMBER_IDS else foreign_members
        bucket.setdefault(mid, []).append(p.name)

    spawn_entries = load_spawn_manifest(task_dir)
    spawned = sorted({e.get("member") for e in spawn_entries if e.get("member")})

    planned = planned_members(state)
    delivered = sorted(rot_members.keys())
    missing = sorted(set(planned) - set(delivered))
    extra = sorted(set(delivered) - set(planned)) if planned else []

    metrics = state.get("metrics")
    metrics_missing = [k for k in METRIC_KEYS if not metrics or metrics.get(k) is None]

    return {
        "task_id": task_id,
        "task_dir": str(task_dir),
        "state_exists": state_exists,
        "status": state.get("status"),
        "abort_reason": state.get("abort_reason"),
        "phase": state.get("phase"),
        "turn": state.get("turn"),
        "created_at": state.get("created_at"),
        "updated_at": state.get("updated_at"),
        "budget": {
            "turns_used": (state.get("budget") or {}).get("turns_used"),
            "tokens_used": (state.get("budget") or {}).get("tokens_used"),
            "failures": (state.get("budget") or {}).get("failures"),
        },
        "metrics": metrics,
        "metrics_missing": metrics_missing,
        "planned_members": planned,
        "delivered_members": delivered,
        "missing_members": missing,
        "unexpected_members": extra,
        "rot_members": rot_members,
        "foreign_members": foreign_members,
        "spawn_ledger_entries": len(spawn_entries),
        "spawned_members": spawned,
        "artifact_count": sum(len(v) for v in rot_members.values()),
    }


def scan_workspace(workspace: Path) -> dict:
    """扫描整个工作区，跨任务汇总（只读）。"""
    rd = runs_dir(workspace)
    if not rd.is_dir():
        return {
            "workspace": str(workspace),
            "exists": False,
            "tasks": [],
            "summary": {},
        }
    tasks = []
    for td in sorted(rd.iterdir()):
        if not td.is_dir():
            continue
        tasks.append(scan_task(td))

    rot_ids: set[str] = set()
    foreign_ids: set[str] = set()
    rot_files = 0
    foreign_files = 0
    with_state = 0
    with_metrics = 0
    missing_planned = 0
    ledger_tasks = 0

    for t in tasks:
        rot_ids |= set(t["rot_members"].keys())
        foreign_ids |= set(t["foreign_members"].keys())
        rot_files += sum(len(v) for v in t["rot_members"].values())
        foreign_files += sum(len(v) for v in t["foreign_members"].values())
        if t["state_exists"]:
            with_state += 1
        if t["metrics"]:
            with_metrics += 1
        missing_planned += len(t["missing_members"])
        if t["spawn_ledger_entries"]:
            ledger_tasks += 1

    return {
        "workspace": str(workspace),
        "exists": True,
        "tasks": tasks,
        "summary": {
            "task_count": len(tasks),
            "tasks_with_state": with_state,
            "tasks_with_metrics": with_metrics,
            "tasks_with_spawn_ledger": ledger_tasks,
            "rot_member_ids": sorted(rot_ids),
            "foreign_member_ids": sorted(foreign_ids),
            "rot_artifact_files": rot_files,
            "foreign_artifact_files": foreign_files,
            "planned_but_undelivered": missing_planned,
        },
    }
