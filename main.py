import logging
import signal
import sys

from apscheduler.schedulers.blocking import BlockingScheduler

import config
from collectors.rss.ppomppu import PpomppuCollector
from collectors.rss.clien import ClienCollector
from collectors.html.ruliweb import RuliwebCollector
from collectors.html.coolenjoy import CoolenjoyCollector
from collectors.html.eomisae import EomisaeCollector
from scheduler.circuit_breaker import CircuitBreaker
from scheduler.jobs import run_collector

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/crawler.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# 수집기 + 서킷 브레이커 초기화
COLLECTORS = [
    (PpomppuCollector(), CircuitBreaker("ppomppu", config.CIRCUIT_BREAKER_COOLDOWN)),
    (ClienCollector(), CircuitBreaker("clien", config.CIRCUIT_BREAKER_COOLDOWN)),
    (RuliwebCollector(), CircuitBreaker("ruliweb", config.CIRCUIT_BREAKER_COOLDOWN)),
    (CoolenjoyCollector(), CircuitBreaker("coolenjoy", config.CIRCUIT_BREAKER_COOLDOWN)),
    (EomisaeCollector(), CircuitBreaker("eomisae", config.CIRCUIT_BREAKER_COOLDOWN)),
]

# 수집기별 스케줄 주기 (분)
SCHEDULES = {
    "ppomppu": 5,
    "clien": 10,
    "ruliweb": 3,
    "coolenjoy": 3,
    "eomisae": 5,
}


def main():
    import os
    os.makedirs("logs", exist_ok=True)

    logger.info("=== CheapLog Crawler 시작 ===")

    scheduler = BlockingScheduler()

    for collector, breaker in COLLECTORS:
        interval = SCHEDULES[collector.source]
        scheduler.add_job(
            run_collector,
            "interval",
            minutes=interval,
            args=[collector, breaker],
            id=f"collect_{collector.source}",
            name=f"{collector.source} 수집 ({interval}분)",
            max_instances=1,
        )
        logger.info(f"  [{collector.source}] {interval}분 간격 스케줄 등록")

    # 시작 시 1회 즉시 실행
    for collector, breaker in COLLECTORS:
        run_collector(collector, breaker)

    # 종료 시그널 처리
    def shutdown(signum, frame):
        logger.info("=== CheapLog Crawler 종료 ===")
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("=== CheapLog Crawler 종료 ===")


if __name__ == "__main__":
    main()
