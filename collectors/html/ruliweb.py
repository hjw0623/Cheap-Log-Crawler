import logging
import re

from bs4 import BeautifulSoup

from collectors.dto import HotdealDTO
from collectors.html.base_html import BaseHTMLCollector

logger = logging.getLogger(__name__)


class RuliwebCollector(BaseHTMLCollector):
    source = "ruliweb"
    list_url = "https://bbs.ruliweb.com/market/board/1020"

    def _parse_list(self, soup: BeautifulSoup) -> list[HotdealDTO]:
        dtos = []
        rows = soup.select("tr.table_body")

        for row in rows:
            try:
                dto = self._parse_row(row)
                if dto:
                    dtos.append(dto)
            except Exception as e:
                logger.warning(f"[{self.source}] 행 파싱 실패: {e}")

        return dtos

    def _parse_row(self, row) -> HotdealDTO | None:
        # 제목
        title_tag = row.select_one("a.deco")
        if not title_tag:
            return None

        title = title_tag.get_text(strip=True)
        link = title_tag.get("href", "")
        if not link.startswith("http"):
            link = f"https://bbs.ruliweb.com{link}"

        # source_id
        source_id = self._extract_id(link)
        if not source_id:
            return None

        # 조회수
        view_count = self._safe_int(
            row.select_one("td.hit")
        and row.select_one("td.hit").get_text(strip=True))

        # 추천수
        like_count = self._safe_int(
            row.select_one("td.recomd")
        and row.select_one("td.recomd").get_text(strip=True))

        # 댓글수
        comment_tag = row.select_one("a.num_reply span.num")
        comment_count = self._safe_int(comment_tag and comment_tag.get_text(strip=True))

        # 날짜
        date_tag = row.select_one("td.time")
        posted_at = date_tag.get_text(strip=True) if date_tag else None

        # 핫글 여부
        is_hot = "hit" in row.get("class", []) or bool(row.select_one(".icon_hit"))

        return HotdealDTO(
            source=self.source,
            source_id=source_id,
            source_url=link,
            title=title,
            view_count=view_count,
            comment_count=comment_count,
            like_count=like_count,
            is_hot=is_hot,
            source_posted_at=posted_at,
        )

    def _extract_id(self, url: str) -> str | None:
        match = re.search(r"/(\d+)(?:\?|$)", url)
        return match.group(1) if match else None
