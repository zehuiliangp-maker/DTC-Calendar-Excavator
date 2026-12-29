# DTC Calendar Excavator

给出品牌、市场和日期范围，得到一份英文营销日历。上方是商品促销，下方是逐型号的新品发布。两条时间轴同步切月和拖动，点击任一活动查看权益和价格。

**[EcoFlow 美国站示例 · 2026 年 7–11 月](examples/ecoflow-us-2026-07_11/report.html)**　下载 HTML 后在浏览器打开。样例记录 13 场促销、3 个新品系列、7 个型号和 321 条原始报价。[查看样例数据](examples/ecoflow-us-2026-07_11/result.json)

## 使用 Skill

将 [marketing-calendar](skills/marketing-calendar/) 整个目录放到助手的 Skills 目录。在 Codex 中可放到 `~/.agents/skills/marketing-calendar/`。调研时需要能访问 Wayback Machine 和网页搜索的环境。向助手提出需求即可。

> 用 marketing-calendar 还原 EcoFlow 美国独立站 2026 年 7 月至 11 月的促销和新品发布，交付 HTML 日历。

只需交付一个 `report.html`。把它上传给能解析 HTML 源码或完整正文的 AI，就可以问「RIVER 520 何时开放预购，单机多少钱，为什么没有正式发布日？」文件内含原始报价、来源短摘、网址和判断依据。只读取可见页面的解析器可能会跳过隐藏记录。打开报告无需联网，点击 Milled 或页脚链接才会访问外站。

## 三个核心文件

| 文件 | 职责 |
| --- | --- |
| [guide.md](skills/marketing-calendar/guide.md) | 用官网历史快照和新闻稿核实档期，决定活动归属，区分 19 类权益 |
| [result.schema.json](skills/marketing-calendar/schemas/result.schema.json) | 定义 `result.json` 1.0.0 的活动、型号、权益、报价和追溯字段 |
| [report-template.html](skills/marketing-calendar/assets/report-template.html) | 固定 V4 样式、时间轴与卡片交互。数据只能填入预设位置 |

[旧版样例](archive/alpha.12/)保留供回查。旧版结果涉及不同的分类和证据口径，需按新指南复核后再录入。

## 本地复现

使用 Python 3.10 或更高版本，在仓库根目录运行以下命令。渲染自动校验，默认在输入文件旁写入 `report.html`。可用 `-o` 指定其他 HTML 路径，用 `--logo` 提供本地图标。

```sh
python3 -m pip install -r skills/marketing-calendar/requirements.txt
python3 skills/marketing-calendar/scripts/render.py examples/ecoflow-us-2026-07_11/result.json
```

只校验数据用 `scripts/validate.py`。给渲染命令添加 `--check` 可核对已有报告是否与数据和模板一致，文件不会被改写。运行 `python3 -m unittest discover -s tests -v` 执行回归测试。桌面与手机交互测试需要 Playwright 和 Chromium，未安装时自动跳过。
