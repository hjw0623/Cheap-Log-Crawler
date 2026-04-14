import re
from dataclasses import dataclass


@dataclass
class ParseResult:
    store: str | None = None
    product_name: str | None = None
    price: int | None = None
    shipping_fee: int | None = None
    is_parse_failed: bool = False


class TitleParser:
    """핫딜 제목에서 쇼핑몰명, 상품명, 가격, 배송비를 추출한다."""

    # 가격 패턴: (2,500,000/무료), (89,000원/2,500), (606,970원/무료배송)
    _price_pattern = re.compile(
        r"\([\s]*([0-9,]+)\s*원?\s*/\s*(.+?)\s*\)\s*$"
    )
    # 쇼핑몰명 패턴: [쿠팡], [네이버]
    _store_pattern = re.compile(r"^\s*\[([^\]]+)\]")
    # 특수기호 제거
    _special_chars = re.compile(r"[★☆●◆▶▷※~!@#\$%\^&\*]")
    # 마감/품절 태그
    _expired_tags = re.compile(r"\b(품절|마감|종료|sold\s*out)\b", re.IGNORECASE)

    def parse(self, title: str) -> ParseResult:
        result = ParseResult()
        remaining = title.strip()

        # 1. 쇼핑몰명 추출 (맨 앞 [])
        store_match = self._store_pattern.search(remaining)
        if store_match:
            store_raw = store_match.group(1).strip()
            # 복수 쇼핑몰 [쿠팡/11번가] → 첫 번째
            result.store = store_raw.split("/")[0].strip()
            remaining = remaining[store_match.end():].strip()

        # 2. 가격/배송비 추출 (맨 뒤 ())
        price_match = self._price_pattern.search(remaining)
        if price_match:
            price_str = price_match.group(1).replace(",", "")
            result.price = self._parse_price(price_str)
            result.shipping_fee = self._parse_shipping(price_match.group(2))
            remaining = remaining[: price_match.start()].strip()

        # 3. 상품명 추출 (나머지에서 특수기호 제거)
        product_name = self._special_chars.sub("", remaining).strip()
        # 여러 공백을 하나로
        product_name = re.sub(r"\s+", " ", product_name).strip()
        if product_name:
            result.product_name = product_name

        # 4. 파싱 품질 판단
        result.is_parse_failed = self._check_parse_failed(result, title)

        return result

    def _parse_price(self, price_str: str) -> int | None:
        try:
            return int(price_str)
        except ValueError:
            return None

    def _parse_shipping(self, shipping_str: str) -> int | None:
        shipping = shipping_str.strip()
        if any(kw in shipping for kw in ("무료", "free", "무배")):
            return 0
        # 숫자만 추출
        digits = re.sub(r"[^0-9]", "", shipping)
        if digits:
            return int(digits)
        return None

    def _check_parse_failed(self, result: ParseResult, original_title: str) -> bool:
        if result.price is None:
            return True
        if result.product_name is None or len(result.product_name) < 2:
            return True
        if result.store is None and "[" in original_title:
            return True
        return False
