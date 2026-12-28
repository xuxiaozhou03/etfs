# 159941 K线与BOLL研究（第一阶段）

## 研究边界

- 当前默认研究广发纳指ETF：159941.SZ。\n- 工作流已支持手动传入其他A股ETF代码（例如513500.SH）；本项目当前研究任务仍以159941为第一只样板，不代表已完成其他ETF研究。
- 本阶段只采集日K，并由日K聚合周K。
- 不扩展到其他ETF，不下单，不输出自动买卖建议。
- 数据来源暂定红色火箭 K线接口：
  `/fundex-quote/line/kline`
- 首次运行必须核验接口实际JSON结构。程序会保存 `raw_response.json`，无法识别字段时直接失败，不猜测数据。

## 请求参数

- `securityCode=159941.SZ`
- `period=day`
- `count=-1000`
- `begin` 默认约五年前，可在 Actions 手动触发时调整
- `adjust=1` 暂按用户提供示例保留；其复权含义仍需数据源核验

注意：用户提供的 curl 示例中 `securityCode=510300.SH` 是沪深300ETF，不是本次研究对象。工作流已改为 `159941.SZ`。

## 指标口径

- BOLL窗口：20
- 标准差倍数：2
- 标准差：总体标准差（ddof=0）
- 日K和周K分别计算，不将日线参数机械换算成周线。
- 周K按周五分组聚合，OHLC分别取首开、最高、最低、末收；成交量/额求和。
- 周线最后交易日单独保留。当前周若尚未结束，其周线属于未完成周线，分析时不得当作已确认信号。

## 输出

- `raw_response.json`：接口原始JSON，便于核对字段。
- `daily_boll.csv`：日线及日BOLL。
- `weekly_boll.csv`：周线及周BOLL。
- `summary.json`：数据范围、记录数、最新指标、限制说明。
- `daily_report.md`：可供ChatGPT读取的摘要报告。

## 安全

- 不提交 Cookie、浏览器身份标识或其他请求凭证。
- 若接口确实要求 Cookie，在 GitHub 仓库 Settings → Secrets and variables → Actions 中新增 `REDROCKET_COOKIE`，值只填写 Cookie 字符串，不要写入代码或仓库文件。
- 先尝试不配置 Cookie 的公开请求。Cookie 可能过期，工作流失败时应先检查接口是否仍允许此请求方式。

## 下一步验收

首次手动运行后，检查 artifact 中的 `raw_response.json`：
1. 确认接口返回成功且记录日期覆盖预期区间。
2. 确认日期、OHLC、成交量/额字段映射正确。
3. 核实 `adjust=1` 的复权含义及历史价格连续性。
4. 对照行情软件抽查若干交易日。
5. 验收后再增加历史状态识别、信号统计和回测。
