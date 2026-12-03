#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V11 当前态计数一致性门禁的注入式负例自测（P1-3）。

为什么必须有这个文件
--------------------
`rot.py verify` 的 V11 做「README 声明值 ↔ 脚本实测值」比对。这类门禁有一个
致命失效模式：**永远返回 OK**。若探针模板过期、段落锚点找不到、正则匹配不上，
代码会走进 `continue` 或异常分支而静默放行——表面「门禁全绿」，实际一个数字
都没校验。团队规模 6→8→12 三次漏同步说明「声明处与实现处脱钩」是本病。

本测试的四个断言组
------------------
A. **正例**：真实仓库跑一次全量 V11（唯一一次真跑子脚本，约 100s），必须 ok=True
   且 details 覆盖全部 10 项探针（8 个脚本探针 + members + ci_steps）。
B. **注入篡改必红**：复用 A 的实测结果（`measured` 注入），只改 README 声明，
   逐条断言 V11 判红并命中预期文案。零额外子脚本开销。
C. **失效模式护栏**：README 为空 / 段落锚点被破坏 / 声明缺失时不得假绿。
D. **注入口不可滥用**：`measured` 注入值仍须过「n==m 自洽」与 README 比对两道关，
   不能凭借注入假值放行（防「测试专用后门」变成生产绕过路径）。

退出码：0 全过 / 1 有断言失败。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_passed = 0
_failed = 0


def ck(name: str, cond: bool, detail: str = "") -> None:
    """单条断言：逐条独立计数，失败不中断后续（一次跑完看全貌）。"""
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"[OK ] {name}" + (f" — {detail}" if detail else ""), flush=True)
    else:
        _failed += 1
        print(f"[BAD] {name}" + (f" — {detail}" if detail else ""), flush=True)


def load_rot():
    """按路径加载 rot.py（不 import，避免包名冲突）。"""
    spec = importlib.util.spec_from_file_location("rot", ROOT / "scripts/rot.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_details(msg: str) -> dict[str, int]:
    """从 V11 诊断串里抠出 `label=N` 形式的实测值，供 B 组注入复用。"""
    out: dict[str, int] = {}
    # 诊断尾部形如「（10 项：routing_eval=51, protocol envelope=37, ..., ci_steps=25）」
    if "：" not in msg:
        return out
    tail = msg.split("：", 1)[1]
    for part in tail.replace("）", "").split(","):
        part = part.strip()
        if "=" not in part:
            continue
        k, v = part.rsplit("=", 1)
        try:
            out[k.strip()] = int(v.strip())
        except ValueError:
            continue
    return out


def main() -> int:
    print("=== V11 计数一致性门禁 · 注入式负例自测（P1-3）===")
    rot = load_rot()
    rd = (ROOT / "README.md").read_text(encoding="utf-8")

    # ── A. 正例：唯一一次真跑全量探针 ─────────────────────────────────
    print("\n-- A 正例（全量探针真跑一次，约 100s）--")
    ok_real, msg_real = rot.v11_count_check(ROOT, rd)
    ck("A1 真实仓库 V11 通过", ok_real, msg_real[:170])
    for probe in ("routing_eval=", "protocol envelope=", "protocol conflict=",
                  "protocol integration=", "manifest selftest=", "harness selftest=",
                  "routing selftest=", "protocol selftest=", "members=", "ci_steps="):
        ck(f"A2 details 覆盖探针 {probe.rstrip('=')}", probe in msg_real,
           "" if probe in msg_real else f"details={msg_real[:130]}")

    # 把实测值抠出来，供 B/D 组注入（键名转成探针 key）
    det = parse_details(msg_real)
    key_map = {
        "routing_eval": "routing", "protocol envelope": "protocol_env",
        "protocol conflict": "protocol_conf", "protocol integration": "protocol_int",
        "manifest selftest": "manifest_st", "harness selftest": "harness_st",
        "routing selftest": "routing_st", "protocol selftest": "protocol_st",
    }
    measured = {key_map[k]: (v, v) for k, v in det.items() if k in key_map}
    ck("A3 实测值抠取完整（8 个脚本探针）", len(measured) == 8,
       f"抠到 {len(measured)} 项：{sorted(measured)}")

    # ── B. 注入篡改必红（复用 measured，零额外子脚本开销）─────────────
    print("\n-- B 注入篡改必红（复用 A 的实测值）--")
    if len(measured) != 8:
        ck("B0 前置：实测值不足，跳过 B 组", False,
           "A3 未通过，B 组无法可靠构造")
    else:
        mutations = [
            ("B1 manifest selftest 数字被改",
             "31/31 条行为均符合预期", "29/29 条行为均符合预期"),
            ("B2 ci_steps 数字被改",
             f"**{det.get('ci_steps', 25)} 个门禁 step**",
             f"**{det.get('ci_steps', 25) + 3} 个门禁 step**"),
            ("B3 routing 实测数被改",
             f"实测 **{det.get('routing_eval', 51)}** 项",
             f"实测 **{det.get('routing_eval', 51) + 26}** 项"),
            ("B4 protocol selftest 计数被去掉",
             "（14/14 全过）", ""),
        ]
        for label, old, new in mutations:
            mutated = rd.replace(old, new)
            if mutated == rd:
                ck(label, False, f"注入未命中（README 中找不到「{old}」）——探针模板过期")
                continue
            ok, msg = rot.v11_count_check(ROOT, mutated, measured=measured)
            ck(label, not ok, msg[:150])

        # B5：成员表删一行 → members 探针必红（非脚本探针也要覆盖）
        mem_line = ("| 发布运维工程师 | 路畅安（Lu Chang'an）| 交付者 · 发布链执行、"
                    "三源同步、八处一致核验、回滚台账（**管家节点授权后**）|\n")
        if mem_line in rd:
            ok, msg = rot.v11_count_check(ROOT, rd.replace(mem_line, ""),
                                          measured=measured)
            ck("B5 成员表删一行必红（members 探针）", not ok, msg[:150])
        else:
            ck("B5 成员表删一行必红（members 探针）", False,
               "注入未命中——成员表行文案已变，需同步本测试")

    # ── C. 失效模式护栏：不得假绿 ────────────────────────────────────
    print("\n-- C 失效模式护栏（不得假绿）--")
    if len(measured) == 8:
        ok_c1, msg_c1 = rot.v11_count_check(ROOT, "", measured=measured)
        ck("C1 README 为空必须判红（不得因找不到段落就放行）", not ok_c1, msg_c1[:130])

        broken = rd.replace("## 门禁体系现状", "## 门禁体系现况（锚点被破坏）")
        ok_c2, msg_c2 = rot.v11_count_check(ROOT, broken, measured=measured)
        ck("C2 当前态段落锚点失效必须判红", not ok_c2, msg_c2[:130])

        # C3：整段声明删除 → 各项都找不到，必须红
        stripped = rd
        for needle in ("31/31 条行为均符合预期", "14/14 条行为均符合预期",
                       "自测: 12/12 PASS", "实测 **51** 项",
                       f"**{det.get('ci_steps', 25)} 个门禁 step**"):
            stripped = stripped.replace(needle, "")
        ok_c3, msg_c3 = rot.v11_count_check(ROOT, stripped, measured=measured)
        ck("C3 声明全删必须判红", not ok_c3, msg_c3[:130])
    else:
        ck("C0 前置：实测值不足，跳过 C 组", False, "A3 未通过")

    # ── D. 注入口不可滥用：注入假值仍要过两道关 ──────────────────────
    print("\n-- D 注入口不可滥用 --")
    if len(measured) == 8:
        # D1：注入 n != m 的不自洽值 → 必须红（证明注入值仍过自洽校验）
        inconsistent = dict(measured)
        inconsistent["manifest_st"] = (99, 31)
        ok_d1, msg_d1 = rot.v11_count_check(ROOT, rd, measured=inconsistent)
        ck("D1 注入自相矛盾值(n!=m)必红", not ok_d1,
           "" if not ok_d1 else f"被放行！msg={msg_d1[:130]}")

        # D2：注入与 README 不符的"实测值" → 必须红（注入不能绕过声明比对）
        bogus = dict(measured)
        bogus["routing"] = (999, 999)
        ok_d2, msg_d2 = rot.v11_count_check(ROOT, rd, measured=bogus)
        ck("D2 注入与 README 不符的假实测值必红", not ok_d2,
           "" if not ok_d2 else f"被放行！msg={msg_d2[:130]}")

    print(f"\n{'=' * 60}")
    print(f"RESULT: {_passed} passed, {_failed} failed")
    return 0 if _failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
