# ETF Research

当前第一只研究样板是**广发纳指ETF（159941.SZ）**。先完成历史日K采集、周K聚合和日/周BOLL计算，不自动下单，也不生成未经验证的买卖指令。

## 手动运行

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **ETF K-line and BOLL research**。
3. 点击 **Run workflow**，无需填写参数。
4. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `etf-kline-research`。

当前默认采集配置由程序自动设置：证券代码 `159941.SZ`、起始日期为运行日往前5年、`count=-1000`、`adjust=1`。CI不要求用户输入这些参数。接口返回的实际历史范围仍需以报告中的起止日期和记录数为准，不能仅凭请求参数宣称已覆盖上市以来全部历史。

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

各模块分别负责配置、接口请求、响应解析、K线处理、BOLL计算、报告输出；`main.py`只负责串联流程。

## 输出文件

输出目录按证券代码区分，包含：
- `raw_response.json`：数据源原始响应。
- `daily_boll.csv`：日K和日BOLL。
- `weekly_boll.csv`：日K聚合的周K和周BOLL。
- `summary.json`：数据范围、记录数、最新指标及数据完整性限制。
- `daily_report.md`：便于交给ChatGPT分析的报告。

## 当前范围与注意事项

当前研究样板仍然只有159941；流水线暂按默认证券代码运行。红色火箭K线请求不需要Cookie，程序不使用浏览器身份信息。

- 用户提供的curl示例使用的是 `510300.SH`，本项目默认目标为 `159941.SZ`。
- 程序校验接口返回证券代码与请求代码一致，防止数据串用。
- 解析器按 `data.columns` 和 `data.items` 解码，并校验每条记录列数。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
