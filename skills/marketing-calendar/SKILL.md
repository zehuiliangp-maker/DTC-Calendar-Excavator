---
name: marketing-calendar
description: 还原竞品 DTC 独立站的营销日历、促销档期、商品价格和新品发布。查 Wayback Machine 官网快照与品牌新闻稿，生成可离线浏览、可上传给 AI 追问来源的单文件 HTML 报告。也可校验已有 result.json 或重新生成报告。
---

# DTC Calendar Excavator

确认品牌、市场、日期范围。每个品牌和市场分别交付一份英文日历。

1. 按 [guide.md](guide.md) 调研，区分商品促销和新品专属活动，归纳可兑现的权益。已有数据时按需补查。
2. 按 [result.schema.json](schemas/result.schema.json) 写入工作目录的 `result.json`。判断、来源和覆盖缺口留在数据里。
3. 在 Skill 目录执行 `python3 scripts/render.py /path/to/result.json`，校验通过后交付同目录的 `report.html`。首次缺依赖时运行 `python3 -m pip install -r requirements.txt`。

只填写数据，始终用[固定模板](assets/report-template.html)生成。不要手写或修改 HTML、CSS、脚本，不要添加说明文字、注释、证据标记或额外区块。需要修正时改数据并重新生成。
