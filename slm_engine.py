# slm_engine.py — Local SLM integration via Ollama
# Ollama must be running at http://localhost:11434
# Install: https://ollama.ai  |  then: ollama pull llama3.2
from __future__ import annotations
import json
import threading
import queue
from typing import Callable

try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False

OLLAMA_URL = "http://localhost:11434"
PREFERRED_MODELS = ["llama3.2", "llama3", "phi3", "phi3:mini",
                    "mistral", "gemma2", "gemma", "qwen2.5"]


# ── Status helpers ────────────────────────────────────────────────────────────

def is_running() -> bool:
    """Return True if Ollama is reachable."""
    if not REQUESTS_OK:
        return False
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def get_models() -> list[str]:
    """Return list of locally available model names."""
    if not REQUESTS_OK:
        return []
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        data = r.json()
        names = [m["name"] for m in data.get("models", [])]
        # Sort by preferred order first
        preferred = [m for p in PREFERRED_MODELS for m in names if m.startswith(p)]
        rest = [m for m in names if m not in preferred]
        return preferred + rest or names
    except Exception:
        return []


def best_model() -> str | None:
    """Return the best available model, or None."""
    models = get_models()
    return models[0] if models else None


# ── Prompt builder ────────────────────────────────────────────────────────────

def build_prompt(result: dict, habits: list) -> str:
    """Build a coaching prompt from the analysis result."""
    lines = [
        "You are a warm, supportive habit coach. A user has shared their habit tracking data.",
        "Analyze it and give them a short, honest, and actionable personal coaching response.",
        "",
        f"PERIOD: last {result['days_analysed']} days",
        f"OVERALL CONSISTENCY: {result['consistency_score']:.1f}% (Grade {result['grade']})",
        f"TREND: {result['trend']}",
    ]

    best = result.get("best_day")
    worst = result.get("worst_day")
    if best:
        lines.append(f"BEST DAY OF WEEK: {best}")
    if worst:
        lines.append(f"HARDEST DAY: {worst}")

    if habits:
        lines.append("")
        lines.append("INDIVIDUAL HABITS:")
        for h in habits:
            stat = result["habit_stats"].get(h["id"], {})
            rate = int(stat.get("rate", 0) * 100)
            streak = stat.get("current_streak", 0)
            missed = stat.get("missed_days", 0)
            longest = stat.get("longest_streak", 0)
            lines.append(
                f"  • {h['name']}: {rate}% done, "
                f"{streak}-day streak now, best {longest} days, {missed} missed"
            )

    lines += [
        "",
        "Please respond with:",
        "1. A 2-sentence honest overall assessment",
        "2. The ONE most important thing to fix right now (be specific)",
        "3. One genuine strength to keep building on",
        "4. A practical micro-tip for their weakest habit",
        "",
        "Tone: warm, direct, coach-like. NO bullet lists. NO markdown. Under 180 words.",
    ]
    return "\n".join(lines)


# ── Async generation ──────────────────────────────────────────────────────────

def generate_async(
    prompt: str,
    model: str,
    on_token: Callable[[str], None],
    on_done: Callable[[str], None],
    on_error: Callable[[str], None],
) -> None:
    """
    Runs generation in a daemon thread.
    Calls on_token(str) for each streamed token,
    on_done(full_text) when complete,
    on_error(msg) on failure.
    """
    def _run():
        full = ""
        try:
            url = f"{OLLAMA_URL}/api/generate"
            payload = {"model": model, "prompt": prompt, "stream": True}
            with requests.post(url, json=payload, stream=True, timeout=120) as resp:
                if resp.status_code != 200:
                    on_error(f"Ollama returned HTTP {resp.status_code}")
                    return
                for raw in resp.iter_lines():
                    if raw:
                        chunk = json.loads(raw)
                        token = chunk.get("response", "")
                        if token:
                            full += token
                            on_token(token)
                        if chunk.get("done"):
                            break
            on_done(full)
        except requests.exceptions.ConnectionError:
            on_error("Cannot reach Ollama.\nMake sure it is running:  ollama serve")
        except Exception as e:
            on_error(f"Error: {e}")

    threading.Thread(target=_run, daemon=True).start()
