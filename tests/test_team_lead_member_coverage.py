#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""主理人路由覆盖率锁定（P0-2 接线门禁）
=====================================================================
背景（审计 P0-2）：

  v2.6.0 把团队从 8 成员扩到 12 成员（补齐工程保障四维：交付者 / 守护者 /
  审查者 / 审计员）。但 `agents/research-orchestration-team-team-lead.md` 的
  **单 Agent 直调路由表**与 **Workflow A/B/C** 只接入了 7 名成员——
  reliability-engineer / consistency-auditor / acceptance-reviewer /
  release-engineer 这四名工程成员只在「团队成员」表出现过一次，
  即：**注册了但调度不到**。

  这与「团队规模 6→8→12 三次扩张都漏同步分发描述」是同一类病：
  登记处与实现处脱钩 → 成员存在但永远不被调用，且**没有任何门禁会红**。

本测试把「每个成员 ID 在主理人文件里至少出现 2 次」锁死
（≥2 = 不只是名册里挂着，还被路由/工作流实际引用过）：

  T1  基线：12 名成员 ID 在 team-lead 中均出现 ≥2 次
  T2  路由表命中：4 名工程成员各自出现在路由表或 Workflow 段（非仅名册）
  T3  release-engineer 的授权硬约束存在（须管家节点明确授权 / 禁止自动 spawn）
  T4  注入式负例：把某成员从 team-lead 中删掉全部引用 → 断言必红
  T5  注入式负例：删掉 release-engineer 的授权约束 → 断言必红

判定同时断言「是否红」与「命中哪条」，不只看退出码（FM-R2-06 纪律：
只断言退出码会让「任何错误都算通过」）。

用法：python3 tests/test_team_lead_member_coverage.py
退出码：0 全部通过 | 1 有失败 | 2 环境错误
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
LEAD_MD = "agents/research-orchestration-team-team-lead.md"

# 真值源：team-lead 自身声明的 12 名成员（1 主理人 + 11 成员）
ALL_MEMBERS = [
    "team-lead",
    "socratic-questioner",
    "meta-architect",
    "domain-expert-biomed",
    "domain-expert-ai",
    "domain-expert-general",
    "methodological-reviewer",
    "synthesis-integrator",
    "reliability-engineer",
    "consistency-auditor",
    "acceptance-reviewer",
    "release-engineer",
]

# 四名工程成员（P0-2 接线目标）
ENGINEERING_MEMBERS = [
    "reliability-engineer",
    "consistency-auditor",
    "acceptance-reviewer",
    "release-engineer",
]

RESULTS: list[tuple[str, bool, str]] = []


def _check(name: str, ok: bool, detail: str) -> None:
    RESULTS.append((name, ok, detail))
    print(f"[{'OK ' if ok else 'BAD'}] {name:<44} {detail}")


def _read_lead(pkg: Path) -> str:
    return (pkg / LEAD_MD).read_text(encoding="utf-8")


def _count(text: str, needle: str) -> int:
    return len(re.findall(re.escape(needle), text))


def _routing_section(text: str) -> str:
    """截取「路由表 + 预设 Workflow」段——名册表不算接线证据。

    名册（第 27–48 行）只是成员花名册；真正决定「能否被调到」的是
    单 Agent 直调路由表与 Workflow A/B/C/D 的调度条目。
    """
    start = text.find("## 单 Agent 直调路由表")
    if start < 0:
        return ""
    end = text.find("## 默认输出结构")
    if end < 0:
        end = len(text)
    return text[start:end]


def _coverage_fails(text: str) -> tuple[bool, list[str]]:
    """覆盖率判定逻辑（可独立复算）——返回 (是否判红, 未达标成员列表)。

    抽成独立函数，是为了让注入式负例能「拿注入后的文本重跑判定」，
    而不是在测试里重写一遍判断逻辑（重写=可能与真实逻辑不一致，
    那样负例就证明不了真实护栏会红——FM-R2-06 纪律）。
    """
    short = [m for m in ALL_MEMBERS if _count(text, m) < 2]
    return bool(short), short


def _auth_fails(text: str) -> bool:
    """授权硬约束判定逻辑（可独立复算）。"""
    return not (("授权" in text)
                and (("禁止自动 spawn" in text) or ("不自动 spawn" in text)))


def _main() -> int:
    if not (PKG / LEAD_MD).is_file():
        print(f"❌ 找不到 {LEAD_MD}", file=sys.stderr)
        return 2

    lead = _read_lead(PKG)

    # ── T1 基线：12 名成员 ID 在 team-lead 中均出现 ≥2 次 ──────────────
    fails, short = _coverage_fails(lead)
    _check("T1 12 成员 ID 在 team-lead 中均出现 ≥2 次", not fails,
           f"未达标 {short}" if short else f"12/12 达标 "
           f"(min={min(_count(lead, m) for m in ALL_MEMBERS)})")

    # ── T2 路由表/Workflow 命中：4 名工程成员不只在名册 ───────────────
    routing = _routing_section(lead)
    if not routing:
        _check("T2 四名工程成员已接入路由/Workflow", False,
               "未能定位「单 Agent 直调路由表」段")
    else:
        missing = [m for m in ENGINEERING_MEMBERS if _count(routing, m) < 1]
        _check("T2 四名工程成员已接入路由/Workflow", not missing,
               f"未接线 {missing}" if missing
               else "4/4 出现在路由表或 Workflow 调度条目中")

    # ── T3 release-engineer 授权硬约束 ────────────────────────────────
    has_auth = ("授权" in lead)
    has_no_auto = ("禁止自动 spawn" in lead) or ("不自动 spawn" in lead)
    rel_line = "release-engineer" in lead
    _check("T3 release-engineer 授权硬约束在位",
           has_auth and has_no_auto and rel_line,
           f"授权语={has_auth} 禁自动spawn={has_no_auto} 成员在场={rel_line}")

    # ── T4 / T5 注入式负例 ────────────────────────────────────────────
    with tempfile.TemporaryDirectory(prefix="lead-cover-") as td:
        base = Path(td) / "pkg"
        shutil.copytree(PKG, base, ignore=shutil.ignore_patterns(
            ".git", ".harness-runs", "__pycache__", "*.pyc", ".pytest_cache"))
        orig = _read_lead(base)

        # T4：把某成员的全部引用抹掉 → 覆盖率判定必须判红
        victim = "consistency-auditor"
        stripped = orig.replace(victim, "REMOVED_MEMBER_PLACEHOLDER")
        (base / LEAD_MD).write_text(stripped, encoding="utf-8")
        after = _read_lead(base)
        # 拿注入后的文本**重跑判定逻辑**，断言它确实判红且指名道姓报出受害者
        red, missed = _coverage_fails(after)
        _check("T4 注入：抹掉某成员引用 → 覆盖率判定判红",
               red and victim in missed,
               f"{victim} 出现次数 {_count(orig, victim)} → {_count(after, victim)}；"
               f"判定判红={red} 指名命中={victim in missed}")

        # T5：删掉 release-engineer 的授权约束 → 授权判定必须判红
        no_auth = orig.replace("禁止自动 spawn", "可以自动 spawn")
        (base / LEAD_MD).write_text(no_auth, encoding="utf-8")
        after2 = _read_lead(base)
        red2 = _auth_fails(after2)
        _check("T5 注入：删掉授权约束 → 授权判定判红", red2,
               f"'禁止自动 spawn' 注入后仍存在={'禁止自动 spawn' in after2}；"
               f"授权判定判红={red2}")

    # ── 汇总 ──────────────────────────────────────────────────────────
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print(f"\n=== {passed}/{total} 通过 ===")
    if passed != total:
        print("SELFTEST: FAILED")
        return 1
    print("SELFTEST: ALL GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
