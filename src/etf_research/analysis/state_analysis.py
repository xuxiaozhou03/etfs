"""Point-in-time multi-timeframe ETF state and historical analog analysis."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HORIZONS = (5, 10, 20, 40, 60)
MIN_HISTORY = 80
EVENT_GAP = 10


def _weekly_asof(daily: pd.DataFrame, end_date: pd.Timestamp) -> pd.DataFrame:
    """Aggregate daily bars through end_date; current week is intentionally partial."""
    part = daily.loc[:end_date]
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    for col in ("volume", "amount"):
        if col in part.columns:
            agg[col] = "sum"
    return part.resample("W-FRI").agg(agg).dropna(subset=["close"])


def _classify_weekly(weekly: pd.DataFrame) -> tuple[str, dict]:
    w = weekly.copy()
    mid = w["close"].rolling(20, min_periods=20).mean()
    if len(w) < 20 or pd.isna(mid.iloc[-1]):
        return "数据不足", {}
    now = float(mid.iloc[-1])
    slope4 = (now / float(mid.iloc[-5]) - 1) * 100 if len(w) >= 24 and mid.iloc[-5] else np.nan
    slope8 = (now / float(mid.iloc[-9]) - 1) * 100 if len(w) >= 28 and mid.iloc[-9] else np.nan
    close_gap = (float(w["close"].iloc[-1]) / now - 1) * 100
    if np.isfinite(slope4) and np.isfinite(slope8):
        if slope4 > 0.5 and slope8 > 1.0 and close_gap >= 0:
            state = "上升趋势"
        elif slope4 > 0.5 and slope8 > 0.5 and close_gap < 0:
            state = "上升趋势中的调整"
        elif slope4 < -0.5 and slope8 < -1.0 and close_gap <= 0:
            state = "下降趋势"
        elif slope4 < -0.5 and slope8 < -0.5 and close_gap > 0:
            state = "下降趋势中的反弹"
        elif abs(slope4) <= 0.5 and abs(slope8) <= 1.0:
            state = "横盘震荡"
        else:
            state = "趋势转换/混合"
    else:
        state = "数据不足"
    return state, {"weekly_mid": now, "weekly_mid_slope_4w_pct": slope4,
                   "weekly_mid_slope_8w_pct": slope8, "weekly_close_vs_mid_pct": close_gap}


def _classify_daily(daily: pd.DataFrame, i: int) -> tuple[str, str, dict]:
    row = daily.iloc[i]
    mid = row.get("boll_mid", np.nan)
    upper = row.get("boll_upper", np.nan)
    lower = row.get("boll_lower", np.nan)
    if pd.isna(mid) or pd.isna(upper) or pd.isna(lower):
        return "数据不足", "未分类", {}
    close = float(row["close"])
    pos = (close - float(lower)) / (float(upper) - float(lower)) if upper != lower else 0.5
    gap = (close / float(mid) - 1) * 100
    width = float(row.get("boll_width_pct", np.nan))
    prev = daily.iloc[i - 1] if i else row
    prev_mid = prev.get("boll_mid", np.nan)
    crossed_up = pd.notna(prev_mid) and float(prev["close"]) <= float(prev_mid) and close > float(mid)
    crossed_down = pd.notna(prev_mid) and float(prev["close"]) >= float(prev_mid) and close < float(mid)
    if close > float(upper):
        state = "收盘突破上轨"
    elif close < float(lower):
        state = "收盘跌破下轨"
    elif close >= float(mid):
        state = "中轨上方强势运行" if pos >= 0.5 else "中轨附近运行"
    else:
        state = "中轨下方弱势运行" if pos >= 0.25 else "下轨附近弱势"
    if i >= 60:
        r20 = (close / float(daily.iloc[i - 20]["close"]) - 1) * 100
        r60 = (close / float(daily.iloc[i - 60]["close"]) - 1) * 100
        recent_high = float(daily.iloc[i - 60:i + 1]["high"].max())
        recent_low = float(daily.iloc[i - 60:i + 1]["low"].min())
        draw_from_high = (close / recent_high - 1) * 100
        rise_from_low = (close / recent_low - 1) * 100
        if r60 > 3 and r20 > 1:
            shape = "趋势延续/偏强"
        elif r60 < -3 and r20 > 1:
            shape = "中期调整后的短期修复"
        elif r60 < -3 and r20 < -1:
            shape = "下降趋势/持续走弱"
        elif abs(r60) <= 3 and abs(r20) <= 1:
            shape = "区间震荡"
        elif r60 > 3 and r20 < -1:
            shape = "上升趋势中的回调"
        else:
            shape = "趋势转换/混合形态"
    else:
        r20 = r60 = draw_from_high = rise_from_low = np.nan
        shape = "数据不足"
    return state, shape, {
        "boll_position_0_1": pos, "close_vs_daily_mid_pct": gap,
        "daily_boll_width_pct": width, "return_20d_pct": r20,
        "return_60d_pct": r60, "drawdown_from_60d_high_pct": draw_from_high,
        "rise_from_60d_low_pct": rise_from_low,
        "crossed_above_mid_today": bool(crossed_up),
        "crossed_below_mid_today": bool(crossed_down),
    }


def _wilson(successes: int, n: int, z: float = 1.96):
    if not n:
        return None, None
    p = successes / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / den
    return round((center - half) * 100, 2), round((center + half) * 100, 2)


def _future_stats(daily: pd.DataFrame, event_indices: list[int], horizons=HORIZONS) -> dict:
    out = {}
    for horizon in horizons:
        rows = []
        for i in event_indices:
            end = i + horizon
            if end >= len(daily):
                continue
            entry = float(daily.iloc[i]["close"])
            future = daily.iloc[i + 1:end + 1]
            ret = (float(daily.iloc[end]["close"]) / entry - 1) * 100
            mfe = (float(future["high"].max()) / entry - 1) * 100
            mae = (float(future["low"].min()) / entry - 1) * 100
            rows.append((ret, mfe, mae))
        if not rows:
            out[str(horizon)] = {"sample_count": 0}
            continue
        arr = np.asarray(rows, dtype=float)
        wins = int((arr[:, 0] > 0).sum())
        lo, hi = _wilson(wins, len(rows))
        out[str(horizon)] = {
            "sample_count": len(rows), "up_count": wins,
            "down_count": int((arr[:, 0] < 0).sum()),
            "flat_count": int((arr[:, 0] == 0).sum()),
            "up_probability_pct": round(wins / len(rows) * 100, 2),
            "up_probability_wilson_95_pct": [lo, hi],
            "mean_return_pct": round(float(arr[:, 0].mean()), 3),
            "median_return_pct": round(float(np.median(arr[:, 0])), 3),
            "best_return_pct": round(float(arr[:, 0].max()), 3),
            "worst_return_pct": round(float(arr[:, 0].min()), 3),
            "mean_mfe_pct": round(float(arr[:, 1].mean()), 3),
            "mean_mae_pct": round(float(arr[:, 2].mean()), 3),
            "worst_mae_pct": round(float(arr[:, 2].min()), 3),
        }
    return out



def _select_spaced_events(indices: list[int], min_gap: int) -> list[int]:
    """Greedy chronological event selection with at least min_gap trading days."""
    chosen, last = [], -10**9
    for idx in sorted(indices):
        if idx - last >= min_gap:
            chosen.append(idx)
            last = idx
    return chosen


def _index_positions(frame: pd.DataFrame, dates) -> list[int]:
    return [frame.index.get_loc(pd.Timestamp(x)) for x in dates]


def analyze_states(daily: pd.DataFrame) -> dict:
    """Build point-in-time state labels and historical analog statistics."""
    frame = daily.copy().sort_index()
    state_rows = []
    for i, dt in enumerate(frame.index):
        weekly = _weekly_asof(frame, dt)
        weekly_state, weekly_metrics = _classify_weekly(weekly)
        daily_state, shape, daily_metrics = _classify_daily(frame, i)
        state_rows.append({
            "trade_date": dt.strftime("%Y-%m-%d"),
            "weekly_state": weekly_state, "daily_state": daily_state,
            "shape": shape, **weekly_metrics, **daily_metrics,
        })
    states = pd.DataFrame(state_rows).set_index("trade_date")
    valid = states[(states.weekly_state != "数据不足") &
                   (states.daily_state != "数据不足") &
                   (states.shape != "数据不足")]
    current = valid.iloc[-1]
    keys = ["weekly_state", "daily_state", "shape"]
    strict = valid[(valid[keys] == current[keys]).all(axis=1)]
    relaxed = valid[(valid["weekly_state"] == current["weekly_state"]) &
                    (valid["daily_state"] == current["daily_state"])]
    current_date = frame.index[-1]
    # Exclude the current observation: its forward returns are not yet known.
    prior = valid[pd.to_datetime(valid.index) < current_date]
    level_matches = {
        "unconditional": prior,
        "weekly_only": prior[prior["weekly_state"] == current["weekly_state"]],
        "relaxed": prior[(prior["weekly_state"] == current["weekly_state"]) &
                         (prior["daily_state"] == current["daily_state"])],
        "strict": prior[(prior[keys] == current[keys]).all(axis=1)],
    }

    def build_level(matches: pd.DataFrame) -> dict:
        candidates = _index_positions(frame, matches.index)
        clustered_events = _select_spaced_events(candidates, EVENT_GAP)
        nonoverlap_stats = {}
        nonoverlap_dates = {}
        for horizon in HORIZONS:
            selected = _select_spaced_events(candidates, horizon)
            key = str(horizon)
            nonoverlap_stats[key] = _future_stats(frame, selected, (horizon,))[key]
            nonoverlap_dates[key] = [
                frame.index[i].strftime("%Y-%m-%d") for i in selected
                if i + horizon < len(frame)
            ]
        return {
            "raw_match_count": len(matches),
            "event_count": len(clustered_events),
            "dates": [frame.index[i].strftime("%Y-%m-%d")
                      for i in clustered_events[-100:]],
            "forward_statistics": _future_stats(frame, clustered_events),
            "non_overlapping_forward_statistics": nonoverlap_stats,
            "non_overlapping_event_dates": nonoverlap_dates,
        }

    levels = {name: build_level(matches) for name, matches in level_matches.items()}
    strict_events = _select_spaced_events(_index_positions(frame, level_matches["strict"].index), EVENT_GAP)
    relaxed_events = _select_spaced_events(_index_positions(frame, level_matches["relaxed"].index), EVENT_GAP)
    latest = current.to_dict()
    for k, v in list(latest.items()):
        if pd.isna(v):
            latest[k] = None
        elif isinstance(v, (np.integer, np.floating)):
            latest[k] = float(v)
        elif isinstance(v, np.bool_):
            latest[k] = bool(v)
    history = []
    for record in states.reset_index().to_dict(orient="records"):
        clean = {}
        for key, value in record.items():
            if pd.isna(value):
                clean[key] = None
            elif isinstance(value, (np.integer, np.floating)):
                clean[key] = float(value)
            elif isinstance(value, np.bool_):
                clean[key] = bool(value)
            else:
                clean[key] = value
        history.append(clean)
    return {
        "methodology": {
            "price_basis": "前复权（adjust=1）",
            "weekly_source": "日K按W-FRI聚合；历史每个日期只使用截至当日数据",
            "bollinger": {"window": 20, "std_multiplier": 2, "ddof": 0},
            "weekly_trend_thresholds": "4周中轨变化>0.5%且8周>1%视为上行；反向阈值视为下行；中间区域视为震荡或转换",
            "shape_definition": "基于20日和60日收益率的规则分类；非人工图形识别",
            "historical_event_spacing_trading_days": EVENT_GAP,
            "forward_horizons_trading_days": list(HORIZONS),
            "probability_definition": "未来收盘收益>0的样本占比；95% Wilson区间",
            "comparison_levels": {
                "unconditional": "全部可用历史状态日，不附加状态条件",
                "weekly_only": "仅要求周线状态与当前相同",
                "relaxed": "周线和日线状态与当前相同",
                "strict": "周线、日线和形态均与当前相同"
            },
            "non_overlap_method": "对每个持有期限H分别按时间顺序选取事件，事件索引至少间隔H个交易日；每个期限样本数因此可能不同",
            "overlap_warning": "10日间隔事件统计的未来收益窗口可能重叠；Wilson区间仅为描述性参考。期限不重叠样本减少窗口重叠，但不能消除行情序列相关性，也不构成独立试验",
        },
        "current_state": latest,
        "state_history": history,
        "historical_analogs": {
            "unconditional": {"definition": "全部可用历史状态日，不附加状态条件", **levels["unconditional"]},
            "weekly_only": {"definition": "仅要求周线状态与当前相同", **levels["weekly_only"]},
            "relaxed": {"definition": "周线和日线状态相同，不要求形态相同", **levels["relaxed"]},
            "strict": {"definition": "周线状态、日线状态、形态三项完全相同", **levels["strict"]},
        },
    }


def write_state_outputs(result: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(result.get("state_history", [])).to_csv(
        output_dir / "state_history.csv", encoding="utf-8-sig", index=False
    )
    (output_dir / "state_analysis.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8"
    )
