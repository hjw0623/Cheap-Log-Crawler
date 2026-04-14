from abc import ABC, abstractmethod
from collectors.dto import HotdealDTO


class BaseCollector(ABC):
    source: str  # 하위 클래스에서 반드시 정의

    @abstractmethod
    def collect(self) -> list[HotdealDTO]:
        """핫딜 목록을 수집하여 반환한다."""
        pass
