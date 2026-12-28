"""CLI entry point: fetch, parse, process, calculate, report."""
import json

from etf_research.config import (
    DEFAULT_ADJUST,
    OUTPUT_ROOT,
    SECURITY_CODES,
)
from etf_research.data_source.hongsehuojian import HongsehuojianClient
from etf_research.indicators.boll import add_boll
from etf_research.parsers.kline_parser import extract_records, normalize_records
from etf_research.processors.kline import to_weekly
from etf_research.reports.research_report import write_outputs


def run_research(security_code: str, adjust: int = DEFAULT_ADJUST) -> dict:
    """Run the complete research pipeline for one configured ETF."""
    client = HongsehuojianClient()
    code = client.validate_security_code(security_code)
    output_dir = OUTPUT_ROOT / code.replace(".", "_")

    payload = client.fetch_all_available(code, adjust)
    client.save_raw(payload, output_dir)

    records, returned_code = extract_records(payload)
    if returned_code and returned_code.upper() != code:
        raise ValueError(
            f"请求代码为{code}，接口返回代码为{returned_code}，拒绝混用数据"
        )

    daily = normalize_records(records)
    if daily.empty:
        raise ValueError(f"{code}：接口没有返回可用日K数据")

    daily = add_boll(daily)
    weekly = add_boll(to_weekly(daily))
    write_outputs(code, client.last_request_params, daily, weekly, output_dir)

    return {
        "status": "ok",
        "security_code": code,
        "daily_rows": len(daily),
        "data_start": str(daily.index.min().date()),
        "data_end": str(daily.index.max().date()),
        "request_params": client.last_request_params,
        "output": str(output_dir),
    }


def main():
    # 证券代码只从config.py读取；CI点击Run workflow即可启动。
    if not SECURITY_CODES:
        raise ValueError("请先在config.py的SECURITY_CODES中配置至少一个证券代码")

    results = []
    for security_code in SECURITY_CODES:
        try:
            result = run_research(security_code, DEFAULT_ADJUST)
            results.append(result)
            print(json.dumps(result, ensure_ascii=False))
        except Exception as exc:
            error = {
                "status": "error",
                "security_code": security_code,
                "error": str(exc),
            }
            results.append(error)
            print(json.dumps(error, ensure_ascii=False))

    failed = [item for item in results if item["status"] != "ok"]
    if failed:
        raise RuntimeError(f"{len(failed)}只ETF研究失败，共配置{len(results)}只")


if __name__ == "__main__":
    main()
