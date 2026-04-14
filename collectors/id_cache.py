from collections import defaultdict, deque


class IdCache:
    """수집기별 최근 source_id를 캐싱한다. (인메모리, 프로세스 재시작 시 초기화)"""

    def __init__(self, max_size: int = 200):
        self._cache: dict[str, set[str]] = defaultdict(set)
        self._order: dict[str, deque[str]] = defaultdict(deque)
        self._max_size = max_size

    def filter_new(self, source: str, dtos: list) -> list:
        """이미 전송한 게시글을 제외하고 신규 게시글만 반환."""
        cached = self._cache[source]
        return [dto for dto in dtos if dto.source_id not in cached]

    def mark_sent(self, source: str, source_ids: list[str]):
        """전송 완료된 source_id를 캐시에 추가."""
        cached = self._cache[source]
        order = self._order[source]

        for sid in source_ids:
            if sid not in cached:
                cached.add(sid)
                order.append(sid)

        # 캐시 크기 제한 (오래된 항목부터 제거)
        while len(cached) > self._max_size:
            old = order.popleft()
            cached.discard(old)
