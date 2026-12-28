"""CLI entry point: fetch, parse, process, calculate, report."""
import argparse
import json
from pathlib import Path

from etf_research.config import DEFAULT_ADJUST, DEFAULT_SECURITY_CODE, OUTPUT_ROOT
from etf_research.data_source.hongsehuojian import HongsehuojianClient
from etf_research.indicators.boll import add_boll
from etf_research.parsers.kline_parser import extract_records, normalize_records
from etf_research.processors.kline import to_weekly
from etf_research.reports.research_report import write_outputs


def main():
    parser = argparse.ArgumentParser(description="Fetch ETF K-lines and calculate BOLL")
    parser.add_argument("--security-code", default=DEFAULT_SECURITY_CODE)
    parser.add_argument("--adjust", type=int, choices=[0, 1, 2], default=DEFAULT_ADJUST)
    args = parser.parse_args()

    client = HongsehuojianClient()
    code = client.validate_security_code(args.security_code)
    output_dir = OUTPUT_ROOT / code.replace(".", "_")
    payload = client.fetch_all_available(code, args.adjust)
    client.save_raw(payload, output_dir)

    records, returned_code = extract_records(payload)
    if returned_code and returned_code.upper() != code:
        raise ValueError(f"请求代码为{code}，接口返回代码为{returned_code}，拒绝混用数据")
    daily = normalize_records(records)
    if daily.empty:
        raise ValueError("接口没有返回可用日K数据")
    daily = add_boll(daily)
    weekly = add_boll(to_weekly(daily))
    write_outputs(code, {"securityCode": code, "period": "day", "adjust": args.adjust,
                         "begin": None, "count": None}, daily, weekly, output_dir)
    print(json.dumps({"status": "ok", "security_code": code, "daily_rows": len(daily),
                      "data_start": str(daily.index.min().date()),
                      "data_end": str(daily.index.max().date()),
                      "output": str(output_dir)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
