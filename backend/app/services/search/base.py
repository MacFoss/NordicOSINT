from abc import ABC, abstractmethod

from app.models.investigation import InvestigationRequest, SearchResult


class BaseSearchModule(ABC):
    """Grunnlag for alle søkemoduler."""

    name: str = "base"
    description: str = ""

    @abstractmethod
    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        pass

    def _name_parts(self, full_name: str) -> tuple[str, str]:
        parts = full_name.strip().split()
        if len(parts) == 1:
            return parts[0], ""
        return parts[0], parts[-1]
