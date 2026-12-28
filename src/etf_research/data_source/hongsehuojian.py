"""Red Rocket K-line API client with backward history pagination."""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

import requests

from etf_research.config import API_URL, DEFAULT_KLINE_COUNT
from etf_research.parsers.kline_parser import extract_records, normalize_records


class HongsehuojianClient:
    def __init__(self, timeout: int = 45):
        self.timeout = timeout
        self.last_request_params: dict | None = None
        self.page_request_params: list[dict] = []
        self.pagination_warnings: list[str] = []

    @staticmethod
    def validate_security_code(code: str) -> str:
        code = code.strip().upper()
        if not re.fullmatch(r"[0-9]{6}\.(?:SH|SZ)", code):
            raise ValueError("证券代码格式应为6位代码.SH或6位代码.SZ，例如159941.SZ")
        return code

    @staticmethod
    def _has_rows(payload: dict) -> bool:
        data = payload.get("data") if isinstance(payload, dict) else None
        return isinstance(data, dict) and bool(str(data.get("items") or "").strip())

    def fetch_all_available(self, security_code: str, adjust: int = 1) -> dict:
        """Fetch all available daily bars in pages, moving the begin date backward.

        The first request is anchored on today. Each subsequent request uses
        the earliest date returned by the preceding page. Empty data ends the
        scan. A later-page request/parse error ends pagination but keeps the
        already collected pages; an initial-page error is raised.
        """
        code = self.validate_security_code(security_code)
        headers = {
            "Accept": "application/json, text/plain, */*",
            "User-Agent": "Mozilla/5.0 (compatible; etfs-research/0.3)",
            "Referer": f"https://hongsehuojian.com/index/h5/fundexh5bai/index.html?targetPage=indexDetail&securityCode={code}&pro=RedRocket-PC",
            "pro": "RedRocket-PC",
            "pla": "rr_Mac",
        }

        begin = date.today().strftime("%Y%m%d")
        pages: list[dict] = []
        all_records: list[dict] = []
        seen_dates: set[str] = set()
        self.page_request_params = []
        self.pagination_warnings = []

        while True:
            params = {
                "securityCode": code,
                "count": DEFAULT_KLINE_COUNT,
                "begin": begin,
                "period": "day",
                "adjust": adjust,
            }
            self.last_request_params = params.copy()
            self.page_request_params.append(params.copy())

            try:
                response = requests.get(
                    API_URL,
                    params=params,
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

                if not self._has_rows(payload):
                    break

                records, returned_code = extract_records(payload)
                if returned_code and returned_code.upper() != code:
                    raise ValueError(
                        f"请求代码为{code}，接口返回代码为{returned_code}，拒绝混用数据"
                    )
                page_frame = normalize_records(records)
                if page_frame.empty:
                    break

                page_dates = [stamp.strftime("%Y%m%d") for stamp in page_frame.index]
                new_records = 0
                for record, trade_date in zip(records, page_dates):
                    if trade_date not in seen_dates:
                        seen_dates.add(trade_date)
                        all_records.append(record)
                        new_records += 1

                pages.append(payload)
                earliest = min(page_frame.index).strftime("%Y%m%d")

                # Stop if the API repeats a page or cannot move further back.
                if new_records == 0 or earliest >= begin:
                    break

                # Even a short page is not assumed to be the end of history:
                # request the next older page until the API returns no rows.
                begin = earliest

            except Exception as exc:
                if not pages:
                    raise
                self.pagination_warnings.append(
                    f"历史分页在begin={begin}时中止：{type(exc).__name__}: {exc}"
                )
                break

        if not all_records:
            raise ValueError(f"{code}：接口没有返回任何可用日K数据")

        # Rebuild the standard payload shape consumed by extract_records().
        columns = list(all_records[0].keys())
        items = ";".join(
            ",".join(str(record.get(column, "")) for column in columns)
            for record in all_records
        )
        return {
            "code": 0,
            "msg": "paginated",
            "data": {
                "securityCode": code,
                "columns": ",".join(columns),
                "items": items,
            },
            "_pagination": {
                "pages_fetched": len(pages),
                "page_requests": self.page_request_params,
                "warnings": self.pagination_warnings,
            },
        }

    @staticmethod
    def save_raw(payload: dict, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "raw_response.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
