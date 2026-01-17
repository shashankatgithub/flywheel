from engine.providers.base import BaseProvider


class AssemblyProvider(BaseProvider):
    """
    Responsible for stitching frames/clips/audio into final video.
    """

    def simulate(self, assets: dict, **kwargs):
        return super().simulate(assets=assets, **kwargs)

    def run(self, assets: dict, **kwargs):
        return super().run(assets=assets, **kwargs)