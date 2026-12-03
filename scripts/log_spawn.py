#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
log_spawn.py —— spawn manifest 留痕（P0-1 / 审计 R-1，2026-12-02）

背景与成因
----------
ROT 此前**没有任何 spawn 账本**：成员被派出去之后，「哪次 Agent 调用对应哪份
装配产物」「计划派了谁 / 实际交付了谁」都无法事后审计。真实实跑已实锤该缺口：

    T-20261127-003 的 COLLAPSE 阶段计划 6 名成员
    （socratic-questioner / meta-architect / domain-expert-biomed /
      domain-expert-general[stats] / methodological-reviewer / synthesis-integrator），
    实际只有 2 名留下产出文件（交付率 2/6 = 33%）。

该偏差在 ROT 全部 22 条门禁中**无任何一项能检出**——因为根本没有可比对的账本。
姊妹包 viral-evo-lab 已实现同一模式（scripts/log_spawn.py）并在实际运行中使用，
本文件是**在 ROT 包内独立实现**的等价物：刻意**不改联邦 shared-core**，
因为 VENDOR.json 明载「改公共逻辑必须所有引用包同受益」，跨包改动影响 4 个包。

用法（主理人每次 spawn 之后立即执行）：
    python3 scripts/log_spawn.py <run-dir> <task-id> <member-id> <agent-task-id> \
        [--subagent-type general-purpose]

行为：追加一行到 <run-dir>/spawn_manifest.jsonl
    {"ts", "task_id", "member", "agent_task_id", "subagent_type", "spawn_file"}

退出码：
    0 = 成功（已追加）
    2 = 参数非法（task_id / member 白名单拦截）
    3 = 装配产物缺失（已留痕，但标记为「缺失!」）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

# ── 白名单 ────────────────────────────────────────────────────────────────
# member：只允许 [a-z0-9][a-z0-9-]*，长度 ≤64。理由同消费端——member 会拼进
# 装配产物文件名 spawn__<member>.md，宽松字符集会导致路径穿越或同名覆盖。
MEMBER_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")

# task_id：会拼进 run-dir 下的文件名（{task_id}__{member}.md）。
# 白名单 [A-Za-z0-9][A-Za-z0-9._-]* 与存量形态（T-20261015-M2、T-FUZZ 等）兼容，
# 显式拒绝路径成分（/ 与 ..）与 shell 元字符。
TASK_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


def validate_task_id(task_id: str) -> bool:
    return bool(TASK_ID_RE.fullmatch(task_id)) and ".." not in task_id


def validate_member(member: str) -> bool:
    return bool(MEMBER_RE.fullmatch(member))


def build_entry(run_dir: Path, task_id: str, member: str,
                agent_task_id: str, subagent_type: str) -> dict:
    """构造一条 manifest 记录（纯函数，便于独立测试直接调用）。"""
    spawn_file = run_dir / f"spawn__{member}.md"
    return {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "task_id": task_id,
        "member": member,
        "agent_task_id": agent_task_id,
        "subagent_type": subagent_type,
        "spawn_file": str(spawn_file) if spawn_file.is_file() else f"{spawn_file}(缺失!)",
    }


def append_manifest(run_dir: Path, entry: dict) -> Path:
    """把记录追加到 <run-dir>/spawn_manifest.jsonl，返回该文件路径。"""
    run_dir.mkdir(parents=True, exist_ok=True)
    out = run_dir / "spawn_manifest.jsonl"
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="spawn manifest 留痕（ROT 包内实现）")
    ap.add_argument("run_dir")
    ap.add_argument("task_id")
    ap.add_argument("member")
    ap.add_argument("agent_task_id")
    ap.add_argument("--subagent-type", default="general-purpose")
    args = ap.parse_args(argv)

    if not validate_member(args.member):
        print(f"❌ member 含非法字符（仅允许 [a-z0-9][a-z0-9-]*，长度 ≤64）: "
              f"{args.member!r}", file=sys.stderr)
        return 2
    if not validate_task_id(args.task_id):
        print(f"❌ task_id 含非法字符（仅允许字母/数字/点/下划线/连字符，"
              f"不以 _- 开头，长度 ≤128，且不得含 ..）: {args.task_id!r}", file=sys.stderr)
        return 2
    if not args.agent_task_id.strip():
        print("❌ agent_task_id 不能为空", file=sys.stderr)
        return 2

    run_dir = Path(args.run_dir).expanduser()
    entry = build_entry(run_dir, args.task_id, args.member,
                        args.agent_task_id, args.subagent_type)
    out = append_manifest(run_dir, entry)
    print(f"✅ {out} += {args.member} @ {args.agent_task_id}")
    if "缺失" in entry["spawn_file"]:
        print("  ⚠️ 装配产物不存在——先跑 assemble 再 spawn", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
