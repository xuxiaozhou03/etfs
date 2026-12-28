# ETF Research

当前研究范围由 `src/etf_research/config.py` 中的 `SECURITY_CODES` 列表决定。默认只研究**广发纳指ETF（159941.SZ）**。先完成历史日K采集、周K聚合和日/周BOLL计算，不自动下单，也不生成未经验证的买卖指令。

## 配置研究标的

打开 `src/etf_research/config.py`，修改 `SECURITY_CODES`：

```python
SECURITY_CODES = [
    "159941.SZ",  # 广发纳指ETF
    # "513100.SH",  # 示例代码，启用前请自行核对证券代码
]
```

证券代码由用户在代码中配置。采集起始日期、数量等请求参数由程序内部维护，不需要在CI运行时填写。

## 运行CI

1. 打开 GitHub 仓库的 **Actions**。
2. 选择 **ETF K-line and BOLL research**。
3. 点击 **Run workflow**，无需填写任何参数。
4. 运行结束后，在该次 workflow run 的 **Artifacts** 下载 `etf-kline-research`。

## 当前内部采集参数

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

各模块分别负责配置、接口请求、响应解析、K线处理、BOLL计算、报告输出；`main.py`负责遍历配置的证券代码并串联流程。

## 输出文件

输出目录按证券代码区分，包含：
- `raw_response.json`：数据源原始响应。
- `daily_boll.csv`：日K和日BOLL。
- `weekly_boll.csv`：日K聚合的周K和周BOLL。
- `summary.json`：数据范围、记录数、最新指标及数据完整性限制。
- `daily_report.md`：便于交给ChatGPT分析的报告。

## 注意事项

- 用户提供的curl示例使用的是 `510300.SH`，项目默认目标为 `159941.SZ`。
- 程序校验接口返回证券代码与请求代码一致，防止数据串用。
- 解析器按 `data.columns` 和 `data.items` 解码，并校验每条记录列数。
- `adjust=1` 暂按示例保留，具体复权语义待核验。
- 本阶段只是数据采集和指标计算，不是经过回测验证的交易系统。
