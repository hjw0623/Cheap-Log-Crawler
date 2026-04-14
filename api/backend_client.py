import logging
import time
from dataclasses import dataclass

import requests

import config
from collectors.dto import HotdealDTO

logger = logging.getLogger(__name__)


class RateLimitError(Exception):
    pass


class BlockedError(Exception):
    pass


@dataclass
class BatchResult:
    total_count: int = 0
    new_count: int = 0
    updated_count: int = 0

    @classmethod
    def from_response(cls, data: dict) -> "BatchResult":
        return cls(
            total_count=data.get("totalCount", 0),
            new_count=data.get("newCount", 0),
            updated_count=data.get("updatedCount", 0),
        )


class BackendClient:
    """Spring Boot 백엔드로 데이터를 전송하는 HTTP 클라이언트."""

    def __init__(self):
        self._base_url = config.BACKEND_URL.rstrip("/")
        self._headers = {
            "Content-Type": "application/json",
            "X-Internal-Key": config.INTERNAL_API_KEY,
        }
        self._timeout = config.REQUEST_TIMEOUT
        self._max_retry = config.MAX_RETRY

    def send_hotdeals(self, dtos: list[HotdealDTO]) -> BatchResult:
        payload = {"items": [dto.to_api_dict() for dto in dtos]}
        data = self._post("/api/internal/hotdeals/batch", json=payload)
        return BatchResult.from_response(data)

    def send_crawl_log(
        self,
        source: str,
        status: str,
        collected_count: int = 0,
        new_count: int = 0,
        parse_fail_count: int = 0,
        error_message: str | None = None,
    ):
        payload = {
            "source": source,
            "status": status,
            "collectedCount": collected_count,
            "newCount": new_count,
            "parseFailCount": parse_fail_count,
            "errorMessage": error_message,
        }
        try:
            self._post("/api/internal/crawl-logs", json=payload)
        except Exception as e:
            # 크롤 로그 전송 실패 시 로컬 백업
            logger.warning(f"크롤 로그 전송 실패, 로컬 기록: {e}")
            self._backup_crawl_log(payload)

    def _post(self, path: str, json: dict) -> dict:
        url = f"{self._base_url}{path}"

        for attempt in range(1, self._max_retry + 1):
            try:
                response = requests.post(
                    url, json=json, headers=self._headers, timeout=self._timeout
                )

                if response.status_code == 429:
                    raise RateLimitError("429 Rate Limit")
                if response.status_code == 403:
                    raise BlockedError("403 Blocked")

                response.raise_for_status()

                body = response.json()
                return body.get("data", {})

            except (RateLimitError, BlockedError):
                raise
            except Exception as e:
                if attempt == self._max_retry:
                    raise
                wait = 2 ** (attempt - 1)  # 1초 → 2초 → 4초
                logger.warning(
                    f"[{path}] 요청 실패 (시도 {attempt}/{self._max_retry}), "
                    f"{wait}초 후 재시도: {e}"
                )
                time.sleep(wait)

        return {}

    def _backup_crawl_log(self, payload: dict):
        """크롤 로그 전송 실패 시 로컬 파일에 백업."""
        import json
        import os

        os.makedirs("logs", exist_ok=True)
        with open("logs/crawl_log_backup.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
