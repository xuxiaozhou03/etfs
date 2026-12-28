"""Shared research configuration."""
from pathlib import Path

API_URL = "https://hongsehuojian.com/fundex-quote/line/kline"
DEFAULT_SECURITY_CODE = "159941.SZ"
DEFAULT_ADJUST = 1
BOLL_WINDOW = 20
BOLL_NUM_STD = 2.0
BOLL_DDOF = 0
OUTPUT_ROOT = Path("output")
