# EcoFlow 美国站 2026 年 1 月 · Wayback V0.3 实测

2026-12-23 执行。发现阶段只给 `https://us.ecoflow.com/`、市场时区和日期，未输入任何活动网址。报告统计不同页面地址，去除追踪参数，保留影响页面内容的查询参数。页面被链接的日期不代表优惠生效日期。

## 实测结果

- 按洛杉矶当地时间检索 2025-12-25 至 2026-02-07。扩展窗口有 242 条首页索引，1 月占 152 条。其中 150 条为原站 200 HTML，另各有一条 301 和 429。原站归档状态与本次请求的 HTTP 状态分开记录。
- 1 月实际回放有效的首页快照 **125 条**，覆盖 26 个当地自然日。1 月 17、19、20、21 日没有首页索引，14 日有索引但未成功回放。可读首页中有 32 个内容版本和 12 组不同的促销链接及文案。
- **1 月首页 10 个不同候选网址，命中对照页 6/6**。命中比例只描述已知样本。10 个地址在扩展窗口内均有至少一次有效落地页回放。扩展窗口合计 14 个候选页，另 4 个仅见于前后缓冲期。活动场次需交由 Agent 另判。
- 目录前缀 `/pages/` 和 `/collections/` 查询按时间拆分后仍有超时或 503，站点地图未恢复有效 XML。无法排除从未在首页推广的独立活动。本次状态为 `partial`。
- 另用此前保存的 6 组首页和落地页进行隔离复核。6 组均能从历史首页找到对应入口并解析落地页。复核数据没有导入本轮联网采集缓存。
- 联网补查在整个扩展窗口内留下 61 次回放错误、4 个目录查询区间错误和 1 条归档跳转。核查后修正了跳转说明文字误识别和 `?ref=bar` 重复计数。以上发现数来自修正后对同一批真实缓存的复算。在同一批缓存上分别以深度、常规、深度运行，三次候选清单完全相同。每次均命中 280 份缓存响应。

## 六个独立对照页

采集结束后运行 [check_ecoflow.py](check_ecoflow.py)，读取[对照样本](fixtures/ecoflow-us-2026-01.json)。每个对照地址都要求在美国当地 1 月的首页回放中找到。只在目录索引、相邻月份或关联页出现的地址不算命中。下表链接来自人工核对过的历史页面，采集器可命中同一网址的其他时间版本。日期备注仅供核对，脚本尚未判定活动档期。

| 页面及落地页回放 | 对照首页 | 目标路径 | 人工核对 |
| --- | --- | --- | --- |
| [Backup Power Deals](https://web.archive.org/web/20260102131204/https://us.ecoflow.com/pages/power-solution-deals) | [首页入口](https://web.archive.org/web/20260101215412/https://us.ecoflow.com/) | `/pages/power-solution-deals` | 1 月 1–3 日 |
| [New Year Sale](https://web.archive.org/web/20260104094134/https://us.ecoflow.com/pages/new-year-sale-2026) | [首页入口](https://web.archive.org/web/20260104130121/https://us.ecoflow.com/) | `/pages/new-year-sale-2026` | 1 月 4–15 日，兑换截止日另列 |
| [Installation Subsidy](https://web.archive.org/web/20260119153136/https://us.ecoflow.com/pages/installation-subsidy) | [首页入口](https://web.archive.org/web/20260110182831/https://us.ecoflow.com/) | `/pages/installation-subsidy` | 安装优惠截至 2 月 15 日，起日未明 |
| [Power Bank](https://web.archive.org/web/20260129000508/https://us.ecoflow.com/collections/power-bank) | [首页入口](https://web.archive.org/web/20260112203003/https://us.ecoflow.com/) | `/collections/power-bank` | 条款写 1 月 12–31 日，Banner 写至 2 月 1 日，保留冲突 |
| [Winter Storm Sale](https://web.archive.org/web/20260117040636/https://us.ecoflow.com/pages/home-backup-sale) | [首页入口](https://web.archive.org/web/20260116201311/https://us.ecoflow.com/) | `/pages/home-backup-sale` | 1 月 16–28 日，同一页在结束后仍可见 |
| [EcoCredits Monthly Madness](https://web.archive.org/web/20260201193920/https://us.ecoflow.com/pages/ecocredits-monthly-madness) | [首页入口](https://web.archive.org/web/20260129202433/https://us.ecoflow.com/) | `/pages/ecocredits-monthly-madness` | 1 月 29 日至 2 月 1 日，回放在次月 |

## 额外线索

| 页面 | 为什么单列 |
| --- | --- |
| [EcoFlow Livestream](https://web.archive.org/web/20260107033704/https://us.ecoflow.com/pages/ecoflow-livestream) | 有 1 月直播排期和直播间折扣、赠品规则。可作促销线索，需另核活动层级和适用范围 |
| [Corporate Purchase](https://web.archive.org/web/20260124192855/https://us.ecoflow.com/pages/corporate-purchase) | 企业批量采购折扣，未证实独立的 1 月档期 |
| [Discount Program](https://web.archive.org/web/20260125065615/https://us.ecoflow.com/pages/discount-program) | 特定身份验证优惠，未证实独立的 1 月档期 |
| [Holiday Sale](https://web.archive.org/web/20251227025238/https://us.ecoflow.com/pages/holiday-sale) | 原条款到 2025 年 12 月 26 日。[1 月 16 日回放](https://web.archive.org/web/20260116225459/https://us.ecoflow.com/pages/holiday-sale)是归档的 301 跳转说明，不能据此推定仍在促销 |

## 如何复核

在仓库根目录执行。实测先按深度模式缓存索引、回放及候选页，复用缓存补查失败请求。补查使用 6 秒超时、单轮不再重试，独立查询最多 10 个候选地址。日常运行可使用 [README](../README.md) 中的默认重试设置。

```sh
python -m pip install -r skills/marketing-calendar/scripts/requirements.txt
python skills/marketing-calendar/scripts/wayback.py discover --url https://us.ecoflow.com/ --from 2026-01-01 --to 2026-01-31 --timezone America/Los_Angeles --out runs/ecoflow-us-2026-01 --depth deep --follow 10 --nearby
python tests/check_ecoflow.py runs/ecoflow-us-2026-01
python -m unittest discover -s tests
```

- 核对 `coverage.json` 的原调研期和扩展窗口。打开 `discovered-pages.json` 中的 `sources.homepage.period_example` 检查实际命中。用 `links.jsonl` 复查同一页面上其他入口及文本。
- 对照脚本只验收六个已知网址，额外命中不自动当作误报。网络情况和索引可能变化。已有完整或部分缓存时可给采集命令加 `--offline` 复算，未保存的响应会标记为 `cache_miss`。离线重跑会覆盖该目录下的汇总，需保留原始网络错误时先另存汇总。
- [取证指南](../skills/marketing-calendar/references/wayback-guide.md) 中的活动分层、受众、条款、价格与跨版本布局需在后续阶段验证。未采集邮件，未使用模拟的日历 JSON。
