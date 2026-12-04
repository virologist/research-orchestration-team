# 科研价值驱动研究编排团

> **团队名称**：科研价值驱动研究编排团 / Research Value-Driven Research Orchestration Team
> **专家类型**：Team 型（12 人协作团 · v2.6.0：新增守护者/一致性/验收/发布四成员，工具真实性门禁 R1-R6）
> **行业分类**：12-IndustryConsultant（跨学科咨询）
> **版本**：2.6.0
> **许可证**：MIT
> **仓库**：[github.com/virologist/research-orchestration-team](https://github.com/virologist/research-orchestration-team)

## 团队定位

跨学科研究规划与决策支持团队，融合**苏格拉底追问、元架构分解、跨学科知识、方法学复评**，专攻科研选题、深度调研、高价值决策支持与研究复评闭环。

**核心承诺**：
- 不伪造事实，不编造文献，不把推断包装成事实
- 不跳过必要调研，不在高风险任务上跳过澄清
- 不替用户做价值选择

## 团队成员

| 角色 | 名字 | 职责 |
|------|------|------|
| 首席研究编排官（主理人）| 沈知枢（Shen Zhishu）| 全流程编排、八阶段状态机、Orchestrator Pattern 路由、最终汇编 |
| 苏格拉底追问者 | 问清源（Wen Qingyuan）| 5 轮×5 问澄清、信息完整度四维评估、假设密度识别 |
| 元架构师 | 梁构局（Liang Gouju）| MECE 结构分解、跨域节点识别、路线图骨架设计 |
| 领域专家 · 生医（atomic）| 博域闻·生医 | PubMed/GISAID/兽医/分子生物学/流行病学检索与可行性核查 |
| 领域专家 · AI（atomic）| 博域闻·AI | 大模型/RAG/Agent/生信/蛋白设计检索与算力可行性核查 |
| 领域专家 · 通识（atomic）| 博域闻·通识 | 统计/教育/管理/政策/研究设计检索与方法学核查 |
| 方法学复评官 | 严复回（Yan Fuhui）| GRADE 证据等级审查、方法学合规、复评四项决策 |
| 整合者 | 顾合璧（Gu Hebi）| 多源融合、L1-L5 冲突仲裁、共识矩阵、综合汇编 |
| 可靠性工程师 | 石衡固（Shi Henggu）| 守护者 · 运行期稳定性、外部状态漂移诊断（内部缺陷/外部接管/环境噪声三态）、自愈四件套、门禁漂移取证（全阶段常驻，不改门禁语义）|
| 一致性审计员 | 查同轨（Zha Tonggui）| 审查者 · 文档↔仓库↔资产差集、成员五处一致、版本口径、发布前口径审计（只查不改）|
| 验收评审员 | 贾明衡（Jia Mingheng）| 审查者 · 四态纪律、语义质量归集、价值裁决清单、人工确认项整理（REVIEW 终审，不代裁）|
| 发布运维工程师 | 路畅安（Lu Chang'an）| 交付者 · 发布链执行、三源同步、八处一致核验、回滚台账（**管家节点授权后**）|

> **共 12 名成员**（1 主理人 + 11 成员，含 v2.6.0 补齐的工程保障四维：交付者 / 守护者 / 审查者 / 审计员）。
> v2.1.0 起原单一 `domain-expert` 拆为 3 个 atomic subagent（biomed / ai / general），由主理人按领域标签 fan-out 调度。路由单一事实源见 `skills/research-orchestration-workflow/references/agent-registry.md`。

## 核心工作流：八阶段状态机

```
FREEZE → IDENTIFY → COLLAPSE → CLARIFY → ALIGN → EXECUTE → REVIEW → NEXT
```

## 目录结构

```
research-orchestration-team/
├── .claude-plugin/
│   ├── plugin.json          # Claude Code 插件清单
│   └── marketplace.json     # Claude Code 市场清单（本仓库自我托管）
├── .codebuddy-plugin/
│   ├── plugin.json          # WorkBuddy 插件清单（与上一份同步维护）
│   └── marketplace.json     # WorkBuddy 市场清单（与上一份同步维护）
├── .github/
│   └── workflows/
│       └── validate.yml     # CI：25 门禁 step（20 静态 + 4 结构 + 1 文档差集；run 实测 31 总 step）
├── agents/                                          # 12 名成员（主理人 1 + 团员 11）
│   ├── research-orchestration-team-team-lead.md   # 主理人：沈知枢
│   ├── socratic-questioner.md                      # 问清源（分析者）
│   ├── meta-architect.md                           # 梁构局（分析者）
│   ├── domain-expert-biomed.md                     # 博域闻·生医（atomic 执行者）
│   ├── domain-expert-ai.md                         # 博域闻·AI（atomic 执行者）
│   ├── domain-expert-general.md                    # 博域闻·通识（atomic 执行者）
│   ├── methodological-reviewer.md                  # 严复回（审查者）
│   └── synthesis-integrator.md                     # 顾合璧（整合者）
├── skills/
│   └── research-orchestration-workflow/
│       ├── SKILL.md                                # 强制工作流模块（选题/深度调研/复评闭环）
│       ├── references/
│       │   ├── agent-protocol.md                   # 多代理通信协议（9 节 + v2.2.0 状态落盘）
│       │   ├── agent-registry.md                   # 路由单一事实源（trigger/tools/权限三档）
│       │   └── LEARNING.md                         # Ralph Loop 跨会话记忆载体
│       ├── scripts/
│       │   ├── topic_scoring.py                    # 选题评分卡生成器
│       │   ├── protocol_check.py                   # 协议合规校验（三套 suite：信封 / 冲突仲裁 / 集成仿真）
│       │   ├── protocol_check_selftest.py          # 协议合规注入式负例自测 · 14 条
│       │   ├── memory_log.py                       # 持久记忆自动写入
│       │   └── state_io.py                         # 状态机持久化 · 六命令 init/advance/resume/budget/fail/finish（四项硬上限语义分层：turns/tokens 触顶告警，max_time/failures 终态熔断，tests/ 下四套运行时护栏锁定）
│       └── templates/
│           ├── topic-scoring-card.md               # 选题评分卡模板
│           ├── cross-domain-combo.md               # 跨域组合编排模板 · biomed×ai / biomed×general / ai×general
│           └── result-envelope-v2.4.json           # result_envelope v2.4 空白信封模板
├── scripts/
│   ├── assemble_spawn_prompt.py                    # 成员人设注入装配器（联邦两级查找 shim）
│   ├── manifest_check.py                           # 包一致性校验 C1–C13（含成员 ID 一致性与 Team settings.json；项数随成员数变动，以脚本实测为准）
│   ├── manifest_check_selftest.py                  # 注入式负例自测（30 条）
│   ├── harness_eval.py                             # Harness Engineering H1–H12 设计检查
│   ├── harness_eval_selftest.py                    # harness 注入式负例自测（14 条）
│   ├── routing_eval.py                             # v2.2.0 路由结构一致性评估 R1–R6
│   ├── routing_eval_selftest.py                    # v2.2.0 路由注入式负例自测（12 条 · 含 raw_probe 未归一化护栏）
│   ├── test_phase_normalization.py                 # 阶段名归一化自测 · 26 条
│   ├── rot.py                                      # ★ 统一 CLI：check / verify / selftest / sample / feedback / roadmap / report / observe
│   ├── host_guard.py                               # ★ 宿主接管看门狗：检测宿主反复删除的包根 settings.json → 自动修复 → 证据落盘（--self-test 4 用例）
│   ├── workmap_check.py                            # ★ 工作地图一致性校验 W1–W12（含注入式负例自测 9 组）
│   ├── observe.py                                  # ★ 真实运行观测：计划 vs 实到对账 + 4 metrics 采集情况（跨团队产出归属可区分）
│   ├── log_spawn.py                                # ★ spawn 账本生产端：每次成员调用落 spawn_manifest.jsonl（成员/任务白名单校验）
│   └── sample_check.py                             # ★ 真实任务样例结构化断言 A1–A9（含正/反例自测）
├── vendor/shared-core/                              # 联邦共享件兜底副本 + VENDOR.json 清单
├── tests/
│   ├── test_vendor_core.py                         # 防漂移门禁 V1–V6
│   ├── test_state_ceilings.py                      # 编排层上限语义锁定 · 4 条
│   ├── test_ceiling_relaxation_guard.py            # #22 熔断放宽告警+留痕护栏（ADR-0022）· 6 条
│   ├── test_state_io_guards.py                     # state_io 输入护栏注入式验证 · 10 条
│   ├── test_lead_source_of_truth.py                # 主理人双重事实源一致性 · 6 条
│   ├── test_state_runtime_sequencing.py            # 运行时序 / 终态污染 / 观测一致性 · 8 条
│   ├── test_state_file_robustness.py               # 状态文件健壮性 / cp 编号 / 孤儿 tmp · 12 条
│   ├── test_cross_layer_binding.py                 # #28 协议↔落盘跨层绑定契约（ADR-0028）· 8 条
│   ├── test_v4_set_check.py                        # R4 V4 step↔gate 集合比对注入负例 · 7 条
│   ├── test_f7_confirmation_anchor.py              # F7 授权锚点护栏（用户代裁审计路径）· 7 条
│   ├── test_observe_and_spawn_ledger.py            # P0-1/P0-3 观测层 + spawn 账本 + token 语义 · 54 条
│   ├── test_team_lead_member_coverage.py           # P0-2 主理人路由覆盖率（12 成员接线 + 授权硬约束）· 5 条
│   └── test_v11_count_check.py                     # P1-3 V11 计数一致性门禁注入式负例（含声明位探针 E1–E7）· 29 条
├── avatars/                                         # 14 张（12 成员 + 团队 + 保留的历史 domain-expert.png），随 git 分发
├── docs/
│   ├── REDTEAM-REPORT.md                           # 红队审查报告（5 维度 · 缺陷 · 回归证据）
│   ├── arbitration-L4L5-live-test.md               # 冲突仲裁 L4/L5 真实团队实测记录
│   ├── harness-eval-report-v2.0.2.md               # Harness 改造前基线（0/12）
│   ├── harness-iteration-loop.md                   # Harness 迭代闭环状态文件 · 断点续跑 SSOT
│   └── VERIFICATION-REPORT.md                  # v2.5.7 交付验证记录（四种状态标注）
├── decisions/                                       # ★ 设计裁决 ADR（O2 外置 · 四态标注 · 与台账双向引用）
│   ├── ADR-0022.md                                  # 熔断阈值放宽语义：告警+留痕不拦截（对应审计 #22）
│   └── ADR-0028.md                                  # 协议↔落盘跨层绑定契约 1–4（对应审计 #28）
├── feedback/                                        # ★ 反馈层（单次要求 / 长期规则 / 认可样例）
│   ├── RULES.md                                    # 转化优先级 · 晋升条件 · 规则上限 24 条
│   ├── RECORDS.jsonl                               # 结构化反馈记录（机器真值源）
│   └── accepted/                                   # 认可样例 EX-01 / EX-02 / EX-03
├── .gitignore
├── README.md
├── WORKMAP.md                                       # ★ 一页工作地图（任务/步骤/依赖/验收/人工确认点）
├── workmap.json                                     # ★ 工作地图机器真值源
├── CHANGELOG.md                                     # 版本变更历史
├── CONTRIBUTING.md                                  # 贡献流程与协议变更政策
├── settings.json                                    # Team 型包根必需（agent 指向主理人）
├── test-prompts.json                                # 3 个真实任务样例 + assertions 断言清单
└── LICENSE                                          # MIT
```

> **一致性约定**：`avatars/` 随 git 分发（不写入 `.gitignore`），以保证 `git clone` 与 Release tarball 两条安装路径产出的包完全一致。若将来改为仅随 Release 资产分发，必须同步修改本节结构树、下方三条安装说明与 `.gitignore`。

## 使用方式

1. 在 WorkBuddy 中加载本专家团
2. 主理人（沈知枢）会主动触发 FREEZE 协议评估信息完整度
3. 信息不足时调度问清源做 5 轮×5 问澄清
4. 信息充分时按 SOP 进入 ALIGN → EXECUTE → REVIEW
5. 严复回主导复评闭环，必给维持/升档/降档/止损四项决策之一

**工作系统入口（v2.5.7 起）**：先读 [`WORKMAP.md`](./WORKMAP.md) 一页看懂任务/阶段/依赖/验收；用 `python3 scripts/rot.py check` 复跑全部门禁并取证据；反馈按 [`feedback/RULES.md`](./feedback/RULES.md) 转化为工具修复、程序检查或认可样例。四种结果状态（自动验证通过 / AI 评估通过 / 人工确认通过 / 尚未验证）禁止混标。

## 门禁体系现状

本包的门禁分四层：**正向校验器**（干净仓库应全绿）、**注入式负例自测**（证明校验器不是永远返回 0）、**联邦防漂移门禁**（防 vendor 副本被静默改写）、**工作系统结构检查**（v2.5.7 新增，防「操作说明与真实工具/文档/样例脱节」）。CI 共 **25 个门禁 step**（20 静态 + 4 结构检查 + 1 文档差集）；workflow 定义 `- name:` 27 条（25 门禁 + `Checkout` + `Setup Python`），CI 实测 run 总 step **31**（另 +4 自动 step：Set up job / Post Setup Python / Post Checkout / Complete job）。

### 第一层 · 正向校验器（4 套）

| 校验器 | 检查项 | 防什么 |
|--------|--------|--------|
| `scripts/manifest_check.py` | **C1–C13** | 双 manifest 对等 / 资产完整性 / 版本一致 / 废弃表述扫描 / 契约章节 / frontmatter 结构 / 成员 ID 五处一致性 / Team settings.json |
| `scripts/harness_eval.py` | **H1–H12** | Harness Engineering 12 项设计模式（路由单一事实源、Loop 硬停止、per-step verification、失败熔断等）退化 |
| `scripts/routing_eval.py` | **R1–R6**（实测 **51** 项） | 路由结构一致性：成员集合 / 触发词 / 条目结构 / 工具名形态 / 工具集合双向相等 / 真实 MCP 清单对照（R6 需真实 MCP 清单，CI/git-clone 态显式 SKIP 且不计 FAIL） |
| `skills/research-orchestration-workflow/scripts/protocol_check.py` | **三个 suite** | 协议合规：信封 **37** / 冲突仲裁 **5** / 集成仿真 **10**（含流水线成员真值源断言） |

### 第二层 · 注入式负例自测（4 套）+ 阶段名归一化自测（1 套）+ 运行时护栏（5 套）

| 自测脚本 | 用例数 | 证明什么 |
|----------|--------|----------|
| `scripts/manifest_check_selftest.py` | **31** 条 | manifest / 资产 / 版本 / 术语（C8 全 13 条规则含 N27 批量回归）/ 市场清单 / settings.json / 成员 ID（含声明位互换 / 重复 ID / 目录删除 fail-closed）/ 宿主接管自愈（N31）各类破坏都能被检出 |
| `scripts/harness_eval_selftest.py` | **14** 条 | H1–H12 每项设计检查被破坏时都能被检出 |
| `scripts/routing_eval_selftest.py` | **12** 条 | R1–R6 各类路由破坏都能被检出（含 raw_probe 未归一化护栏，该护栏为准备阶段防自愈夹具掩盖真实缺陷，不计入用例数） |
| `skills/research-orchestration-workflow/scripts/protocol_check_selftest.py` | **14** 条 | 协议三个 suite 的退出码链路与判定分支都真实有效（含 list 形态分支破坏 N10 / 流水线幽灵成员 N11） |
| `scripts/test_phase_normalization.py` | **26** 条 | 阶段名归一化 shim 的映射与透传行为正确 |

另有 `tests/test_state_ceilings.py`（**4** 条）：锁定编排层四项硬上限的语义分层——turns/tokens 触顶为告警（不截断）、max_time/failures 为终态熔断，任何一层的语义被误改立即红。

另有 `tests/test_state_io_guards.py`（**10** 条，R3）：state_io 输入护栏——checkpoint 形态归一化（`state://cp-NNN` 与裸名等价）、task_id 消毒（拒绝路径穿越）、不带检查点推进的回归护栏。逐条独立取 rc，负例同时断言失败原因归属被测分支且无裸堆栈；3 组注入破坏实验证明会红。

另有 `tests/test_lead_source_of_truth.py`（**6** 条，R5）：主理人双重事实源一致性——C12 的 `agentName` 必须与 C13 的声明位（`leadAgent` + `members[].role=lead`）一致，合法换主理人放行、单字段漂移精确变红，`settings.json` 跟随。

另有 `tests/test_state_runtime_sequencing.py`（**8** 条，R6）：运行时序护栏——终态（`done` / `aborted`）不得被事后超时翻案、熔断阈值只收紧不放宽、`turns_used` 取 `max(已落盘值, turn)` 不冲掉上报观测值。3 组注入破坏实验证明会红。

另有 `tests/test_state_file_robustness.py`（**12** 条，R7）：状态文件结构健壮性——合法 JSON 但缺关键字段一律 rc=3 且逐条指名字段、不静默重建、被拒后状态文件逐字节未变；触顶文案归属告警层；cp 编号必须等于阶段序号且不可复用、marker 每次重写；SIGKILL 留下的已确认孤儿 tmp 被清理。4 组注入破坏实验证明会红。

另有 `tests/test_observe_and_spawn_ledger.py`（**54** 条，P0-1/P0-3）：观测层闭环——spawn 账本白名单校验、计划 vs 实到对账、跨团队产出归属区分（ROT 12 成员 ID 白名单 vs 他团产出）、`tokens_used` 未上报记 null（禁止用 0 冒充未上报）、`state_io status` 只读无副作用（连续两次调用后状态文件 sha256 一致）。自包含夹具（临时目录现造，不依赖本机私有环境）。

### 第三层 · 联邦防漂移门禁（1 套）

| 门禁 | 检查项 | 防什么 |
|------|--------|--------|
| `tests/test_vendor_core.py` | **V1–V6** | 比对 `vendor/shared-core/` 与联邦真源的 sha256 清单，防 vendor 副本被静默漂移；联邦真源缺失时显式 SKIP 且不计 FAIL |

### 第四层 · 工作系统结构检查（4 套，v2.5.7 新增）

| 检查 | 内容 | 防什么 |
|------|------|--------|
| `scripts/workmap_check.py` | **W1–W12**：阶段依赖无环 / 工具路径存在 / 每条验收条件有程序检查或显式交人工 / 地图与人读视图、样例断言不漂移 / **门禁登记集合与 `rot.py` 注册表双向相等（W9 由魔数改为派生）** | 工作地图退化为又一纸说明 |
| `--self-test` | 9 组注入破坏，每组精确命中一个检查项 | 校验器永远返回 0 |
| `scripts/sample_check.py --self-test` | 9 条断言正例 PASS / 反例 FAIL | 断言形同虚设 |
| `scripts/rot.py feedback` | **F1–F8**：反馈记录字段 / 承接检查真实存在 / 长期规则上限 / 认可样例未冒充用户确认 | 规则无限膨胀、口头已修复 |
| `scripts/host_guard.py --check` | 宿主接管检测：包根 settings.json 缺失 / 损坏 / 健康三态判定（`--self-test` 4 用例；`rot.py check` 前置自动修复，C12 缺失时亦自愈） | 宿主（ExpertPluginService）分钟级反复删除 settings.json 导致 C12 连锁判红（11-15 / 11-16 实测 5+ 次） |

另有 `scripts/rot.py verify`（**V0–V11**）：把 README 发布契约第 5 条「全量文档差集核对」变成程序检查，逐项比对 `tests/`、`scripts/`、CI step、四处版本、版本历史顺序、状态文件、LEARNING 回流、提交前清单——根治 FM-R2-07 的累计型文档滞后；V0 额外校验统一 CLI 的慢门禁超时策略未被削弱。配 `scripts/rot.py selftest`（4 组注入式负例）证明 V0 会红。

> 统一入口：`python3 scripts/rot.py check` 一条命令跑完 24 条门禁（20 静态 + 4 结构），`rot.py verify` 单独跑文档差集（CI 第 25 个门禁 step）；逐条独立取 rc，把**检查对象 / 结果 / rc / 耗时 / 证据尾行**落盘到 `.harness-runs/verify/latest.json`。`--fast` 跳过的项标「尚未验证」，**不计入通过**。

### 为什么必须有注入式负例

只测正向（干净仓库 rc=0）无法区分「真的在检查」与「永远返回 0」——**这正是本项目历史上假绿的成因**：CI 的术语清单曾写成精确串，真实存在的违规因插入词而漏检，校验器照样返回 0。

每条负例的做法是：把仓库复制到临时目录 → 注入一处破坏 → 断言校验器 **rc=1** 且输出命中**预期的检查项文案**。第二个断言不可省略：只断言退出码会让「任何错误都算通过」，检查项本身失效也会被误判为通过。

### 负例设计的两条硬纪律

这两条是本项目反复踩坑换来的，任何新增负例都必须遵守：

1. **锚点唯一命中 + 替换后落盘校验**：注入前断言目标锚点在文件中只出现一次，注入后断言旧串消失、新串出现。否则锚点没命中会静默空转，测试仍然绿——假绿。
2. **一条负例只承载一个失败维度**：反例若自带无关的失败原因，那么无论被破坏的规则是否生效都会判「检出」——假绿。例如覆盖类校验必须让「覆盖完整」与「形态非法」两个维度正交。

## 适用场景

- 🎯 **科研选题规划**：硕博选题、跨学科方向探索、基金前期认知搭建
- 📚 **深度调研编排**：综述前情报图谱、文献策略、跨域融合方案
- ⚖️ **高价值决策**：投稿选刊、基金分档、风险/收益权衡
- 🔄 **方法学复评**：研究卡点诊断、证据等级审查、复评闭环

## 注意事项

- 团队创建必须且只能由主理人执行
- 所有成员调度必须经过"建立团队 → 调度成员 → 成员回传"流程
- 成员结论为准，主理人只做编排与汇编
- 必给分档 + 必给止损线 + 必给复评决策，禁止"待定/观察"

## 版本历史

- **v1.0.0** (2026-08-28)：初始版本，5 人团队 + 选题评分卡 Skill
- **v2.0.0** (2026-09-10)：六人团队（新增整合者顾合璧）+ 八阶段状态机 + ACP 通信协议（9 节）+ 冲突五级仲裁 + harness 12 组件运行时
- **v2.0.1** (2026-09-10)：发布卫生修复（清理误提交的编辑备份、加固 `.gitignore`、头像纳入 git 分发以统一 clone/tarball 产物、修复文档悬空链接与结构树）。协议与运行时**行为无变更**，属纯打包层补丁。
- **v2.0.2** (2026-09-10)：修复**一键安装失效**——补入缺失的市场清单 `marketplace.json`（两份），使 `/plugin marketplace add` 真正可用；`scripts/manifest_check.py` 增至 C1–C10（46 项）。协议与运行时**行为无变更**。
- **v2.1.0** (2026-09-18)：Harness Engineering 升级——`domain-expert` 拆为 3 个 atomic subagent；新增 `agent-registry.md` 路由单一事实源、safe/moderate/dangerous 权限三档、Loop 硬停止、per-step verification、阶段边界 compact、4 项 observability metrics、LEARNING.md 跨会话记忆、harness_eval H1–H12。
- **v2.1.1** (2026-09-19)：新增 `harness_eval_selftest.py`（dev-only 负例工具），运行时行为无变更。
- **v2.1.2** (2026-09-30)：atomic 拆分残留补全（4 处死引用、六/八阶段表述、maxTurns 消歧义）；协议统一为 result_envelope v2.4；CI 纳入 harness 校验。回归 12/12 + 63/63 + 17/17 + 13/13。
- **v2.2.0** (2026-11-07)：从零独立诊断后的补全完善版。恢复包根 `settings.json`（官方校验 0 error）+ manifest C12 护栏；新增 `state_io.py` 状态持久化与断点续跑（治协议 §3 纸面 schema）；harness_eval 根定位修复；routing_eval 结构一致性评估；README/CHANGELOG/LEARNING 历史欠账补齐。两轮独立交叉验证后修复 3 个门禁假绿（R3/H6 权限档章节漏检、routing selftest 自愈夹具掩盖真实缺陷）与 1 个方向性错误（protocol_check 校验废弃 ACP v2.0），并补齐文档计数与两份 marketplace.json 的八agent 描述。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.3.0** (2026-11-08)：残留风险工程化收口。routing_eval 升至 **R1-R6 共 39 项**——R5 工具集合一致性扩展到全部 8 个成员（分级解析：atomic 四类 + 双向相等；非 atomic 零工具授权，①②③ 类 token 即 FAIL，跳过对中文叙述误报率高的 ④ `+` 槽位分支）；新增 **R6 工具真实性校验**（对照真实 MCP 清单硬校验 registry 全部 `mcp__` 名，清单不可得的 CI/git-clone 态显式 SKIP 且不计 FAIL）；selftest 增至 12 例（N10 非 atomic 注入 / N12 伪造 server 名 + 真实清单 fixture）。官方 `validate_expert.py` 的安装路径限制已在本文档化。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.4.0** (2026-11-09)：Harness 迭代进化 R1 首轮全闭环。四阶段硬门控走完一轮，门禁体系从一层升为**三层**（正向校验器 / 注入式负例自测 5 套 91 条 / 联邦防漂移）：manifest 升至 **C1–C13**（新增 C13 成员 ID 集合一致性，以 `agents/*.md` 文件名为机器真值源逐处比对 8 个目标）、protocol 主套件 16 → **37**、新增 `protocol_check_selftest.py`（13 条）与 `test_phase_normalization.py`（26 条）；`state_io.py` 状态机代码化（按序推进 / 熔断 / 预算 / metrics / `fail` 子命令）；C8 豁免机制声明化；shim 命中 core 加 sha256 硬校验。新建 `docs/harness-iteration-loop.md` 作为迭代断点续跑的单一事实源。回归 **12 套门禁全绿** + 4 组独立负向实锤。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.4.1** (2026-11-09)：发布介质自洽性补丁。v2.4.0 的 release 资产 `rot-v2.4.0.tar.gz` 已补齐，但其 tag 指向 `90a1c36`——**早于**修正「安装方式 3」链接的 commit，导致 tarball 内的 README 仍写「方式 3 只能安装到 v2.1.2」，介质与自身文档矛盾。按发布纪律（tag 不重写、不重打已发布资产以免「资产内容 ≠ tag 内容」）不改 v2.4.0，改发本补丁版：方式 3 改指 v2.4.1 资产。协议、运行时、门禁**行为无变更**。
- **v2.5.0** (2026-11-09)：R2 覆盖矩阵盲区修复。16 组真实破坏实验逐条验证「每条门禁分支都有会红的测试盯着」，修复：编排层上限语义失真（turns/tokens 触顶=告警，max_time/failures=终态熔断，新增 `tests/test_state_ceilings.py` 4 用例锁定）；流水线幽灵成员无门禁（集成段新增真值源断言 9→10 项）；protocol selftest N10 重构（消除与 N6 的重复）+ N11 新增（13→14 条）；manifest selftest 补 N27（C8 七条缺口规则批量回归）+ N28/N29/N30（C13 声明位互换/重复 ID/目录删除）（26→30 条）；CI 补熔断段 + 语义锁定 step（门禁 step 12→14）；跨市场 description 漂移实锤并统一，C2 对等校验纳管 description（73→74 项）。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.5.1** (2026-11-10)：R3 输入护栏收口。Phase A 再诊断（断言交互 + 运行时序）实锤：checkpoint 形态契约断裂——协议标准形态 `state://cp-NNN`（protocol_check 的 `CHECKPOINT_POINTER_PATTERN`）传给 `state_io.py` 旧实现会拼出 `checkpoints/state:/cp-NNN.md` → 裸 Traceback（P0）；task_id 含 `/` 或 `..` 可越界落盘（P1）。修复：`_normalize_checkpoint_name` 双形态归一（空值=不带、非法=拒绝三态语义）+ `main()` 统一入口 task_id 消毒（非法 rc=2）；同步修复修复过程引入的回归（不带检查点的推进被误拒）。新增 `tests/test_state_io_guards.py` 10 条注入式护栏（3 组破坏实验证明会红）；CI 门禁 step 14→15。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.5.2** (2026-11-10)：R4 遗留双闭环。① cp 检查点清单动态化——集成段的 `cp-001~cp-008` 硬编码改为从 `state_io.PHASES` 长度生成（检查点编号 = 阶段序号），成员增删阶段时两侧自动同步，单侧漂移由「阶段序列一致」断言拦截（双向破坏实锤）；PHASES 加载失败 fail-closed 判红不静默回退。② selftest IO 提速——`make_copy` 首选 APFS `cp -cR`（clonefile 写时复制，0.39s/次 vs copytree 3.0s/次），CoW 写时断链使 mutate 天然不回流 pristine；回退链 cp -cR → Python 硬链接（detach 防回流）→ copytree。实测 manifest selftest **330s → 48s**、routing selftest **64s → 10s**。行为无变更（测试基建优化）。
- **v2.5.3** (2026-11-10)：R5 组合态盲区修复。断言组合态审计（11 组实验）实锤 C12×C13 **主理人双重事实源**：`agentName`（C12 读）与 `leadAgent`+`members[].role=lead` 声明位（C13 读）是两个独立事实源——三处同步漂移到同一普通成员时 74 项门禁全绿（合法换主理人无从与劫持区分）。修复：C12 以 C13 的声明位为唯一事实源，`agentName` 降级为兼容字段（存在但 ≠ 声明位即红）。新增 `tests/test_lead_source_of_truth.py` 6 条锁定（M1 基线 / M2 合法换主理人放行 / M3-M5 三种单字段漂移精确红 / M6 settings 跟随）；CI 门禁 step 15→16。其余 10 组组合实验验证为设计正确（熔断×force、熔断×init 幂等、done×resume、集合语义等）。
- **v2.5.4** (2026-11-10)：R6 运行时序审计。13 组运行时序实验实锤 **2 个 P0 + 2 个 P1**：① **终态污染**——`resume`/`budget` 的 `max_time` 守卫只排除 `aborted` 漏了 `done`，且 `budget` 完全没有终态守卫，导致已 finish 成功的任务事后超时会**被翻成 `aborted`**（`success_rate=1` 与 `status=aborted` 自相矛盾）；② **熔断可绕过**——`fail --max-failures` 能抬高阈值，「每次 fail 自带更大阈值」让熔断彻底失效（实测 8 次失败后仍 `running`）；③ **观测数据静默丢失**——`advance` 用 `turn` 覆盖 `turns_used`，把主理人上报的观测值冲回小值。修复：新增 `_is_terminal()` 统一终态判定 + `budget` 补守卫；熔断阈值改为**只收紧不放宽**；`turns_used` 改取 `max(已落盘值, turn)`。新增 `tests/test_state_runtime_sequencing.py` 8 条锁定（3 组注入破坏证明会红）；CI 门禁 step 16→17。其余 7 组运行时序实验验证为设计正确（8 路并发无丢更新、init 幂等、JSON 损坏全 fail-fast 等）。
- **v2.5.5** (2026-11-10)：R7 状态文件健壮性审计。11 组状态文件实验实锤 **2 个 P0 + 3 个 P1**：① **半损坏状态文件 → 裸 Traceback**——`load_state` 原先只做 JSON 解析层校验，文件是合法 JSON 但缺关键字段时（被外部改写 / 旧版本状态文件 / 部分写盘后编辑），下游子命令直接 `state["phase"]` / `state["status"]` → 裸 `KeyError`，实测 **13 组子命令 × 损坏形态组合全部命中**；② **缺 status 时 budget/fail 假绿**——rc=0 放行，把「未知状态」静默当成 running 继续写盘，等于凭空替主理人断言状态；③ **budget 触顶文案宣称「熔断」实为告警**——registry 明确 turns/tokens 是告警层、只有 max_time/failures 才是终态熔断层，原文案会让调用方误以为 status 已变 aborted（FM-R2-03 同族复发）；④ **检查点编号与阶段序号解耦**——协议 §3 约定 cp 编号 = 阶段序号，原实现只校验形态，编号可乱写 / 可复用 / marker 因 `if not marker.exists()` 永不重写，三者都会破坏 protocol_check 的 HANDOFF 跨层校验；⑤ **SIGKILL 崩溃留下孤儿 tmp**——`_state.json.tmp.<pid>` 永久残留，反复崩溃即无界堆积的磁盘泄漏。修复：新增结构层校验 `_validate_state_shape`（缺字段 / 类型非法 / 取值非法一律 rc=3 且逐条指名字段，**不静默重建**）、触顶文案改为「告警层」、`advance` 强制 cp 编号 = turn 对应编号（乱写与复用均 rc=1 拒绝）+ marker 每次重写、写盘前清理**已确认孤儿**的 tmp（`os.kill(pid,0)` 探测持有进程已死才删）。新增 `tests/test_state_file_robustness.py` 12 条锁定（4 组注入破坏实锤证明会红）；CI 门禁 step 17→18。
- **v2.5.6** (2026-11-10)：发布介质自洽性补丁（纯文档，运行时与门禁行为无变更）。R3–R7 连续五轮快速迭代后，已发布的 `rot-v2.5.5.tar.gz` 内 README / CONTRIBUTING 的门禁计数、结构树与提交前清单滞后于仓库实际（结构树缺 R5/R6/R7 三套测试、集成仿真 `9/9` 与协议负例 `13 条` 两处自相矛盾、版本历史段逆序）；`LEARNING.md` 的 Task 记录停在 R3；状态文件 §10.1 仍写「R7 起始状态」且 §10 章节编号错乱。按发布纪律「已发布 tag 不重写、已发布资产不重打包」，不改 v2.5.5，改发本补丁版：文档口径全量对齐、示例资产名去掉版本字面量（根治复发点）、提交前必跑清单补齐 18 个门禁 step 对应命令、状态文件推进到 R8 入口、LEARNING 补 R4–R7 四轮回流并新增 FM-R2-07。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.5.7** (2026-11-10)：从「操作说明驱动」升级为**结构清晰、工具可靠、结果可验证、能持续自我改进**的工作系统。新增一页 [`WORKMAP.md`](./WORKMAP.md) + 机器真值源 `workmap.json`（任务/阶段/依赖/验收/人工确认点）；统一 CLI `scripts/rot.py`（check / verify / sample / feedback / roadmap / report），一条命令跑完 22 条门禁并落盘「检查对象·结果·证据」结构化报告；`workmap_check.py` W1–W12 与 `sample_check.py` A1–A9 把原先只有文字的验收条件转成会红的自动检查；3 个真实任务样例追加 `assertions` 字段并获得执行器；`feedback/` 层建立认可样例、单次要求 vs 长期规则区分、转化优先级与 24 条规则上限；`rot.py verify` 把发布契约第 5 条脚本化（V1–V10）。原有三层门禁、state_io、topic_scoring、人设注入与失败回流判据**全部保留**，运行时行为无变更。详见 [CHANGELOG.md](./CHANGELOG.md)。
- **v2.5.8** (2026-11-12)：统一 CLI 可靠性补丁（工具修复，运行时/协议/评分/状态机行为零变更）。实测 `rot.py check` 全量串行时 `manifest_check_selftest` 因 IO 竞争撞上统一 240s 超时 → 被判 `rc=137`「尚未验证」→ 汇总误报 NOT GREEN；单独执行同一脚本 rc=0 / 30 条全过（138s），证明是**阈值误伤而非门禁失效**。修复：慢门禁改用独立超时（`SLOW_TIMEOUTS` 900s / `DEFAULT_TIMEOUT` 240s），**超时依然不算通过**的语义不变。补 `rot.py selftest` 4 组注入式负例 + `rot.py verify` V0 静态策略校验，挂在既有 CI 文档差集 step 内（门禁 step 仍 23 / 总 29）。改造后 `rot.py check` **22/22 ALL GREEN**。详见 [CHANGELOG.md](./CHANGELOG.md)。

## 安装方式（四种并存）

### 方式 1 · Marketplace 一键添加（推荐）

本仓库**自我托管为一个市场**：仓库根同时是市场根（`.claude-plugin/marketplace.json` / `.codebuddy-plugin/marketplace.json`）
与插件根（`plugin.json`），市场条目用 `"source": "./"` 指回仓库自身。

适用于 **Claude Code** 与 **WorkBuddy**（两者共用同一套 marketplace 协议）：

```bash
# Claude Code 与 WorkBuddy 命令相同
/plugin marketplace add virologist/research-orchestration-team
/plugin install research-orchestration-team@tzuvet-experts
```

> 市场名为 `tzuvet-experts`（定义在市场清单的 `name` 字段），因此安装命令须写成
> `<插件名>@<市场名>`。若省略 `@tzuvet-experts`，在只注册了一个市场的环境下通常也能解析。

### 方式 2 · 手动 git clone + 拷贝

```bash
# 克隆仓库
git clone https://github.com/virologist/research-orchestration-team.git

# WorkBuddy 用户级加载路径
cp -r research-orchestration-team ~/.workbuddy/plugins/marketplaces/my-experts/plugins/

# Claude Code 用户级 skills 路径
mkdir -p ~/.claude/skills
cp -r research-orchestration-team ~/.claude/skills/research-orchestration-team
```

### 方式 3 · GitHub Release tarball

下载 [最新 release](https://github.com/virologist/research-orchestration-team/releases/latest) 页面的 tarball（资产名形如 `rot-vX.Y.Z.tar.gz`，实际版本以 release 页面为准）→ 解压 → 按方式 2 拷贝。

> tarball 内容与 `git clone` 一致（含 `avatars/` 与包根 `settings.json`），已剔除编辑备份等本地产物。
> **链接不写死版本（v2.5.0 起）**：统一指向 `releases/latest` 页面，避免每次发版都要改 README。此前方式 3 写死 `rot-v2.4.1.tar.gz`，v2.4.0 曾因同类滞后专门发过 v2.4.1 补丁版——这是该复发点的根治。下载前请在 release 页面确认实际资产名。
> **历史缺口**：v2.2.0 与 v2.3.0 两个 release 未附带 tarball 资产；**自 v2.4.0 起已补齐**，方式 3 现在可直接安装到最新版。

### 方式 4 · 开发测试（`--plugin-dir`）

```bash
# Claude Code 本地开发模式
claude --plugin-dir ./research-orchestration-team
```

## 三种 agent 工具的兼容性

| 工具 | 清单文件 | marketplace 命令 | 加载路径 |
|------|---------|-----------------|---------|
| **Claude Code** | `.claude-plugin/plugin.json` + `marketplace.json` | `/plugin marketplace add` | `~/.claude/skills/` 或 `--plugin-dir` |
| **WorkBuddy** | `.codebuddy-plugin/plugin.json` + `marketplace.json` | `/plugin marketplace add` | `~/.workbuddy/plugins/marketplaces/my-experts/plugins/` |
| **Claude Desktop** | 通过 MCP bridge 包装 | 暂不支持 marketplace，需手动装 | 桥接方案尚未落地（**无确定版本**，原计划的 v2.1 已顺延），当前请按方式 2 手动安装 |

> **为什么需要 `marketplace.json`**：`/plugin marketplace add owner/repo` 要求仓库根存在
> `.claude-plugin/marketplace.json`。仅有 `plugin.json` 的裸插件仓库无法通过该命令添加
> —— v2.0.1 及更早版本的 README 曾把「一键添加」写成推荐方式，但实际会失败，v2.0.2 已修复。

> 本仓库双 manifest 共存：`.claude-plugin/` 与 `.codebuddy-plugin/` 指向同一组组件。两份元数据保持同步（每次改 agent 必须 review 两份 manifest）。

## 引用本包

```bibtex
@misc{research_orchestration_team_2026,
  author = {TZUVet},
  title = {Research Value-Driven Research Orchestration Team},
  year = {2026},
  publisher = {GitHub},
  url = {https://github.com/virologist/research-orchestration-team}
}
```

## 反馈与贡献

- Issues: https://github.com/virologist/research-orchestration-team/issues
- 详细贡献流程见 [CONTRIBUTING.md](./CONTRIBUTING.md)
- 版本变更历史见 [CHANGELOG.md](./CHANGELOG.md)

### 文档索引（`docs/`）

| 文档 | 内容 |
|------|------|
| [docs/REDTEAM-REPORT.md](./docs/REDTEAM-REPORT.md) | 红队审查报告：5 维度诊断、缺陷清单与根因、修复方案、回归证据 |
| [docs/arbitration-L4L5-live-test.md](./docs/arbitration-L4L5-live-test.md) | 冲突仲裁协议 §7 第 4/5 层（升级主理人 / 用户裁决）的真实团队实测记录 |
| [docs/harness-eval-report-v2.0.2.md](./docs/harness-eval-report-v2.0.2.md) | Harness 改造前基线快照：v2.0.2 在 12 项设计模式上 0/12 符合 |
| [docs/harness-iteration-loop.md](./docs/harness-iteration-loop.md) | Harness 迭代进化状态文件：每轮「诊断 → 构建 → 测试&debug → 再诊断」闭环的断点续跑单一事实源 |
| [docs/VERIFICATION-REPORT.md](./docs/VERIFICATION-REPORT.md) | v2.5.7 交付验证记录：自动验证 / AI 评估 / 人工确认 / 尚未验证 四状态不混标 |

## §5 · OneDrive 镜像同步（云备份契约）

仓库存在三处真值源：

| 位置 | 角色 | 路径 |
|------|------|------|
| **canonical** | 编辑、CI 校验、WorkBuddy 实际加载 | `~/.workbuddy/plugins/marketplaces/my-experts/plugins/research-orchestration-team/` |
| **GitHub 远端** | 公开/私有仓库 | `virologist/research-orchestration-team`（PRIVATE） |
| **OneDrive 镜像** | 只读云备份，跨设备可用 | `~/Library/CloudStorage/OneDrive-Personal/GPT/Claude/research-orchestration-team/` |

**发布契约**：每次 push 到 GitHub 之后，必须把 OneDrive 镜像 fast-forward 到同一 commit。**v2.0.1 → v2.0.2 期间发生过漏同步**，原因是没有明文契约——本节即是修补。

**发布前强制检查（v2.5.0 起，逐条核对）**：

1. **tag 只打在 CI 绿 commit 上**——`gh run list` 核到 `conclusion=success` 且 `headSha` 等于待打 tag 的 commit。
2. **资产必须 `git archive <tag>` 生成**，禁止手工修改资产内容——保证「资产内容 == tag 内容」。v2.4.0 的教训：重打已发布资产比文档过期更严重。
3. **打包前确认 README「方式 3」不含具体版本字面量**（已改为 `releases/latest` 通用链接）；CHANGELOG 版本段保持倒序。
4. **解包核对**：资产内 README 头部版本行 == tag 版本、关键门禁脚本齐全、无 `.git/` 与本地备份产物，之后才上传。
5. **全量文档差集核对（v2.5.6 起，FM-R2-07 根治项）**：逐项比对 `tests/` 真实文件清单 ↔ README 结构树 ↔ 门禁体系现状 ↔ CONTRIBUTING 提交前必跑清单；CI workflow 的 `- name:` 清单 ↔ 本地命令清单；用例数 ↔ CHANGELOG 回归证据表；版本历史段顺序；状态文件 `docs/harness-iteration-loop.md` §10.1 的入口轮次与 §10 章节编号；`LEARNING.md` 的 Task 记录最新轮次。**若已发布 tag 的资产内文档滞后，不改该 tag / 不重打包，改发纯文档补丁版**。

```bash
# 1. 统一入口（推荐）：一条命令跑完 24 条门禁并落盘结构化证据
python3 scripts/rot.py check       # 24 条门禁 + 结构化证据
python3 scripts/rot.py verify      # 文档差集 V0–V11
python3 scripts/rot.py selftest    # 超时策略注入式负例
python3 scripts/rot.py feedback    # 反馈记录 F1–F8
python3 scripts/rot.py observe --workspace <项目根>   # 真实运行观测：计划 vs 实到对账 + 4 metrics 采集情况

# 2. 在 canonical 仓库推送
cd ~/.workbuddy/plugins/marketplaces/my-experts/plugins/research-orchestration-team
git push origin master
# 打包：资产内容严格等于 tag 内容（prefix 与方式 2 的目录名一致）
git archive --format=tar.gz --prefix=research-orchestration-team/ vX.Y.Z \
  -o /tmp/rot-vX.Y.Z.tar.gz
gh release create vX.Y.Z --repo virologist/research-orchestration-team \
  --title "..." --notes-file /tmp/release-notes.md /tmp/rot-vX.Y.Z.tar.gz

# 2. 同步 OneDrive（**必做**，否则云镜像会落后）
cd ~/Library/CloudStorage/OneDrive-Personal/GPT/Claude/research-orchestration-team
git pull --ff-only
git rev-parse HEAD    # 确认与 remote master 一致

# 3. 健康检查（本地跑全部校验脚本 + 官方校验器）
cd ~/.workbuddy/plugins/marketplaces/my-experts/plugins/research-orchestration-team
python3 scripts/manifest_check.py                 # C1–C13，含成员 ID 一致性与 Team settings.json
python3 scripts/manifest_check_selftest.py        # 注入式负例自测：31/31 条行为均符合预期
python3 scripts/harness_eval.py                   # H1–H12（根定位已改为 __file__，任意目录可调）
python3 scripts/harness_eval_selftest.py          # harness 注入式负例自测：14/14 条行为均符合预期
python3 scripts/routing_eval.py                   # 路由结构一致性 R1-R6：51/51 PASS（R6 需真实 MCP 清单，CI 态显式 SKIP）
python3 scripts/routing_eval_selftest.py          # 路由注入式负例自测: 12/12 PASS
python3 tests/test_vendor_core.py                 # 联邦防漂移 V1–V6
python3 skills/research-orchestration-workflow/scripts/protocol_check.py envelope    # v2.4 主套件 37 + legacy 12
python3 skills/research-orchestration-workflow/scripts/protocol_check.py conflict    # 冲突仲裁 5/5
python3 skills/research-orchestration-workflow/scripts/protocol_check.py integration # 集成仿真 10/10
python3 skills/research-orchestration-workflow/scripts/protocol_check_selftest.py    # 协议注入式负例自测 14 条（14/14 全过）
python3 scripts/test_phase_normalization.py                                          # 阶段名归一化自测 26 条
python3 tests/test_state_ceilings.py               # 编排层上限语义锁定 4 条（R2）
python3 tests/test_ceiling_relaxation_guard.py     # #22 熔断放宽护栏 6 条（ADR-0022）
python3 tests/test_state_io_guards.py              # state_io 输入护栏 10 条（R3）
python3 tests/test_lead_source_of_truth.py         # 主理人双重事实源 6 条（R5）
python3 tests/test_state_runtime_sequencing.py     # 运行时序 / 终态污染 8 条（R6）
python3 tests/test_state_file_robustness.py        # 状态文件健壮性 / cp 编号 12 条（R7）
python3 tests/test_cross_layer_binding.py          # #28 跨层绑定契约 8 条（ADR-0028）
python3 tests/test_v4_set_check.py                 # R4 V4 step↔gate 集合比对负例 7 条
python3 tests/test_f7_confirmation_anchor.py       # F7 授权锚点护栏 7 条（无锚点/类型不符/锚点不存在仍红）
python3 tests/test_observe_and_spawn_ledger.py     # 观测层 + spawn 账本 + token 语义 54 条（P0-1/P0-3）
python3 tests/test_team_lead_member_coverage.py    # 主理人路由覆盖率 5 条（P0-2：12 成员接线 + 授权硬约束）
python3 tests/test_v11_count_check.py              # V11 计数一致性门禁注入负例（P1-3：篡改/锚点失效/声明全删/注入不自洽/声明位漂移 E1–E7 均必红）
python3 skills/research-orchestration-workflow/scripts/state_io.py resume --help     # 状态持久化工具存在性自检
python3 skills/research-orchestration-workflow/scripts/topic_scoring.py --topic probe \
  --originality 8 --feasibility 7 --value-density 9 --data-availability 7 \
  --competition 6 --cognition 8 --resource-fit 7 --sustainability 7
python3 /Applications/WorkBuddy.app/Contents/Resources/app.asar.unpacked/resources/plugins/workbuddy-builtin/skills/expert-manager/scripts/validate_expert.py .   # 官方校验：0 error
```

> **validate_expert.py 的已知限制**：该校验器内部硬编码要求包位于 `~/.workbuddy/plugins/marketplaces/my-experts/plugins/` 之下——对 tempfile 副本运行必报「专家不在专家目录下」（环境性误报），且 CI checkout 目录天然不满足安装路径，故这一项**只能安装态原位运行、无法纳入 CI**。上例 `cd` 到安装路径后原位执行即为正确用法。

> **为何不自动化**：OneDrive 是只读云备份，不是 critical path。手写契约比 launchd cron / WebDAV 推送简单可靠，且无凭据泄漏面。若未来团队规模扩大、需要 ≤1 天同步窗口，再考虑 GitHub Action + WebDAV（成本：OAuth + secret 配置）。

> **冲突处理**：OneDrive 路径永远只 `git pull --ff-only`，**禁止**在 OneDrive 路径做 commit 或 push。如果发现分歧（本地有未推送 commit 或 OneDrive 有本地没有的 commit），立即停下来排查，不要盲覆盖。
