"""Red Rocket K-line API client."""
from __future__ import annotations

import json
import re
from pathlib import Path

import requests

from etf_research.config import (
    API_URL,
    DEFAULT_BEGIN_DATE,
    DEFAULT_KLINE_COUNT,
)


class HongsehuojianClient:
    def __init__(self, timeout: int = 45):
        self.timeout = timeout
        self.last_request_params: dict | None = None

    @staticmethod
    def validate_security_code(code: str) -> str:
        code = code.strip().upper()
        if not re.fullmatch(r"[0-9]{6}\.(?:SH|SZ)", code):
            raise ValueError("证券代码格式应为6位代码.SH或6位代码.SZ，例如159941.SZ")
        return code

    def fetch_all_available(self, security_code: str, adjust: int = 1) -> dict:
        """Fetch the configured five-year range using the API's known parameters.

        begin/count are deliberately internal defaults, not CI inputs. The
        source sample and the original working implementation use count=-1000
        and a YYYYMMDD begin date.
        """
        code = self.validate_security_code(security_code)
        headers = {
            "Accept": "application/json, text/plain, */*",
            "User-Agent": "Mozilla/5.0 (compatible; etfs-research/0.3)",
            "Referer": f"https://hongsehuojian.com/index/h5/fundexh5bai/index.html?targetPage=indexDetail&securityCode={code}&pro=RedRocket-PC",
            "pro": "RedRocket-PC",
            "pla": "rr_Mac",
        }
        self.last_request_params = {
            "securityCode": code,
            "count": DEFAULT_KLINE_COUNT,
            "begin": DEFAULT_BEGIN_DATE,
            "period": "day",
            "adjust": adjust,
        }
        response = requests.get(
            API_URL,
            params=self.last_request_params,
            headers=headers,
            timeout=self.timeout,
        )
        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            body = (response.text or "")[:1000]
            raise requests.HTTPError(
                f"{exc}; response body (first 1000 chars): {body}",
                response=response,
            ) from exc
        try:
            payload = response.json()
        except ValueError:
            raise ValueError("接口未返回JSON；请检查网络或数据源响应。") from None
        return payload

    @staticmethod
    def save_raw(payload: dict, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "raw_response.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
