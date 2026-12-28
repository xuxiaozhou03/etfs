# ETF Research

当前第一只研究样板是**广发纳指ETF（159941.SZ）**。先完成历史日K采集、周K聚合和日/周BOLL计算，不自动下单，也不生成未经验证的买卖指令。

## 手动运行

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **ETF K-line and BOLL research**。
3. 点击 **Run workflow**。
4. 输入证券代码，默认 `159941.SZ`；工作流也支持其他格式正确的A股ETF代码，例如 `513500.SH`。
5. 可保留默认参数（约五年历史、count=-1000、adjust=1），然后启动运行。
6. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `etf-kline-research`。

## 输出文件

输出目录按证券代码区分，包含：
- `raw_response.json`：数据源原始响应，用于核验接口字段。
- `daily_boll.csv`：日K和日BOLL。
- `weekly_boll.csv`：日K聚合的周K和周BOLL。
- `summary.json`：数据范围、最新指标及限制。
- `daily_report.md`：便于交给网页版ChatGPT分析的报告。

## 当前范围与注意事项

当前研究样板仍然只有159941；工作流和计算脚本支持传入其他证券代码，便于复用，但暂不扩大研究范围。红色火箭K线请求不需要Cookie，程序不使用浏览器身份信息。

详细口径见 [159941 K线研究说明](docs/159941-kline-research.md)。

- 用户提供的curl示例使用的是 `510300.SH`（沪深300ETF），本项目默认目标为 `159941.SZ`。
- 首次运行用于核验红色火箭接口实际JSON字段结构。若字段不能识别，任务会失败并保留原始响应，不会猜测字段。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
