# ETF Research

本项目用于ETF历史日K采集、周K聚合和日/周BOLL计算，不自动下单，也不生成未经验证的买卖指令。

## 运行CI

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **ETF K-line and BOLL research**。
3. 点击 **Run workflow**。
4. 在 `security_code` 文本输入框填写证券代码，例如 `159941.SZ`。这是普通文本框，不是下拉选项；留空时默认使用 `159941.SZ`。
5. 点击运行。无需填写其他采集参数。
6. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `etf-kline-research`。

证券代码输入框接受普通字符串，程序会校验格式（6位数字加.SH或.SZ）。默认值在 `src/etf_research/config.py` 的 `DEFAULT_SECURITY_CODE` 中设置。

## 内部采集参数

- `begin`：程序按运行日往前5年计算。
- `count=-1000`。
- `adjust=1`。
- `period=day`。

注意：红色火箭接口的 `begin` 和 `count` 语义尚未通过真实接口响应充分核验。报告中的实际起止日期和记录数才是本次采集结果的依据；不能仅凭请求参数宣称已覆盖完整五年或上市以来全部历史。

## 代码结构

```text
src/etf_research/
├── config.py
├── data_source/hongsehuojian.py
├── parsers/kline_parser.py
├── processors/kline.py
├── indicators/boll.py
├── reports/research_report.py
└── main.py
```

## 输出文件

输出目录按证券代码区分，包含：
- `raw_response.json`：数据源原始响应。
- `daily_boll.csv`：日K和日BOLL。
- `weekly_boll.csv`：日K聚合的周K和周BOLL。
- `summary.json`：数据范围、记录数、最新指标及数据完整性限制。
- `daily_report.md`：便于交给ChatGPT分析的报告。

## 注意事项

- 程序校验接口返回证券代码与请求代码一致，防止数据串用。
- 解析器按 `data.columns` 和 `data.items` 解码，并校验每条记录列数。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
