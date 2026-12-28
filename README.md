# ETF Research

当前第一只研究样板是**广发纳指ETF（159941.SZ）**。先完成历史日K采集、周K聚合和日/周BOLL计算，不自动下单，也不生成未经验证的买卖指令。

## 手动运行

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **ETF K-line and BOLL research**。
3. 点击 **Run workflow**。
4. 输入证券代码，默认 `159941.SZ`；也支持其他格式正确的A股ETF代码。
5. 选择复权参数（默认1；含义仍待数据源核验），启动运行。
6. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `etf-kline-research`。

当前请求不传 `begin` 和 `count`，而是请求数据源默认可返回的日K范围。**这不等于已经证明接口返回了上市以来全部历史**；需要通过实际返回的起止日期、条数以及数据源分页规则进一步验收。如果接口默认返回有条数上限，后续再根据确认过的接口规则补充分段/分页，避免猜测参数。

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

当前研究样板仍然只有159941；流水线可复用到其他证券代码，但暂不扩大研究范围。红色火箭K线请求不需要Cookie，程序不使用浏览器身份信息。

- 用户提供的curl示例使用的是 `510300.SH`，本项目默认目标为 `159941.SZ`。
- 程序校验接口返回证券代码与请求代码一致，防止数据串用。
- 解析器按 `data.columns` 和 `data.items` 解码，并校验每条记录列数。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
