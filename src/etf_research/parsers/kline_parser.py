"""Decode and validate Red Rocket K-line payloads."""
from __future__ import annotations

import re
from typing import Any

import pandas as pd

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


def extract_records(payload: dict) -> tuple[list[dict], str | None]:
    if not isinstance(payload, dict):
        raise ValueError("接口JSON顶层不是对象")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("接口JSON缺少data对象")
    returned_code = data.get("securityCode")
    columns, items = data.get("columns"), data.get("items")
    if isinstance(columns, str) and isinstance(items, str):
        names = [x.strip() for x in columns.split(",")]
        records = []
        for line_no, line in enumerate(items.split(";"), 1):
            if not line.strip():
                continue
            values = [x.strip() for x in line.split(",")]
            if len(values) != len(names):
                raise ValueError(
                    f"items第{line_no}条记录有{len(values)}列，columns声明{len(names)}列"
                )
            records.append(dict(zip(names, values)))
        if not records:
            raise ValueError("data.items为空，没有K线记录")
        return records, returned_code
    raise ValueError("未识别接口K线结构：期望data.columns和data.items字符串")


def normalize_records(records: list[dict]) -> pd.DataFrame:
    rows = []
    aliases = {field: {norm_key(x) for x in names} for field, names in ALIASES.items()}
    for raw in records:
        row = {}
        for field, names in aliases.items():
            row[field] = next((v for k, v in raw.items() if norm_key(k) in names), None)
        if row["date"] is not None and row["close"] is not None:
            rows.append(row)
    if not rows:
        raise ValueError("记录中没有识别到日期和收盘价字段；请检查raw_response.json并补充字段映射")
    frame = pd.DataFrame(rows)
    frame["date"] = frame["date"].map(parse_trade_date)
    for col in ("open", "high", "low", "close", "volume", "amount"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame = frame.dropna(subset=["date", "close"]).sort_values("date")
    frame = frame.drop_duplicates(subset=["date"], keep="last").set_index("date")
    for col in ("open", "high", "low"):
        if frame[col].isna().all():
            frame[col] = frame["close"]
    return frame


def parse_trade_date(value: Any) -> pd.Timestamp:
    if isinstance(value, (int, float)):
        unit = "ms" if float(value) > 10_000_000_000 else "s"
        return pd.to_datetime(value, unit=unit, utc=True).tz_convert(None).normalize()
    value = str(value).strip()
    if value.isdigit() and len(value) == 8:
        return pd.to_datetime(value, format="%Y%m%d")
    if value.isdigit() and len(value) in (10, 13):
        return parse_trade_date(int(value))
    return pd.to_datetime(value).tz_localize(None).normalize()
