"""Persist research datasets and concise Markdown summary."""
import json
from pathlib import Path

import pandas as pd

from etf_research.config import BOLL_DDOF, BOLL_NUM_STD, BOLL_WINDOW


def _number(value):
    return None if pd.isna(value) else float(value)


def _fmt(value):
    return "N/A" if pd.isna(value) else f"{float(value):.4f}"


def write_outputs(code: str, request_params: dict, daily: pd.DataFrame,
                  weekly: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    daily.to_csv(output_dir / "daily_boll.csv", encoding="utf-8-sig", index_label="trade_date")
    weekly.to_csv(output_dir / "weekly_boll.csv", encoding="utf-8-sig", index_label="week_label")
    d, w = daily.iloc[-1], weekly.iloc[-1]
    summary = {
        "security_code": code,
        "request_params": request_params,
        "data_start": str(daily.index.min().date()),
        "data_end": str(daily.index.max().date()),
        "daily_rows": int(len(daily)),
        "weekly_rows": int(len(weekly)),
        "boll": {"window": BOLL_WINDOW, "num_std": BOLL_NUM_STD, "std_ddof": BOLL_DDOF},
        "latest_daily": {
            "date": str(daily.index[-1].date()), "close": _number(d.get("close")),
            "boll_mid": _number(d.get("boll_mid")), "boll_upper": _number(d.get("boll_upper")),
            "boll_lower": _number(d.get("boll_lower")),
        },
        "latest_weekly": {
            "week_label": str(weekly.index[-1].date()),
            "actual_week_end_trade_date": str(pd.Timestamp(w["week_end_trade_date"]).date()),
            "close": _number(w.get("close")), "boll_mid": _number(w.get("boll_mid")),
            "boll_upper": _number(w.get("boll_upper")), "boll_lower": _number(w.get("boll_lower")),
        },
        "collection_note": (
            "请求未传begin/count，获取数据源默认返回范围；"
            "是否覆盖该证券全部上市历史尚未验证，不能据此宣称全量。"
        ),
        "limitations": [
            "需核验接口默认返回范围及是否存在条数上限/分页机制。",
            "adjust参数含义仍需数据源文档或实测核验。",
            "当前仅计算K线和BOLL，不产生买卖建议。",
            "当前未采集历史IOPV/NAV/溢价率。",
        ],
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        f"# {code} K线与BOLL数据报告", "",
        f"- 数据范围：{summary['data_start']} 至 {summary['data_end']}",
        f"- 日线记录：{len(daily)}；周线记录：{len(weekly)}",
        f"- BOLL：{BOLL_WINDOW}期、{BOLL_NUM_STD}倍标准差，ddof={BOLL_DDOF}",
        "", "## 最新日线", "",
        f"- 日期：{daily.index[-1].date()}", f"- 收盘：{_fmt(d.get('close'))}",
        f"- 中轨：{_fmt(d.get('boll_mid'))}", f"- 上轨：{_fmt(d.get('boll_upper'))}",
        f"- 下轨：{_fmt(d.get('boll_lower'))}", "", "## 最新周线", "",
        f"- 周内最后交易日：{pd.Timestamp(w['week_end_trade_date']).date()}",
        f"- 收盘：{_fmt(w.get('close'))}", f"- 中轨：{_fmt(w.get('boll_mid'))}",
        f"- 上轨：{_fmt(w.get('boll_upper'))}", f"- 下轨：{_fmt(w.get('boll_lower'))}",
        "", "## 数据限制", *[f"- {x}" for x in summary["limitations"]],
    ]
    (output_dir / "daily_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
