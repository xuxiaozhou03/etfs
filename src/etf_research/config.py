"""Shared research configuration."""
from datetime import date, timedelta
from pathlib import Path

API_URL = "https://hongsehuojian.com/fundex-quote/line/kline"
DEFAULT_SECURITY_CODE = "159941.SZ"
DEFAULT_ADJUST = 1
# These are internal collection defaults; CI users do not need to supply them.
DEFAULT_KLINE_COUNT = -1000
DEFAULT_BEGIN_DATE = (date.today() - timedelta(days=5 * 365)).strftime("%Y%m%d")
BOLL_WINDOW = 20
BOLL_NUM_STD = 2.0
BOLL_DDOF = 0
OUTPUT_ROOT = Path("output")
