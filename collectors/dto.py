from dataclasses import dataclass


@dataclass
class HotdealDTO:
    source: str
    source_id: str
    source_url: str
    title: str

    # 파싱 결과 (title_parser가 채움)
    store: str | None = None
    product_name: str | None = None
    price: int | None = None
    shipping_fee: int | None = None

    # 커뮤니티 반응
    view_count: int = 0
    comment_count: int = 0
    like_count: int = 0
    dislike_count: int = 0

    # 상태
    is_hot: bool = False
    is_expired: bool = False

    # 시간
    source_posted_at: str | None = None  # ISO 8601

    def to_api_dict(self) -> dict:
        """BackendClient가 API 전송 시 사용하는 camelCase 딕셔너리로 변환."""
        return {
            "source": self.source,
            "sourceId": self.source_id,
            "sourceUrl": self.source_url,
            "title": self.title,
            "store": self.store,
            "productName": self.product_name,
            "price": self.price,
            "shippingFee": self.shipping_fee,
            "viewCount": self.view_count,
            "commentCount": self.comment_count,
            "likeCount": self.like_count,
            "dislikeCount": self.dislike_count,
            "isHot": self.is_hot,
            "isExpired": self.is_expired,
            "sourcePostedAt": self.source_posted_at,
        }
