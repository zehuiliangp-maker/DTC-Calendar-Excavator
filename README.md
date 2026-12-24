# DTC Calendar Excavator

对比不同品牌在独立站的促销档期，追溯活动日期、优惠和适用范围的证据。

**当前进度 · 按指南调研，使用 Python 生成离线报告**

从 [Skill 入口](skills/marketing-calendar/SKILL.md) 开始。Agent 根据 [Wayback 取证指南](skills/marketing-calendar/references/wayback-guide.md) 选择可用的浏览器、HTTP 工具或临时脚本，查询并核对官网历史快照。取证无需安装项目的 Python 依赖或运行内置采集脚本。无法取得的证据须标明缺口。

[开发进度](PROGRESS.md) 记录尚待验证的环节。可用 [EcoFlow 历史样本](tests/ecoflow-us-2026-01.md) 复核页面发现情况。

## 调研流程

1. 明确品牌与市场、时间范围、调研深度。
2. 从 Wayback Machine 保存的品牌官网页面取证。邮件可能含社群专享优惠，不用于补充官网日历。
3. 识别主促与子活动，按字段采纳官网数据。商品价格只取活动页明示值，不逐个 SKU 核价。
4. 按 [Milled 指南](skills/marketing-calendar/references/milled-guide.md) 核实营销邮件的目标市场，关联已确认的主活动和新品发布。
5. 用 [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) 检查结构，再按[跨记录校验指南](skills/marketing-calendar/references/validation-rules.md)核对关联、日期、商品、价格与覆盖缺口。
6. 用 [render.py](skills/marketing-calendar/scripts/render.py) 和[报告模板](skills/marketing-calendar/assets/report-template.html)生成离线 HTML，连同 `result.json` 一起交付。

## 生成离线报告

在仓库根目录运行以下命令。生成报告只用 Python 3 标准库。

```sh
python3 skills/marketing-calendar/scripts/render.py examples/result.json
```

默认写入输入文件同目录的 `report.html`，再次运行会替换该报告。可追加 `-o runs/preview.html` 指定输出位置。脚本会检查 JSON 语法、版本、采集区间和基本结构，完整的 Schema 与跨记录校验仍需在生成前完成。

页头在品牌名左侧显示 Logo。渲染器按品牌名匹配[内置图标](skills/marketing-calendar/assets/logos/)，忽略大小写。可追加 `--logo runs/brand.png` 指定本地 PNG、SVG、JPEG 或 WebP 图片，建议使用方形图标。图片内嵌到报告，离线也可查看。未匹配到图标时显示品牌名首字。

下载[报告示例](examples/report.html)后用浏览器打开。点击活动条、新品名或阶段节点查看详情，展开 Benefits 阅读条款。右侧卡片底部列出关联邮件，点击顶部的邮件封数可直接跳转，选择 All emails 可查看全部正式邮件。报告内嵌字体和完整输入 JSON，分享前请检查其中的证据与取舍记录。查看外部来源需要联网。

运行渲染测试可用 `python3 -m unittest discover -s tests -p 'test_render.py'`。

## 示例数据

[结果示例](examples/result.json) 使用虚构数据，可配合[校验案例](tests/validation-cases.md)逐项复核。当前版本 `0.6.0-draft` 要求每个 L3 玩法提供 `periods`，所有秒杀报价提供 `round_id`。从 `0.5.0-draft` 迁移时按指南 Q225 核对来源并转换字段。

上述报告中的 Example Power 和示例网址均为虚构，蓝色图标为示例设计。EcoFlow 使用[美国站官方图标](https://us.ecoflow.com/cdn/shop/files/favicon_2_256x256_e534c0f6-6b74-4130-a8f5-654518529a56.webp?v=1741692068)。

[EcoFlow 美国站 2026 年 1 月试排](examples/ecoflow-us-2026-01.html) 取自[六组历史样本](tests/ecoflow-us-2026-01.md)中的 6 份首页和 6 份活动页回放。点击活动名称可查看当时的活动页，商品行优先链接到样本中的官网商品页。页面内嵌的是本次试排用的数据，未执行全月独立调研或邮件采集。样本没有可核实的新品发布日期。

## 优先完善的三份文件

| 文件 | 要解决的问题 |
| --- | --- |
| [活动识别规则](skills/marketing-calendar/references/campaign-rules.md) | 哪些记录应合并，哪些活动要单列？ |
| [证据采纳规则](skills/marketing-calendar/references/decision-rules.md) | 不同证据支持哪些字段，发生冲突如何处理？ |
| [结果数据规范](skills/marketing-calendar/schemas/result.schema.json) | 下游 Agent 可以读取哪些数据，如何追溯依据？ |

## 仓库导航

| 目录 | 用途 |
| --- | --- |
| [skills/marketing-calendar/](skills/marketing-calendar/) | Skill 入口、调研规则、数据规范、脚本和模板 |
| [examples/](examples/) | JSON 示例、生成的双时间轴报告和 EcoFlow 历史试排 |
| [tests/](tests/) | 历史样本、判断案例和渲染测试 |

用户的调研结果建议保存到本地 `runs/`，与公开示例分开。仓库的许可协议待选定。
