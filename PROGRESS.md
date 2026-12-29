# DTC Calendar Excavator · 开发进度

**更新于 2026-12-29**　以 V4 为主分支起点，结果规范版本为 `1.0.0`。当前阶段为实际品牌验证。入口见 [SKILL.md](skills/marketing-calendar/SKILL.md)，复现命令见 [README](README.md#本地复现)。

## 下一步及验收标准

- 用 Jackery 美国站逐场核对专题页商品卡、去重报价及分类页和详情页的补充报价，确认展示价、加购价和折扣价区分清楚。
- 使用另一市场的真实品牌样本，核对同一活动只归入一类，首发优惠和全站促销报价分别有据可查。
- Wayback 回放服务可用时复测 [guide.md](skills/marketing-calendar/guide.md) 的 CDX 与回放示例，确认时间戳、市场和活动原文一致。
- 在目标 AI 平台验证只上传 HTML 能否回答 RIVER 520 预购价、SKU、正式开售判断及来源。已通过无脚本解析检查，尚未向外部 AI 上传。

## 开发清单

| 项目 | 验收情况 |
| --- | --- |
| 调研与数据 | [指南](skills/marketing-calendar/guide.md) 统一活动归属、19 类权益、跨页比价和报价覆盖核对。[Schema](skills/marketing-calendar/schemas/result.schema.json) 和脚本校验数据结构、日期、轮次、重复活动及引用 |
| 模板 | [V4 模板](skills/marketing-calendar/assets/report-template.html) 保留双时间轴和详情卡。桌面、手机共 24 个画面已与定稿逐像素核对 |
| 样例 | [EcoFlow 美国站](examples/ecoflow-us-2026-07_11/report.html) 覆盖 13 场促销、3 个新品系列、7 个型号、321 笔报价和 50 条来源，3 笔加购报价缺少可核实的观察日期 |

## 待定问题

许可协议和是否需要使用统计及其隐私边界仍待确认。当前未加入使用统计。

## 工作记录

| 日期 | 完成内容 | 验证结果和遗留事项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-29 | 补充专题页完整采价、跨页核价和逐场查漏三条指引 | 11 项数据校验测试通过，V4 模板未改 | 用 Jackery 美国站验证报价覆盖 |
| 2026-12-29 | 以 V4 Skill、EcoFlow 样例和测试建立独立的主分支初始版本 | 19 项测试及报告一致性检查通过。Wayback 直接回放曾返回 503，单文件问答已通过本地复核 | 复测回放，验证其他品牌及目标平台 |
