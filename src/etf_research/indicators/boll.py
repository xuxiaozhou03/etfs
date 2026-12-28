"""Bollinger Bands calculations."""
import pandas as pd

from etf_research.config import BOLL_DDOF, BOLL_NUM_STD, BOLL_WINDOW


def add_boll(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    mid = result["close"].rolling(BOLL_WINDOW, min_periods=BOLL_WINDOW).mean()
    std = result["close"].rolling(BOLL_WINDOW, min_periods=BOLL_WINDOW).std(ddof=BOLL_DDOF)
    result["boll_mid"] = mid
    result["boll_upper"] = mid + BOLL_NUM_STD * std
    result["boll_lower"] = mid - BOLL_NUM_STD * std
    result["boll_width_pct"] = (result["boll_upper"] - result["boll_lower"]) / mid * 100
    result["close_vs_mid_pct"] = (result["close"] / mid - 1) * 100
    return result
