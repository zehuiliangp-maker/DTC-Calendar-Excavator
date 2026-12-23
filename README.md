# DTC Calendar Excavator

对比不同品牌在独立站的促销档期，追溯活动日期、优惠和适用范围的证据。

**当前进度 · Wayback 页面发现 V0.3**

仓库已记录活动识别、证据采纳和[人工验收案例](tests/decision-cases.md)，详见[开发进度](PROGRESS.md)。已支持索引、回放和活动候选页发现。条款和商品提取、日历生成、校验与渲染待实现。示例文件仅用于说明结构。

## 从历史快照发现活动页面

在仓库根目录使用 Python 3.10+。网络请求使用标准库，HTML 与 XML 解析使用 lxml，tzdata 为缺少系统时区库的环境提供数据。

```sh
python -m pip install -r skills/marketing-calendar/scripts/requirements.txt
python skills/marketing-calendar/scripts/wayback.py discover --url https://us.ecoflow.com/ --from 2026-01-01 --to 2026-01-31 --timezone America/Los_Angeles --out runs/ecoflow-us-2026-01
python -m unittest discover -s tests
```

- 单独运行 `index` 可只查首页索引，结果在输出目录的 `index/` 下。两个命令共享原始响应缓存。默认前后各扩 7 个当地自然日，统计时单独计算原调研期。
- 默认 `--depth standard` 选每天首尾及摘要变化的记录。使用 `--depth deep` 检查全部可用 HTML 记录。摘要频繁变化时两者的下载量可能相近。
- 默认查询首页、同期站点地图和 `pages/`、`collections/` 两个前缀。可重复指定 `--prefix sale/ --prefix launch/` 替换前缀。用 `--allow https://www.example.com/us/` 显式允许已核实的同市场路径。链接筛查只判断地址范围，仍需核对页面适用人群。
- `--follow 12` 默认对排序靠前的 12 个候选地址查询索引并回放，再发现一层关联链接。设为 0 只发现入口。`--nearby` 在候选页缺少可用 HTML 索引时尝试 Availability。仅作补查，不用邻近版本替代缺失日。
- 默认 2 个工作线程，每次请求超时 30 秒，失败最多重试 3 次。中断后用原参数重跑会复用成功的 HTTP 响应。使用 `--offline` 只读缓存并重新生成汇总。需要刷新索引时指定新输出目录。

先读 `coverage.json` 和 `errors.jsonl`，再看 `discovered-pages.json` 的命中渠道和快照链接。`in_period` 仅表示调研期内有线索。页面可能已过期，也可能是常设优惠。候选数不能直接作为活动数。`links.jsonl` 供复核未命中关键词的链接，`observations.jsonl` 记录实际回放，`snapshot-index.jsonl` 记录索引，`manifest.json` 保留参数与查询范围。归档原文留在本地 `raw/`。退出码 0 仍可能包含部分缺失，整体无可用结果时返回 2。

实测方法见 [EcoFlow 美国站 2026 年 1 月](tests/ecoflow-us-2026-01.md)。

## 计划的调研流程

1. 明确品牌与市场、时间范围、调研深度。
2. 从 Wayback Machine 保存的品牌官网页面取证。邮件可能含社群专享优惠，不用于补充官网日历。
3. 识别主促与子活动，按字段采纳官网数据。商品价格只取活动页明示值，不逐个 SKU 核价。
4. 校验 `result.json`，从同一份数据生成可离线阅读的 `report.html`。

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
| [examples/](examples/) | 预留 JSON 与 HTML 示例 |
| [tests/](tests/) | 预留测试素材、判断案例和校验测试 |

用户的调研结果建议保存到本地 `runs/`，与公开示例分开。仓库的许可协议待选定。
