"""Red Rocket K-line API client."""
from __future__ import annotations

import json
from pathlib import Path

import requests

from etf_research.config import API_URL


class HongsehuojianClient:
    def __init__(self, timeout: int = 45):
        self.timeout = timeout

    @staticmethod
    def validate_security_code(code: str) -> str:
        code = code.strip().upper()
        import re
        if not re.fullmatch(r"[0-9]{6}\.(?:SH|SZ)", code):
            raise ValueError("证券代码格式应为6位代码.SH或6位代码.SZ，例如159941.SZ")
        return code

    def fetch_all_available(self, security_code: str, adjust: int = 1) -> dict:
        """Ask the endpoint for its default/full available range.

        Deliberately omit begin/count: their pagination and boundary semantics
        have not been established. The returned coverage is reported verbatim;
        this method does not claim the endpoint returned all market history.
        """
        code = self.validate_security_code(security_code)
        headers = {
            "Accept": "application/json, text/plain, */*",
            "User-Agent": "Mozilla/5.0 (compatible; etfs-research/0.2)",
            "Referer": f"https://hongsehuojian.com/index/h5/fundexh5bai/index.html?targetPage=indexDetail&securityCode={code}&pro=RedRocket-PC",
            "pro": "RedRocket-PC",
            "pla": "rr_Mac",
        }
        response = requests.get(
            API_URL,
            params={"securityCode": code, "period": "day", "adjust": adjust},
            headers=headers,
            timeout=self.timeout,
        )
        response.raise_for_status()
        try:
            payload = response.json()
        except ValueError:
            raise ValueError(
                "接口未返回JSON；请检查网络或数据源响应。"
            ) from None
        return payload

    @staticmethod
    def save_raw(payload: dict, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "raw_response.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
