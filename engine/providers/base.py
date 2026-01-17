from typing import Any, Dict
from abc import ABC, abstractmethod


class ProviderResult(Dict[str, Any]):
    """
    Standard result returned by all providers.
    Must include cost, even if zero.
    """
    pass


class BaseProvider(ABC):
    """
    Abstract base for all providers.
    """

    name: str

    @abstractmethod
    def simulate(self, **kwargs) -> Dict[str, Any]:
        """
        Return estimated cost / duration without side effects.
        """
        raise NotImplementedError

    @abstractmethod
    def run(self, **kwargs) -> ProviderResult:
        """
        Execute provider logic and return outputs + cost.
        """
        raise NotImplementedError