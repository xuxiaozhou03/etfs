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
                  weekly: pd.DataFrame, output_dir: Path,
                  state_result: dict | None = None) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    daily.to_csv(output_dir / "daily_boll.csv", encoding="utf-8-sig", index_label="trade_date")
    weekly.to_csv(output_dir / "weekly_boll.csv", encoding="utf-8-sig", index_label="week_label")
    d, w = daily.iloc[-1], weekly.iloc[-1]
    latest_week_complete = pd.Timestamp(w["week_end_trade_date"]).weekday() == 4
    summary = {
        "security_code": code,
        "price_basis": "前复权（adjust=1）",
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
            "is_complete": bool(latest_week_complete),
            "close": _number(w.get("close")), "boll_mid": _number(w.get("boll_mid")),
            "boll_upper": _number(w.get("boll_upper")), "boll_lower": _number(w.get("boll_lower")),
        },
        "collection_note": (
            "本次按begin/count分页回溯；数据起点为接口本次可返回的最早日期，"
            "不能仅凭分页停止证明覆盖全部上市历史。"
        ),
        "limitations": [
            "未纳入历史IOPV/NAV/溢价率；分析仅基于前复权行情。",
            "adjust=1按项目统一口径解释为前复权。",
            "周K由日K聚合；本周数据未结束时属于动态周线。",
            "历史状态统计为描述性频率，不代表未来收益保证。",
        ],
        "state_analysis_file": "state_analysis.json" if state_result else None,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        f"# {code} ETF状态与行情研究报告", "",
        f"- 数据范围：{summary['data_start']} 至 {summary['data_end']}",
        f"- 复权口径：{summary['price_basis']}",
        f"- 日线记录：{len(daily)}；聚合周线记录：{len(weekly)}",
        f"- BOLL：{BOLL_WINDOW}期、{BOLL_NUM_STD}倍标准差，ddof={BOLL_DDOF}",
        "", "## 最新日线", "",
        f"- 日期：{daily.index[-1].date()}", f"- 收盘：{_fmt(d.get('close'))}",
        f"- 中轨：{_fmt(d.get('boll_mid'))}", f"- 上轨：{_fmt(d.get('boll_upper'))}",
        f"- 下轨：{_fmt(d.get('boll_lower'))}", "", "## 最新动态周线", "",
        f"- 周内最后交易日：{pd.Timestamp(w['week_end_trade_date']).date()}",
        f"- 完整周线：{'是' if latest_week_complete else '否（本周动态数据）'}",
        f"- 收盘：{_fmt(w.get('close'))}", f"- 中轨：{_fmt(w.get('boll_mid'))}",
        f"- 上轨：{_fmt(w.get('boll_upper'))}", f"- 下轨：{_fmt(w.get('boll_lower'))}",
    ]
    if state_result:
        state = state_result["current_state"]
        lines += [
            "", "## 程序识别的当前状态", "",
            f"- 中期周线状态：{state.get('weekly_state')}",
            f"- 日线状态：{state.get('daily_state')}",
            f"- 价格形态：{state.get('shape')}",
            f"- 周线中轨4周变化：{state.get('weekly_mid_slope_4w_pct')}",
            f"- 周线中轨8周变化：{state.get('weekly_mid_slope_8w_pct')}",
            f"- 日线BOLL通道位置：{state.get('boll_position_0_1')}",
            "", "## 历史相似状态统计", "",
        ]
        for level, label in (("strict", "严格相似（周线+日线+形态）"),
                             ("relaxed", "宽松相似（周线+日线）")):
            analog = state_result["historical_analogs"][level]
            lines += [f"### {label}", "",
                      f"- 原始匹配数：{analog['raw_match_count']}",
                      f"- 间隔去重后事件数：{analog['event_count']}", ""]
            for horizon, stats in analog["forward_statistics"].items():
                if stats.get("sample_count"):
                    lines.append(
                        f"- {horizon}日：样本{stats['sample_count']}次，"
                        f"上涨概率{stats['up_probability_pct']}%，"
                        f"平均收益{stats['mean_return_pct']}%，"
                        f"中位数收益{stats['median_return_pct']}%，"
                        f"平均最大不利波动{stats['mean_mae_pct']}%。"
                    )
                else:
                    lines.append(f"- {horizon}日：有效样本不足。")
            lines.append("")
        lines += ["完整字段、样本日期、统计口径和置信区间见 state_analysis.json。"]
    lines += ["", "## 数据限制", *[f"- {x}" for x in summary["limitations"]]]
    (output_dir / "daily_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
