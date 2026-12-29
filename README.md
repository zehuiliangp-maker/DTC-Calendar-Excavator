# DTC Calendar Excavator

按品牌、市场和日期还原独立站的历史促销档期和新品发布。每场活动都能追溯到官网存档。用双时间轴浏览每月活动、商品价格、适用条件及新品阶段。

**[查看三品牌报告样本](#报告样本) · [使用 Skill](skills/marketing-calendar/SKILL.md) · [校验与复现报告](#校验与复现报告)**

当前版本为 `0.1.0-alpha.12`，规则为 `Q1-Q331`。支持新调研、从断点继续、校验已有 JSON 和生成离线 HTML。自动检查覆盖结构和确定性跨记录规则，活动归属、商品身份和证据含义仍需由 Agent 复核。

## 报告样本

以下样本来自 [P08 第二轮深度实测](PROGRESS.md#p08-第二轮实测记录)，覆盖 2026 年 7 月 1 日至 11 月 30 日的美国站。下载任一品牌的 HTML 即可离线查看，无需另存 JSON。查看数据或复现报告时请选用同一行的文件。

| 品牌 | 离线报告 | 实测数据 | 主促 | 新品 | 推荐查看 |
| --- | --- | --- | ---: | ---: | --- |
| Jackery | [HTML](examples/jackery-us-2026-07_11/report.html) | [JSON](examples/jackery-us-2026-07_11/result.json) | 19 | 1 | 打开 11 月 4–18 日的 Jackery Black Friday，查看权益与商品报价 |
| EcoFlow | [HTML](examples/ecoflow-us-2026-07_11/report.html) | [JSON](examples/ecoflow-us-2026-07_11/result.json) | 27 | 3 | 切换到 11 月，打开 RIVER Gen4，对照两款的预售与早鸟变化 |
| BLUETTI | [HTML](examples/bluetti-us-2026-07_11/report.html) | [JSON](examples/bluetti-us-2026-07_11/result.json) | 17 | 5 | 打开 11 月 18 日的 Apex 200，查看登记权益和两档早鸟报价 |

三份样本均来自真实官网取证，保留 `metadata.is_example: false`。9 场新品共 13 款，均已按 [New Release Guide](skills/marketing-calendar/references/new-release-guide.md) 复核预热、新品优惠和日常销售。12 月资料仅用于追踪，时间轴仍为 7–11 月。官网覆盖为 `partial`，缺少依据的日期保持未知。上表为 JSON 记录数。逐款复核结论见 `new_releases[].phase_reviews`，存档与价格缺口见各自的 `coverage.wayback`。

如果新品没有完整条款，可按[官网横幅与配置补证](skills/marketing-calendar/references/new-release-guide.md#官网横幅与配置补证)回查。RIVER Gen4 的横幅写明了系列早鸟截止日。Elite 200 mini 的倒计时可以复算到秒，搜索推荐却只能限定配置改价窗口。实际转入常销还要查商品页与履约说明。

在 Campaign Timeline 右上角切月，或抓住任一时间轴横向拖动。两图使用相同的日期列和滚动位置，灰色列表示调研期之外的日期。上图保留常规促销，点击查看 Benefits 和 Products。新品专属活动只在下方的 New Release Timeline 展示。

新品按型号排列。Teaser、Early Bird、Pre-order 和 Official Launch 使用与活动相同的色块。只有阶段自身的日期上图，单日占一格。仅有开始日时，若有下一阶段的开始日，色块延伸至该日的起点。点击型号或阶段查看各阶段的日期和权益。无日期但有权益的阶段只在卡片中出现。官宣、观察、复核状态和取证详情保留在原始 JSON 中。

[产品素材目录](skills/marketing-calendar/assets/products/catalog.json)按品牌、市场与型号名称匹配本地透明图、容量和额定输出功率。仅嵌入当前报告使用的素材。没有对应素材时省略图片或参数，报告仍能离线打开。

每张主活动和新品卡片底部都有一个 **View Emails on Milled** 按钮。点击后在新标签页查询品牌、市场和完整档期，切月或选择单个新品阶段不会缩短查询区间。第三方页面可能要求登录或重置筛选条件。Skill 不访问该站，查询结果不进入日历或证据。

## 开始一次调研

让支持本地文件和网页取证的 Agent 读取 [SKILL.md](skills/marketing-calendar/SKILL.md)。下面是一条完整的示例请求。

> 还原 EcoFlow 美国站 2026 年 7 月至 11 月的营销日历，采用深度调研。

将品牌、市场、日期范围和调研深度换成你的目标。已提供的信息不必重复确认。常规调研优先看每日首尾和变化快照，深度调研查看相关页面的全部不同版本。

1. 从 [Wayback 官网存档](skills/marketing-calendar/references/wayback-guide.md)查找对应市场的活动和新品证据。按[新品指南](skills/marketing-calendar/references/new-release-guide.md)、[活动识别](skills/marketing-calendar/references/campaign-rules.md)、[权益整理](skills/marketing-calendar/references/benefit-guide.md)和[证据采纳](skills/marketing-calendar/references/decision-rules.md)规则确定场次、日期、权益及价格。
2. 按[结果规范](skills/marketing-calendar/schemas/result.schema.json)合并六个顶层字段，按[校验指南](skills/marketing-calendar/references/validation-rules.md)检查引用、日期、报价与覆盖。可参考[校验案例](tests/validation-cases.md)和[十阶段演练](tests/skill-walkthrough.md)。
3. 逐个品牌和市场交付 `result.json`、离线 `report.html` 和包含所引截图的 ZIP。渲染受阻时先交付已验收的 JSON 及所引截图，标明 HTML 待补。必要校验未完成时不交付正式结果。

## 校验与复现报告

以下命令从仓库根目录执行，使用 Python 3.10 或更高版本。建议使用虚拟环境。校验和旧版迁移需要 [requirements.txt](skills/marketing-calendar/requirements.txt) 中的依赖。Linux 需有可用的 IANA 时区数据。

```sh
python3 -m pip install -r skills/marketing-calendar/requirements.txt
for sample in examples/*/result.json; do
  python3 skills/marketing-calendar/scripts/validate.py "$sample" || exit 1
done
```

校验其他文件时，将 `"$sample"` 换为文件路径。两种调研深度使用同一校验命令。加 `--json` 可取得结构化清单。退出码 0 表示自动检查没有错误，1 表示输入有误，2 表示参数、文件或运行环境问题。EcoFlow 保留 3 项会员价轮次警告。因日期缺少端点，EcoFlow 和 BLUETTI 分别跳过 9 项和 23 项日期比较。详见[校验指南](skills/marketing-calendar/references/validation-rules.md)。

生成 `result.json` 时展示文案按 [Q322](skills/marketing-calendar/references/data-management.md#q322) 写好英文。`validate.py` 对要求英文的字段中的非拉丁文字报错并指出字段路径，Agent 还需复核英文语义。通过验收后，`render.py` 只用 Python 标准库和[正式模板](skills/marketing-calendar/assets/report-template.html)渲染，不翻译或改写内容。子活动名称和档期保留，限购、保价等子活动说明只保存在 JSON 中。

```sh
for sample in examples/*/result.json; do
  python3 skills/marketing-calendar/scripts/render.py "$sample" || exit 1
done
```

默认写入输入文件同目录的 `report.html`，重复运行会替换旧报告。可使用 `-o runs/report.html` 指定新路径。脚本按品牌名匹配[本地图标](skills/marketing-calendar/assets/logos/)，未匹配时显示品牌首字。可用 `--logo path/to/logo.png` 指定图片。Jackery 和 BLUETTI 图标来自各自美国站的网页图标，EcoFlow 图标来自[美国官网](https://us.ecoflow.com/cdn/shop/files/favicon_2_256x256_e534c0f6-6b74-4130-a8f5-654518529a56.webp?v=1741692068)。报告内嵌完整 JSON、字体和图标，分享前请核对原始证据与取舍记录。

安装校验依赖后用 `python3 -m unittest discover -s tests -p 'test_*.py'` 运行离线测试。仅测渲染可将文件名模式换为 `test_render.py`。浏览器交互测试需要 Playwright 和系统路径中的 Chromium，缺少任一项时会跳过。

## 迁移旧版结果

校验器和渲染器只接受 `0.9.0-draft`。已有 `0.6.0-draft`、`0.7.0-draft` 或 `0.8.0-draft` 文件可用 [migrate.py](skills/marketing-calendar/scripts/migrate.py) 另存为官网版。请将示例路径换成实际文件，输出文件须不存在。

```sh
python3 skills/marketing-calendar/scripts/migrate.py old.json -o result.json
python3 skills/marketing-calendar/scripts/validate.py result.json
```

原件和旧报告保持不变。新文件不含旧邮件与档案数据。新品保留原有阶段与取舍，新增的观察列表为空，三个阶段均标为尚未复核。按 [NR01–NR17](skills/marketing-calendar/references/new-release-guide.md#逐型号验收) 复核后再更新状态。迁移不会补充官网缺失证据，旧版单证据权益会转换为新版结构。遇到无法识别的类型时，按[权益分组规则](skills/marketing-calendar/references/benefit-guide.md)在输入副本补上 `group`。复核标题、条件、分组、截图相对路径和校验结果后，用新文件重新生成 HTML，分享前确认打包目录仅有本次所需文件。

## 遇到问题时查哪份指南

| 需要处理的工作 | 入口 |
| --- | --- |
| 确认输入、拆分任务、从中断处恢复 | [任务管理](skills/marketing-calendar/references/task-management.md) |
| 还原截断的权益条款、拆合玩法、确定英文标题和分组 | [权益整理](skills/marketing-calendar/references/benefit-guide.md) |
| 回查新品口号、权益、开售与常销，区分无预热与缺证 | [新品指南](skills/marketing-calendar/references/new-release-guide.md) |
| 复用缓存、修订批次、合并和编号 | [数据管理](skills/marketing-calendar/references/data-management.md) |
| 确认环境能力、限流与访问失败 | [工具策略](skills/marketing-calendar/references/tool-strategy.md) |
| 抽查证据、打包、部分交付和归档 | [验收与交付](skills/marketing-calendar/references/delivery-guide.md) |
| 旧版任务能否继续、哪些步骤要重做 | [规则变更记录](skills/marketing-calendar/references/changelog.md) |

选择本地工作区保存 `runs/` 和 `cache/`，与公开仓库分开。正式交付不包含工作批次、重试记录及原始缓存。取证无需安装仓库 Python 依赖。详见[开发进度](PROGRESS.md)和[EcoFlow 旧版历史样本](tests/ecoflow-us-2026-01.md)。许可协议待选定。
