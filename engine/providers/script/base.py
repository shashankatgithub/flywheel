from engine.providers.base import BaseProvider


class ScriptProvider(BaseProvider):
    supports_long_form: bool = True

    def simulate(self, idea: str, minutes: int, **kwargs):
        return super().simulate(idea=idea, minutes=minutes, **kwargs)

    def run(self, idea: str, minutes: int, **kwargs):
        return super().run(idea=idea, minutes=minutes, **kwargs)