import logging
from datetime import datetime

import config
from api.backend_client import BackendClient, RateLimitError, BlockedError
from collectors.base import BaseCollector
from collectors.id_cache import IdCache
from parser.title_parser import TitleParser
from scheduler.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)

# 공유 인스턴스
id_cache = IdCache(max_size=config.ID_CACHE_MAX_SIZE)
title_parser = TitleParser()
backend_client = BackendClient()


def run_collector(collector: BaseCollector, breaker: CircuitBreaker):
    """단일 수집기 실행 — 수집 → 파싱 → 전송 → 로그."""

    # 0. 서킷 브레이커 확인
    if not breaker.can_execute():
        logger.info(f"[{collector.source}] 서킷 OPEN 상태 — 수집 스킵")
        return

    try:
        # 1. 수집
        raw_dtos = collector.collect()

        # 2. 중복 필터링
        new_dtos = id_cache.filter_new(collector.source, raw_dtos)

        if not new_dtos:
            logger.info(f"[{collector.source}] 신규 게시글 없음 — 전송 스킵")
            breaker.on_success()
            return

        # 3. 제목 파싱
        parse_fail_count = 0
        for dto in new_dtos:
            parsed = title_parser.parse(dto.title)
            dto.store = parsed.store
            dto.product_name = parsed.product_name
            dto.price = parsed.price
            dto.shipping_fee = parsed.shipping_fee
            if parsed.is_parse_failed:
                parse_fail_count += 1

        # 4. 파싱 품질 확인
        parse_fail_rate = parse_fail_count / len(new_dtos)
        crawl_status = "success"
        if parse_fail_rate > 0.5:
            crawl_status = "partial"
            logger.warning(
                f"[{collector.source}] 파싱 실패율 {parse_fail_rate:.0%} — "
                f"사이트 구조 변경 의심"
            )

        # 5. 백엔드 일괄 전송
        result = backend_client.send_hotdeals(new_dtos)

        # 6. 전송 성공한 ID를 캐시에 기록
        id_cache.mark_sent(
            collector.source,
            [dto.source_id for dto in new_dtos],
        )

        # 7. 크롤 로그 전송
        backend_client.send_crawl_log(
            source=collector.source,
            status=crawl_status,
            collected_count=len(raw_dtos),
            new_count=result.new_count,
            parse_fail_count=parse_fail_count,
        )

        # 8. 서킷 브레이커 성공
        breaker.on_success()

        logger.info(
            f"[{collector.source}] 전송 완료 — "
            f"수집 {len(raw_dtos)}건, 신규 {len(new_dtos)}건, "
            f"저장 {result.new_count}건"
        )

    except RateLimitError:
        breaker.trip(reason="429 Rate Limit")
        backend_client.send_crawl_log(
            source=collector.source,
            status="fail",
            error_message="429 Rate Limit — 서킷 OPEN",
        )

    except BlockedError:
        breaker.trip(reason="403 Blocked")
        backend_client.send_crawl_log(
            source=collector.source,
            status="fail",
            error_message="403 Blocked — 서킷 OPEN, 수동 확인 필요",
        )

    except Exception as e:
        breaker.on_failure()
        backend_client.send_crawl_log(
            source=collector.source,
            status="fail",
            error_message=str(e),
        )
        logger.error(f"[{collector.source}] 수집 실패: {e}")
