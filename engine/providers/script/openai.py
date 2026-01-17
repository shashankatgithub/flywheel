from typing import Dict, Any
from engine.providers.script.base import ScriptProvider
from engine.script_agent import generate_script_package


class OpenAIScriptProvider(ScriptProvider):
    """
    Script provider backed by existing OpenAI-based script_agent.
    This is a thin wrapper — no logic duplication.
    """

    name = "openai"
    supports_long_form = True

    def simulate(self, idea: str, minutes: int, **kwargs) -> Dict[str, Any]:
        """
        Rough cost simulation.
        We intentionally keep this conservative.
        """
        # Very rough heuristic: ~150 tokens per minute
        estimated_tokens = minutes * 150

        # Adjust if long-form mode is requested
        if kwargs.get("long"):
            estimated_tokens *= 1.5

        # Conservative OpenAI estimate (can refine later)
        estimated_cost_usd = round(estimated_tokens * 0.00001, 4)

        return {
            "estimated_tokens": int(estimated_tokens),
            "estimated_cost_usd": estimated_cost_usd,
        }

    def run(self, idea: str, minutes: int, **kwargs) -> Dict[str, Any]:
        """
        Execute script generation using existing script_agent.
        """
        # Pass through all kwargs to preserve existing behavior
        pkg = generate_script_package(
            idea=idea,
            minutes=minutes,
            **kwargs,
        )

        return {
            "output": {
                "script": pkg.get("script") or pkg.get("full_script"),
                "beats": pkg.get("beats", []),
            },
            "metadata": {
                "provider": self.name,
                "minutes": minutes,
            },
            "cost": {
                "provider": self.name,
                # Real cost accounting can be added later
                "usd": None,
            },
        }

from engine.core.registry import registry
registry.register("script", OpenAIScriptProvider())