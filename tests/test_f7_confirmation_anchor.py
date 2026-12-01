#!/usr/bin/env python3
"""F7 授权锚点护栏锁定（EX/TP 用户代裁轮次，2026-11-30）。

背景：原 F7 一刀切禁止认可样例状态行写「人工确认通过」，防 AI 自盖人工确认章。
用户 2026-11-30 明示授权代裁后，护栏升级为「带真实授权锚点才允许」——本测试
锁定三条负例（无锚点 / 锚点类型不符 / 锚点不存在）仍会红，以及三类边界放行。

纯函数测试，零 IO、零外部依赖，可在任意目录运行。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

RESULTS: list[tuple[str, bool, str]] = []


def load_fn():
    """从包内 scripts/rot.py 加载 accepted_confirmation_errors（不污染 sys.modules）。"""
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("_rot_f7", root / "scripts" / "rot.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载 scripts/rot.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.accepted_confirmation_errors


fn = load_fn()
AUTH = [{"id": "FB-20261130-01", "type": "single_request", "status": "人工确认通过"}]


def case(name: str, samples: list[tuple[str, str]], records: list[dict], want_red: bool) -> None:
    errs = fn(samples, records)
    red = bool(errs)
    ok = red == want_red
    RESULTS.append((name, ok, f"{'红' if red else '绿'} / 期望{'红' if want_red else '绿'} | {errs[:1]}"))


def main() -> int:
    case("N1 状态行标确认但无锚点（原冒充场景）",
         [("EX-99.md", "**状态**：人工确认通过\n")], [], True)
    case("N2 锚点存在但类型非 single_request",
         [("EX-99.md", "**状态**：人工确认通过（FB-20261130-01）\n")],
         [{"id": "FB-20261130-01", "type": "tool_fix", "status": "人工确认通过"}], True)
    case("N3 锚点 id 不在 RECORDS 中",
         [("EX-99.md", "**状态**：人工确认通过（FB-20261130-01）\n")], [], True)
    case("P1 合法授权锚点放行",
         [("EX-99.md", "**状态**：人工确认通过（FB-20261130-01）\n")], AUTH, False)
    case("P2 未标确认的候选样例放行",
         [("EX-99.md", "**状态**：AI 评估通过 / 待人工确认\n")], [], False)
    case("P3 正文含「未标人工确认通过」否定陈述不误伤",
         [("EX-99.md", "**状态**：**AI 评估通过 / 待人工确认**（未经用户明确认可，不标人工确认通过）\n")],
         [], False)
    case("P4 加粗的确认标签 + 合法锚点放行",
         [("EX-99.md", "**状态**：**人工确认通过**（FB-20261130-01）\n")], AUTH, False)

    for name, ok, detail in RESULTS:
        print(f"[{'OK ' if ok else 'BAD'}] {name:<40} {detail}")
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\nF7 ANCHOR: {passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
