from engine.providers.base import BaseProvider


class ImageProvider(BaseProvider):
    local: bool = False

    def simulate(self, prompts: list[str], **kwargs):
        return super().simulate(prompts=prompts, **kwargs)

    def run(self, prompts: list[str], **kwargs):
        return super().run(prompts=prompts, **kwargs)