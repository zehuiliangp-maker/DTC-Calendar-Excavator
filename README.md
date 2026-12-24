# DTC Calendar Excavator

按品牌、市场和日期还原独立站的历史促销档期和新品发布。每场活动都能追溯到官网存档。可选择登录 Milled 采集营销邮件，在卡片中查看关联的邮件原文和发送时间。

**[下载交互报告](examples/report.html) · [查看原始数据](examples/result.json) · [使用 Skill](skills/marketing-calendar/SKILL.md)**

当前版本为 `0.1.0-alpha.8`。支持新调研、从断点继续、校验已有 JSON 和生成离线 HTML。自动检查覆盖结构和确定性跨记录规则，活动归属、商品身份和证据含义仍需由 Agent 复核。

## 报告样本

**EcoFlow 美国站，2026 年 1 月。** 唯一报告样本来自[官网实测](tests/ecoflow-us-2026-01-p08.md)，含 7 场主促、6 场子促销、36 项权益、3 组通用券条款、115 种销售组合和 288 条报价。另在 Winter Storm Sale 展示 4 个型号的批量起价。官网覆盖为 `partial`，`metadata.is_example` 保持 `false`。

下载 HTML 后用浏览器打开。点击 EcoFlow New Year Sale，展开 Benefits 对照签到最高减 8% 和同单购买两件指定配件减 8% 的条件。Coupon Terms 单列通用券期限。点击 Winter Storm Sale，在商品板块中展开 Bulk prices 查看额外批量起价。397 个商品位置中有 368 个保留商品卡的官网直链，其余位置链接至取价快照。打开外部来源需要联网。

使用样本时，请区分两种空列表。

- `new_releases` 为空。官网证据未确认当月有新品发布。
- `emails` 为空。Milled 档案访问受限，`coverage.milled.status` 为 `access_restricted`，发送量未知。

跨月报告可在 Campaign Timeline 右上角选择月份，也可拖动任一时间轴同步查看两条时间轴。灰色列表示调研期之外的日期，活动标签保留完整档期。

活动卡片中的 **Benefits、Products、Emails** 是同级板块，每次打开都默认收起。新品卡片的阶段和 Emails 也默认收起。点击新品名或阶段节点后，展开对应阶段查看型号。

展开 **Emails** 后，根据这场活动或新品的关联结果显示以下一种内容。

| 采集结果 | 卡片内容 |
| --- | --- |
| 有已核实的关联邮件 | 原始标题和市场当地发送时间。点击有链接的标题打开邮件原文 |
| 已完整检索，未找到关联邮件 | No Record on Milled |
| 未登录、跳过采集，或覆盖不足且没有已核实的关联 | View Emails on Milled |

本样本属于第三种。点击查询按钮会在新标签页按品牌关键词、市场和完整档期搜索。比如 EcoFlow New Year Sale 对应美国市场 2026 年 1 月 4–15 日。打开报告、卡片或展开板块均不会请求 Milled。搜索页可能重置日期或混入其他品牌，登录后请核对实际筛选条件。

## 开始一次调研

让支持本地文件和网页取证的 Agent 读取 [SKILL.md](skills/marketing-calendar/SKILL.md)。下面是一条完整的示例请求。

> 还原 EcoFlow 美国站 2026 年 1 月的营销日历，采用常规调研。

将品牌、市场、日期范围和调研深度换成你的目标。已提供的信息不必重复确认。常规调研优先看每日首尾和变化快照，深度调研查看相关页面的全部不同版本。

1. 新调研会询问是否采集邮件。也可直接在请求里写“同时采集邮件”或“只查官网”。选择采集时，若尚未登录，请在 Agent 浏览器里自行登录 Milled，无需向 Agent 发送密码或验证码。选择不采集或跳过登录时，跳过邮件采集和关联，官网调研照常进行。仅校验或渲染已有文件时不会询问或登录。
2. 登录后，Agent 按 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)核对品牌官方档案和市场，反馈账号可查日期、实际生效的筛选范围和未覆盖的区间。仅采集权限内的交集。按 [Wayback 指南](skills/marketing-calendar/references/wayback-guide.md)、[活动识别](skills/marketing-calendar/references/campaign-rules.md)和[权益整理](skills/marketing-calendar/references/benefit-guide.md)独立还原官网活动、新品和价格。再按[证据采纳规则](skills/marketing-calendar/references/decision-rules.md)关联邮件，邮件不补写官网字段。
3. 按[结果规范](skills/marketing-calendar/schemas/result.schema.json)和[跨记录校验指南](skills/marketing-calendar/references/validation-rules.md)复核。当前规则为 `Q1-Q328`，沿用 `0.7.0-draft`。[实测样本](examples/result.json)保留采集时的 `Q1-Q327`。既有 `0.6.0-draft` 文件仍可原样校验和渲染。另有[35 个历史校验案例](tests/validation-cases.md)和[Skill 模拟演练](tests/skill-walkthrough.md)可供复查。
4. 逐个品牌和市场交付 `result.json`、离线 `report.html`，另提供含所引截图的完整 ZIP。渲染受阻时先交付已验收的 JSON 和所引截图，标明 HTML 待补。必要校验未完成时不得将草稿作为正式结果。

## 校验与复现报告

以下命令从仓库根目录执行，使用 Python 3.10 或更高版本。建议使用虚拟环境。校验器需要 [requirements.txt](skills/marketing-calendar/requirements.txt) 中的依赖。Linux 需有可用的 IANA 时区数据。

```sh
python3 -m pip install -r skills/marketing-calendar/requirements.txt
python3 skills/marketing-calendar/scripts/validate.py examples/result.json --depth standard
```

换成实际文件路径。深度调研使用 `--depth deep`。加 `--json` 可取得结构化清单。退出码 0 表示自动检查没有错误，1 表示输入有误，2 表示参数、文件或运行环境问题。示例保留两项闪购轮次警告，另需人工复核两款太阳能板的代际差异。详见[校验指南](skills/marketing-calendar/references/validation-rules.md)。

生成 `result.json` 时保留邮件原始标题，其余展示文案按 [Q322](skills/marketing-calendar/references/data-management.md#q322) 写好英文。`validate.py` 对要求英文的字段中的非拉丁文字报错并指出字段路径，Agent 还需复核英文语义。通过验收后，`render.py` 只用 Python 标准库和[正式模板](skills/marketing-calendar/assets/report-template.html)渲染，不翻译或改写内容。子活动名称和档期保留，限购、保价等子活动说明只保存在 JSON 中。

```sh
python3 skills/marketing-calendar/scripts/render.py examples/result.json
```

默认写入输入文件同目录的 `report.html`，重复运行会替换旧报告。可使用 `-o runs/report.html` 指定新路径。脚本按品牌名匹配[本地图标](skills/marketing-calendar/assets/logos/)，未匹配时显示品牌首字。可用 `--logo path/to/logo.png` 指定图片。EcoFlow 图标来自[美国官网](https://us.ecoflow.com/cdn/shop/files/favicon_2_256x256_e534c0f6-6b74-4130-a8f5-654518529a56.webp?v=1741692068)。报告内嵌完整 JSON、字体和图标，分享前请核对原始证据与取舍记录。

安装校验依赖后用 `python3 -m unittest discover -s tests -p 'test_*.py'` 运行离线测试。仅测渲染可将文件名模式换为 `test_render.py`。

## 遇到问题时查哪份指南

| 需要处理的工作 | 入口 |
| --- | --- |
| 确认输入、拆分任务、从中断处恢复 | [任务管理](skills/marketing-calendar/references/task-management.md) |
| 还原截断的权益条款、拆合玩法、确定英文标题和分组 | [权益整理](skills/marketing-calendar/references/benefit-guide.md) |
| 复用缓存、修订批次、合并和编号 | [数据管理](skills/marketing-calendar/references/data-management.md) |
| 确认环境能力、限流与访问失败 | [工具策略](skills/marketing-calendar/references/tool-strategy.md) |
| 抽查证据、打包、部分交付和归档 | [验收与交付](skills/marketing-calendar/references/delivery-guide.md) |
| 旧版任务能否继续、哪些步骤要重做 | [规则变更记录](skills/marketing-calendar/references/changelog.md) |

选择本地工作区保存 `runs/` 和 `cache/`，与公开仓库分开。正式交付不包含工作批次、重试记录及原始缓存。取证无需安装仓库 Python 依赖。详见[开发进度](PROGRESS.md)和[EcoFlow 旧版历史样本](tests/ecoflow-us-2026-01.md)。许可协议待选定。
