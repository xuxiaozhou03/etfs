"""CLI entry point: fetch, parse, process, calculate, report."""
import json
import os

from etf_research.config import DEFAULT_ADJUST, DEFAULT_SECURITY_CODE, OUTPUT_ROOT
from etf_research.data_source.hongsehuojian import HongsehuojianClient
from etf_research.indicators.boll import add_boll
from etf_research.parsers.kline_parser import extract_records, normalize_records
from etf_research.processors.kline import to_weekly
from etf_research.analysis.state_analysis import analyze_states, write_state_outputs
from etf_research.reports.research_report import write_outputs


def run_research(security_code: str, adjust: int = DEFAULT_ADJUST) -> dict:
    """Run data collection and deterministic multi-timeframe research."""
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
    state_result = analyze_states(daily)
    write_state_outputs(state_result, output_dir)

    pagination = payload.get("_pagination", {})
    request_summary = {
        "securityCode": code,
        "count": -1000,
        "period": "day",
        "adjust": adjust,
        "price_basis": "前复权",
        "pages_fetched": pagination.get("pages_fetched", 1),
        "page_requests": pagination.get("page_requests", []),
        "warnings": pagination.get("warnings", []),
    }
    write_outputs(code, request_summary, daily, weekly, output_dir, state_result)

    return {
        "status": "ok",
        "security_code": code,
        "daily_rows": len(daily),
        "data_start": str(daily.index.min().date()),
        "data_end": str(daily.index.max().date()),
        "pages_fetched": pagination.get("pages_fetched", 1),
        "state": state_result["current_state"],
        "strict_analog_events": state_result["historical_analogs"]["strict"]["event_count"],
        "relaxed_analog_events": state_result["historical_analogs"]["relaxed"]["event_count"],
        "output": str(output_dir),
    }


def main():
    security_code = os.environ.get("ETF_SECURITY_CODE", "").strip() or DEFAULT_SECURITY_CODE
    result = run_research(security_code, DEFAULT_ADJUST)
    print(json.dumps(result, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
