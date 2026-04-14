import logging
from abc import abstractmethod
from datetime import datetime

import feedparser

import config
from collectors.base import BaseCollector
from collectors.dto import HotdealDTO

logger = logging.getLogger(__name__)


class BaseRSSCollector(BaseCollector):
    """RSS 피드 기반 수집기 공통 로직."""

    @property
    @abstractmethod
    def rss_url(self) -> str:
        pass

    def collect(self) -> list[HotdealDTO]:
        logger.info(f"[{self.source}] RSS 수집 시작: {self.rss_url}")

        feed = feedparser.parse(
            self.rss_url,
            agent=config.USER_AGENT,
        )

        if feed.bozo:
            logger.warning(f"[{self.source}] RSS 파싱 경고: {feed.bozo_exception}")

        dtos = []
        for entry in feed.entries:
            try:
                dto = self._parse_entry(entry)
                if dto:
                    dtos.append(dto)
            except Exception as e:
                logger.warning(f"[{self.source}] 엔트리 파싱 실패: {e}")

        logger.info(f"[{self.source}] RSS 수집 완료: {len(dtos)}건")
        return dtos

    @abstractmethod
    def _parse_entry(self, entry) -> HotdealDTO | None:
        """RSS 엔트리를 HotdealDTO로 변환."""
        pass

    def _parse_published(self, entry) -> str | None:
        """RSS의 published/updated를 ISO 8601로 변환."""
        published = entry.get("published_parsed") or entry.get("updated_parsed")
        if published:
            try:
                dt = datetime(*published[:6])
                return dt.isoformat()
            except Exception:
                pass
        return None
