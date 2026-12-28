"""Shared research configuration."""
from pathlib import Path

API_URL = "https://hongsehuojian.com/fundex-quote/line/kline"

# GitHub Actions输入框为空时使用此默认证券代码。
DEFAULT_SECURITY_CODE = "159941.SZ"

DEFAULT_ADJUST = 1
# 每页最多请求1000条；begin由采集程序动态设置并向历史回溯。
DEFAULT_KLINE_COUNT = -1000

BOLL_WINDOW = 20
BOLL_NUM_STD = 2.0
BOLL_DDOF = 0
OUTPUT_ROOT = Path("output")
