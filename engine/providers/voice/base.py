from engine.providers.base import BaseProvider


class VoiceProvider(BaseProvider):
    voices: list[str] = []

    def simulate(self, text: str, voice: str, **kwargs):
        return super().simulate(text=text, voice=voice, **kwargs)

    def run(self, text: str, voice: str, **kwargs):
        return super().run(text=text, voice=voice, **kwargs)