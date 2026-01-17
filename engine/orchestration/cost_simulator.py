from typing import Dict, Any, List

from engine.core.registry import registry
from engine.core import JobSpec


def simulate_job(job: JobSpec) -> Dict[str, Any]:
    """
    Simulate total cost for a JobSpec without executing anything.
    """

    breakdown: List[Dict[str, Any]] = []
    warnings: List[str] = []
    total_usd = 0.0
    total_seconds = 0.0

    # -------- Script --------
    if job.script:
        provider_name = job.script.get("provider")
        provider = registry.get("script", provider_name)
        try:
            result = provider.simulate(**job.script)
            cost = result.get("estimated_cost_usd", 0.0)
            seconds = result.get("estimated_seconds", 0.0)
            total_seconds += seconds
        except Exception as e:
            cost = 0.0
            seconds = 0.0
            warnings.append(f"Script simulation failed: {e}")

        breakdown.append({
            "step": "script",
            "provider": provider_name,
            "details": job.script,
            "estimated_usd": cost,
            "estimated_seconds": seconds,
        })
        total_usd += cost

    # -------- Voice --------
    if job.voice:
        provider_name = job.voice.get("provider")
        provider = registry.get("voice", provider_name)
        try:
            result = provider.simulate(**job.voice)
            cost = result.get("estimated_cost_usd", 0.0)
            seconds = result.get("estimated_seconds", 0.0)
            total_seconds += seconds
        except Exception as e:
            cost = 0.0
            seconds = 0.0
            warnings.append(f"Voice simulation failed: {e}")

        breakdown.append({
            "step": "voice",
            "provider": provider_name,
            "details": job.voice,
            "estimated_usd": cost,
            "estimated_seconds": seconds,
        })
        total_usd += cost

    # -------- Images --------
    if job.image:
        provider_name = job.image.get("provider")
        provider = registry.get("image", provider_name)
        prompts = job.image.get("prompts", [])
        try:
            result = provider.simulate(prompts=prompts)
            cost = result.get("estimated_cost_usd", 0.0)
            seconds = result.get("estimated_seconds", 0.0)
            total_seconds += seconds
        except Exception as e:
            cost = 0.0
            seconds = 0.0
            warnings.append(f"Image simulation failed: {e}")

        breakdown.append({
            "step": "image",
            "provider": provider_name,
            "details": {"images": len(prompts)},
            "estimated_usd": cost,
            "estimated_seconds": seconds,
        })
        total_usd += cost

    # -------- BGM --------
    if job.bgm and job.bgm.get("provider") != "off":
        provider_name = job.bgm.get("provider")
        provider = registry.get("bgm", provider_name)
        try:
            result = provider.simulate(duration_seconds=job.duration_seconds)
            cost = result.get("estimated_cost_usd", 0.0)
            seconds = result.get("estimated_seconds", 0.0)
            total_seconds += seconds
        except Exception as e:
            cost = 0.0
            seconds = 0.0
            warnings.append(f"BGM simulation failed: {e}")

        breakdown.append({
            "step": "bgm",
            "provider": provider_name,
            "details": job.bgm,
            "estimated_usd": cost,
            "estimated_seconds": seconds,
        })
        total_usd += cost

    # -------- Stock Video --------
    if job.stock_video:
        provider_name = job.stock_video.get("provider")
        provider = registry.get("stock_video", provider_name)
        queries = job.stock_video.get("queries", [])
        try:
            result = provider.simulate(queries=queries)
            cost = result.get("estimated_cost_usd", 0.0)
            seconds = result.get("estimated_seconds", 0.0)
            total_seconds += seconds
        except Exception as e:
            cost = 0.0
            seconds = 0.0
            warnings.append(f"Stock video simulation failed: {e}")

        breakdown.append({
            "step": "stock_video",
            "provider": provider_name,
            "details": {"queries": len(queries)},
            "estimated_usd": cost,
            "estimated_seconds": seconds,
        })
        total_usd += cost

    return {
        "currency": "USD",
        "total_usd": round(total_usd, 2),
        "total_seconds": round(total_seconds, 2),
        "breakdown": breakdown,
        "warnings": warnings,
    }
