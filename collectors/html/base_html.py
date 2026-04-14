import logging
import time
from abc import abstractmethod

import requests
from bs4 import BeautifulSoup

import config
from collectors.base import BaseCollector
from collectors.dto import HotdealDTO

logger = logging.getLogger(__name__)


class BaseHTMLCollector(BaseCollector):
    """HTML 크롤링 기반 수집기 공통 로직."""

    @property
    @abstractmethod
    def list_url(self) -> str:
        pass

    def collect(self) -> list[HotdealDTO]:
        logger.info(f"[{self.source}] HTML 수집 시작: {self.list_url}")

        html = self._fetch(self.list_url)
        if not html:
            return []

        soup = BeautifulSoup(html, "lxml")
        dtos = self._parse_list(soup)

        logger.info(f"[{self.source}] HTML 수집 완료: {len(dtos)}건")
        return dtos

    @abstractmethod
    def _parse_list(self, soup: BeautifulSoup) -> list[HotdealDTO]:
        """게시판 목록 페이지를 파싱하여 HotdealDTO 리스트 반환."""
        pass

    def _fetch(self, url: str) -> str | None:
        try:
            response = requests.get(
                url,
                headers={
                    "User-Agent": config.USER_AGENT,
                    "Accept-Language": "ko-KR,ko;q=0.9",
                },
                timeout=config.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            return response.text
        except Exception as e:
            logger.error(f"[{self.source}] HTTP 요청 실패 [{url}]: {e}")
            raise

    def _safe_int(self, text: str | None, default: int = 0) -> int:
        """문자열에서 숫자만 추출하여 int 반환."""
        if not text:
            return default
        import re
        digits = re.sub(r"[^0-9]", "", text)
        return int(digits) if digits else default
