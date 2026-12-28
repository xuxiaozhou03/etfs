# 159941 K线与BOLL研究（第一阶段）

## 研究边界

- 默认研究广发纳指ETF：159941.SZ。
- 本阶段采集日K，并由日K聚合周K。
- 不自动下单，不输出未经验证的买卖建议。
- 数据来源：红色火箭 K线接口 `/fundex-quote/line/kline`。

## 自动采集参数

CI只需点击Run workflow，不需要输入采集参数。程序内部默认值为：

- `securityCode=159941.SZ`
- `begin`：运行日期往前5年，格式为YYYYMMDD。
- `count=-1000`
- `period=day`
- `adjust=1`

其中begin/count沿用项目早期请求实现和已提供的接口请求样例。当前请求范围是最近约5年，不能据此宣称已获取ETF上市以来全部历史。后续若需更早数据，应先验证接口对begin/count的实际边界和分页语义，再实现自动分段，不猜测参数含义。

## 已确认的接口响应结构

- `code`：字符串状态码，成功示例为 `"200"`。
- `msg`：状态说明。
- `data.securityCode`：服务端返回证券代码，程序与请求代码进行一致性校验。
- `data.columns`：逗号分隔字段名字符串。
- `data.items`：分号分隔记录；每条记录内部按逗号分隔字段值。

当前样例字段顺序：

`week,tradeDate,open,high,low,close,volume,amount,change,changePercent`

解析时先读取columns，再按列位置解码items。每条记录列数不一致时直接失败。

## 指标口径

- BOLL窗口：20。
- 标准差倍数：2。
- 标准差：总体标准差（ddof=0）。
- 日K和周K分别计算。
- 周K按周五分组聚合，OHLC分别取首开、最高、最低、末收；成交量/额求和。
- 周线最后交易日单独保留。当前周尚未结束时，周线属于未完成周线，不作为确认信号。

## 代码模块

- `config.py`：接口、默认证券代码和指标配置。
- `data_source/hongsehuojian.py`：接口请求及原始响应保存。
- `parsers/kline_parser.py`：columns/items解析、日期和数值字段标准化。
- `processors/kline.py`：周K聚合。
- `indicators/boll.py`：BOLL计算。
- `reports/research_report.py`：CSV、JSON、Markdown输出。
- `main.py`：流程入口和模块编排。

## 输出

- `raw_response.json`：接口原始JSON。
- `daily_boll.csv`：日线及日BOLL。
- `weekly_boll.csv`：周线及周BOLL。
- `summary.json`：数据范围、记录数、最新指标及完整性说明。
- `daily_report.md`：供ChatGPT分析的摘要报告。

## 请求方式

- 接口无需Cookie，程序不读取或传递浏览器Cookie。
- 不提交浏览器身份标识、Cookie或其他认证信息。

## 首次运行验收

1. 确认请求证券代码与 `data.securityCode` 一致。
2. 核验实际返回数据的起止日期和条数，确认接口是否完整返回请求范围。
3. 查明接口对begin/count的最大条数限制及分页规则。
4. 确认日期、OHLC、成交量/额字段映射正确。
5. 核实 `adjust=1` 的复权含义，并对照行情软件抽查交易日。
6. 全量范围和字段准确性通过验收后，再考虑历史信号统计和回测。
