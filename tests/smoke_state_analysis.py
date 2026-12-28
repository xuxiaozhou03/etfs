"""Dependency-light smoke test for the deterministic state engine."""
import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from etf_research.analysis.state_analysis import analyze_states, write_state_outputs
from etf_research.indicators.boll import add_boll


def main():
    dates = pd.bdate_range("2018-01-01", periods=700)
    x = np.arange(len(dates), dtype=float)
    close = 1.0 + 0.0005 * x + 0.035 * np.sin(x / 13.0) + 0.012 * np.sin(x / 3.7)
    frame = pd.DataFrame({
        "open": close * (1 - 0.002),
        "high": close * 1.012,
        "low": close * 0.988,
        "close": close,
        "volume": 100000 + x,
        "amount": (100000 + x) * close,
    }, index=dates)
    result = analyze_states(add_boll(frame))
    assert len(result["state_history"]) == len(frame)
    assert result["current_state"]["weekly_state"] != "数据不足"
    assert set(result["historical_analogs"]) == {"strict", "relaxed"}
    json.dumps(result, ensure_ascii=False, allow_nan=False)
    with tempfile.TemporaryDirectory() as temp:
        write_state_outputs(result, Path(temp))
        assert (Path(temp) / "state_analysis.json").exists()
        assert (Path(temp) / "state_history.csv").exists()
    print("state-analysis smoke test passed")


if __name__ == "__main__":
    main()
