# ETF Research

本项目用于ETF历史日K采集、周K聚合和日/周BOLL计算，不自动下单，也不生成未经验证的买卖指令。

## 运行CI

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **ETF K-line and BOLL research**。
3. 点击 **Run workflow**。
4. 在 `security_code` 普通文本输入框填写证券代码，例如 `159941.SZ`；留空时默认使用 `159941.SZ`。
5. 点击运行。无需填写其他采集参数。
6. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `etf-kline-research`。

证券代码格式为6位数字加.SH或.SZ，默认值在 `src/etf_research/config.py` 的 `DEFAULT_SECURITY_CODE` 中设置。

## 历史数据分页规则

- 第一页：`begin` 使用程序运行当天的日期，格式为YYYYMMDD。
- 每页请求：`count=-1000`，`period=day`，`adjust=1`。
- 下一页：读取本页返回数据中最早的交易日期，将其作为下一次请求的 `begin`，继续向历史方向回溯。
- 即使某一页不足1000条，也继续请求更早历史，不把短页直接当作数据终点。
- 接口返回空数据时停止；后续分页发生HTTP、JSON或解析错误时停止回溯，并保留此前成功取得的数据，同时在报告中记录警告。
- 如果接口不再返回比当前页更早的日期，则停止，避免重复请求陷入死循环。

最终报告记录采集页数、每页请求参数、数据起止日期和分页警告。接口实际返回范围仍以数据为准，不能仅凭请求参数宣称已覆盖全部历史。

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
- `raw_response.json`：合并后的原始字段数据及分页元信息。
- `daily_boll.csv`：日K和日BOLL。
- `weekly_boll.csv`：日K聚合的周K和周BOLL。
- `summary.json`：数据范围、记录数、最新指标及数据完整性限制。
- `daily_report.md`：便于交给ChatGPT分析的报告。

## 注意事项

- 程序校验接口返回证券代码与请求代码一致，防止数据串用。
- 解析器按 `data.columns` 和 `data.items` 解码，并校验每条记录列数。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
