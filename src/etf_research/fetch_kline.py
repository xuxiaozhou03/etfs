#!/usr/bin/env python3
"""Fetch Red Rocket daily K-lines, calculate daily/weekly BOLL, and export research files.

This first iteration deliberately supports one ETF (159941.SZ) and does not
generate trading recommendations. The API response schema is not yet verified;
the raw response is always saved so the field mapping can be corrected safely.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests

BASE_URL = "https://hongsehuojian.com/fundex-quote/line/kline"
DEFAULT_CODE = "159941.SZ"
ALIASES = {
    "date": {"date", "day", "trade_date", "tradedate", "datetime", "time", "timestamp", "t"},
    "open": {"open", "openprice", "o"},
    "high": {"high", "highprice", "h"},
    "low": {"low", "lowprice", "l"},
    "close": {"close", "closeprice", "price", "收盘", "收盘价", "c"},
    "volume": {"volume", "vol", "成交量", "v"},
    "amount": {"amount", "turnover", "成交额", "a"},
}


def norm_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", str(value).lower())


def find_record_list(node: Any) -> list | None:
    """Find the first list of objects that looks like K-line records."""
    if isinstance(node, list):
        if node and all(isinstance(x, dict) for x in node):
            keys = {norm_key(k) for row in node[:5] for k in row}
            has_close = bool(keys & {norm_key(x) for x in ALIASES["close"]})
            has_date = bool(keys & {norm_key(x) for x in ALIASES["date"]})
            if has_close and has_date:
                return node
        for item in node:
            found = find_record_list(item)
            if found is not None:
                return found
    elif isinstance(node, dict):
        for value in node.values():
            found = find_record_list(value)
            if found is not None:
                return found
    return None


def pick(row: dict, field: str):
    aliases = {norm_key(x) for x in ALIASES[field]}
    for key, value in row.items():
        if norm_key(key) in aliases:
            return value
    return None


def parse_date(value: Any) -> pd.Timestamp:
    if isinstance(value, (int, float)):
        number = float(value)
        unit = "ms" if number > 10_000_000_000 else "s"
        return pd.to_datetime(number, unit=unit, utc=True).tz_convert(None).normalize()
    text = str(value).strip()
    if text.isdigit() and len(text) == 8:
        return pd.to_datetime(text, format="%Y%m%d")
    if text.isdigit() and len(text) in (10, 13):
        number = int(text)
        return parse_date(number)
    return pd.to_datetime(text).tz_localize(None).normalize()


def normalize_records(records: list) -> pd.DataFrame:
    rows = []
    for raw in records:
        row = {field: pick(raw, field) for field in ALIASES}
        if row["date"] is None or row["close"] is None:
            continue
        rows.append(row)
    if not rows:
        raise ValueError("K线记录中未识别到日期和收盘价字段；请检查 artifacts/raw_response.json 后补充字段映射。")
    frame = pd.DataFrame(rows)
    frame["date"] = frame["date"].map(parse_date)
    for col in ("open", "high", "low", "close", "volume", "amount"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame = frame.dropna(subset=["date", "close"]).sort_values("date")
    frame = frame.drop_duplicates(subset=["date"], keep="last").set_index("date")
    for col in ("open", "high", "low"):
        if frame[col].isna().all():
            frame[col] = frame["close"]
    return frame


def add_boll(frame: pd.DataFrame, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    result = frame.copy()
    mid = result["close"].rolling(window=window, min_periods=window).mean()
    # Population standard deviation (ddof=0); methodology is documented and fixed for v1.
    sigma = result["close"].rolling(window=window, min_periods=window).std(ddof=0)
    result["boll_mid"] = mid
    result["boll_upper"] = mid + num_std * sigma
    result["boll_lower"] = mid - num_std * sigma
    result["boll_width_pct"] = (result["boll_upper"] - result["boll_lower"]) / mid * 100
    result["close_vs_mid_pct"] = (result["close"] / mid - 1) * 100
    return result


def to_weekly(daily: pd.DataFrame) -> pd.DataFrame:
    aggregation = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "volume" in daily:
        aggregation["volume"] = "sum"
    if "amount" in daily:
        aggregation["amount"] = "sum"
    weekly = daily.resample("W-FRI").agg(aggregation).dropna(subset=["close"])
    # Keep the actual final trading date in each weekly bar for traceability.
    dates = daily.reset_index().set_index("date").resample("W-FRI").apply(
        lambda x: x.index.max() if len(x) else pd.NaT
    )
    weekly["week_end_trade_date"] = dates
    return weekly


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--security-code", default=DEFAULT_CODE)
    parser.add_argument("--count", type=int, default=-1000)
    parser.add_argument("--begin", default=(date.today() - timedelta(days=5 * 365)).strftime("%Y%m%d"))
    parser.add_argument("--period", choices=["day"], default="day")
    parser.add_argument("--adjust", type=int, choices=[0, 1, 2], default=1)
    parser.add_argument("--output", default="output/159941")
    args = parser.parse_args()

    if args.security_code != DEFAULT_CODE:
        raise SystemExit(f"本阶段仅允许研究 {DEFAULT_CODE}，收到：{args.security_code}")

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    params = {
        "securityCode": args.security_code,
        "count": args.count,
        "begin": args.begin,
        "period": args.period,
        "adjust": args.adjust,
    }
    headers = {
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (compatible; etfs-research/0.1)",
        "Referer": f"https://hongsehuojian.com/index/h5/fundexh5bai/index.html?targetPage=indexDetail&securityCode={args.security_code}&pro=RedRocket-PC",
        "pro": "RedRocket-PC",
        "pla": "rr_Mac",
    }
    # Optional private cookie may be configured as a GitHub Actions secret.
    cookie = os.getenv("REDROCKET_COOKIE", "").strip()
    if cookie:
        headers["Cookie"] = cookie

    response = requests.get(BASE_URL, params=params, headers=headers, timeout=45)
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        (out / "raw_response.txt").write_text(response.text, encoding="utf-8")
        raise SystemExit("接口未返回JSON，原始响应已保存。") from exc

    (out / "raw_response.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    records = find_record_list(payload)
    if records is None:
        raise SystemExit(
            "接口JSON中未识别到K线记录。已保存 raw_response.json；"
            "请根据实际字段结构调整解析器，当前不会猜测字段。"
        )

    daily = normalize_records(records)
    if daily.empty:
        raise SystemExit("识别到记录列表，但没有可用的日K数据。")
    daily = add_boll(daily)
    weekly = add_boll(to_weekly(daily))

    daily.to_csv(out / "daily_boll.csv", encoding="utf-8-sig", index_label="trade_date")
    weekly.to_csv(out / "weekly_boll.csv", encoding="utf-8-sig", index_label="week_label")

    latest = daily.iloc[-1]
    latest_week = weekly.iloc[-1]
    summary = {
        "security_code": args.security_code,
        "source": BASE_URL,
        "request_params": params,
        "data_start": str(daily.index.min().date()),
        "data_end": str(daily.index.max().date()),
        "daily_rows": int(len(daily)),
        "weekly_rows": int(len(weekly)),
        "boll": {"window": 20, "num_std": 2, "std_ddof": 0},
        "latest_daily": {
            "date": str(daily.index[-1].date()),
            "open": _num(latest.get("open")),
            "high": _num(latest.get("high")),
            "low": _num(latest.get("low")),
            "close": _num(latest.get("close")),
            "boll_mid": _num(latest.get("boll_mid")),
            "boll_upper": _num(latest.get("boll_upper")),
            "boll_lower": _num(latest.get("boll_lower")),
        },
        "latest_weekly": {
            "week_label": str(weekly.index[-1].date()),
            "actual_week_end_trade_date": str(pd.Timestamp(latest_week["week_end_trade_date"]).date()),
            "close": _num(latest_week.get("close")),
            "boll_mid": _num(latest_week.get("boll_mid")),
            "boll_upper": _num(latest_week.get("boll_upper")),
            "boll_lower": _num(latest_week.get("boll_lower")),
        },
        "limitations": [
            "接口字段映射尚需用首次真实响应核验。",
            "本版本只计算K线和BOLL，不产生买卖建议。",
            "adjust参数含义需以数据源文档/实测核验；原始响应已留档。",
            "当前未采集历史IOPV/NAV/溢价率，不能据此模拟真实成交价格。",
        ],
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report = [
        "# 159941 K线与BOLL数据报告",
        "",
        f"- 数据范围：{summary['data_start']} 至 {summary['data_end']}",
        f"- 日线记录：{len(daily)}",
        f"- 周线记录：{len(weekly)}",
        "- BOLL：20期、2倍标准差，ddof=0",
        "",
        "## 最新日线",
        "",
        f"- 日期：{daily.index[-1].date()}",
        f"- 收盘：{_fmt(latest.get('close'))}",
        f"- 中轨：{_fmt(latest.get('boll_mid'))}",
        f"- 上轨：{_fmt(latest.get('boll_upper'))}",
        f"- 下轨：{_fmt(latest.get('boll_lower'))}",
        "",
        "## 最新周线",
        "",
        f"- 周内最后交易日：{pd.Timestamp(latest_week['week_end_trade_date']).date()}",
        f"- 收盘：{_fmt(latest_week.get('close'))}",
        f"- 中轨：{_fmt(latest_week.get('boll_mid'))}",
        f"- 上轨：{_fmt(latest_week.get('boll_upper'))}",
        f"- 下轨：{_fmt(latest_week.get('boll_lower'))}",
        "",
        "## 数据限制",
        *[f"- {x}" for x in summary["limitations"]],
    ]
    (out / "daily_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "output": str(out), "daily_rows": len(daily), "weekly_rows": len(weekly)}, ensure_ascii=False))


def _num(value):
    return None if pd.isna(value) else float(value)


def _fmt(value):
    return "N/A" if pd.isna(value) else f"{float(value):.4f}"


if __name__ == "__main__":
    main()
