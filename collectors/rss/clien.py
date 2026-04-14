import re
import logging

from collectors.dto import HotdealDTO
from collectors.rss.base_rss import BaseRSSCollector

logger = logging.getLogger(__name__)


class ClienCollector(BaseRSSCollector):
    source = "clien"
    rss_url = "https://www.clien.net/service/board/jirum?rss=1"

    def _parse_entry(self, entry) -> HotdealDTO | None:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()

        if not title or not link:
            return None

        source_id = self._extract_id(link)
        if not source_id:
            return None

        return HotdealDTO(
            source=self.source,
            source_id=source_id,
            source_url=link,
            title=title,
            source_posted_at=self._parse_published(entry),
        )

    def _extract_id(self, url: str) -> str | None:
        # /service/board/jirum/18830277
        match = re.search(r"/jirum/(\d+)", url)
        return match.group(1) if match else None
