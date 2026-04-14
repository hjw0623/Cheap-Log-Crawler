import logging
import re

from bs4 import BeautifulSoup

from collectors.dto import HotdealDTO
from collectors.html.base_html import BaseHTMLCollector

logger = logging.getLogger(__name__)


class EomisaeCollector(BaseHTMLCollector):
    source = "eomisae"
    list_url = "https://eomisae.co.kr/fs"

    def _parse_list(self, soup: BeautifulSoup) -> list[HotdealDTO]:
        dtos = []
        rows = soup.select("li.d-md-table-row")

        if not rows:
            rows = soup.select("div.list-row")

        for row in rows:
            try:
                dto = self._parse_row(row)
                if dto:
                    dtos.append(dto)
            except Exception as e:
                logger.warning(f"[{self.source}] 행 파싱 실패: {e}")

        return dtos

    def _parse_row(self, row) -> HotdealDTO | None:
        title_tag = row.select_one("a.na-subject")
        if not title_tag:
            return None

        title = title_tag.get_text(strip=True)
        link = title_tag.get("href", "")
        if not link.startswith("http"):
            link = f"https://eomisae.co.kr{link}"

        source_id = self._extract_id(link)
        if not source_id:
            return None

        # 조회수
        view_tag = row.select_one(".na-hit")
        view_count = self._safe_int(view_tag and view_tag.get_text(strip=True))

        # 댓글수
        comment_tag = row.select_one(".na-comment")
        comment_count = self._safe_int(comment_tag and comment_tag.get_text(strip=True))

        # 날짜
        date_tag = row.select_one(".na-date")
        posted_at = date_tag.get_text(strip=True) if date_tag else None

        return HotdealDTO(
            source=self.source,
            source_id=source_id,
            source_url=link,
            title=title,
            view_count=view_count,
            comment_count=comment_count,
            source_posted_at=posted_at,
        )

    def _extract_id(self, url: str) -> str | None:
        match = re.search(r"/(\d+)(?:\?|$)", url)
        return match.group(1) if match else None
