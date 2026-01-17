from typing import Dict
from engine.providers.base import BaseProvider


class ProviderRegistry:
    """
    Central registry for all providers.
    """

    def __init__(self):
        self._providers: Dict[str, Dict[str, BaseProvider]] = {}

    def register(self, category: str, provider: BaseProvider):
        self._providers.setdefault(category, {})
        self._providers[category][provider.name] = provider

    def get(self, category: str, name: str) -> BaseProvider:
        return self._providers[category][name]

    def list(self, category: str):
        return list(self._providers.get(category, {}).keys())


# Global registry singleton
registry = ProviderRegistry()