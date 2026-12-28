# ETF Research

当前项目只研究第一只ETF：**广发纳指ETF（159941.SZ）**。先完成历史日K采集、周K聚合和日/周BOLL计算，不扩展其他ETF，也不生成自动交易指令。

## 手动运行

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **159941 K-line research**。
3. 点击 **Run workflow**。
4. 可保留默认参数（约五年历史、count=-1000、adjust=1），再启动运行。
5. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `159941-kline-research`。

## 输出文件

- `raw_response.json`：数据源原始响应，用于首次核验接口字段。
- `daily_boll.csv`：日K和日BOLL。
- `weekly_boll.csv`：日K聚合的周K和周BOLL。
- `summary.json`：数据范围、最新指标及限制。
- `daily_report.md`：便于交给网页版 ChatGPT 分析的报告。

## 当前范围与注意事项

详细口径见 [159941 K线研究说明](docs/159941-kline-research.md)。

- 用户提供的 curl 示例使用的是 `510300.SH`（沪深300ETF），本项目已改为目标 `159941.SZ`。
- 首次运行用于验证红色火箭接口是否允许无Cookie请求，以及实际JSON字段结构。若字段不能识别，任务会失败并保留原始响应，不会猜测字段。
- 不要把浏览器 Cookie、身份标识或认证信息提交到仓库。若接口确实需要 Cookie，只能作为 GitHub Actions Secret：`REDROCKET_COOKIE`。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
