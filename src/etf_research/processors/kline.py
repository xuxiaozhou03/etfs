"""K-line cleaning and daily-to-weekly aggregation."""
import pandas as pd


def to_weekly(daily: pd.DataFrame) -> pd.DataFrame:
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "volume" in daily.columns:
        agg["volume"] = "sum"
    if "amount" in daily.columns:
        agg["amount"] = "sum"
    weekly = daily.resample("W-FRI").agg(agg).dropna(subset=["close"])
    last_trade_date = daily["close"].resample("W-FRI").apply(
        lambda values: values.index.max() if not values.empty else pd.NaT
    )
    weekly["week_end_trade_date"] = last_trade_date
    return weekly
