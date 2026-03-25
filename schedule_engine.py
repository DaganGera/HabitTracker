# schedule_engine.py — AI-powered schedule generation via OpenRouter
from __future__ import annotations
import json
import threading
from typing import Callable

try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_API_KEY = ""  # Set your key in Settings → AI Schedule (OpenRouter)

MODELS = [
    "anthropic/claude-3-haiku",
    "openai/gpt-4o-mini",
    "google/gemini-flash-1.5-8b",
    "meta-llama/llama-3.2-3b-instruct:free",
]


def build_schedule_prompt(goals_text: str) -> str:
    return f"""You are a professional productivity coach and schedule planner.
The user has provided their goals below. Create a detailed, realistic daily/weekly schedule that:
1. Allocates specific time blocks for each goal
2. Respects natural energy levels (deep work in the morning, lighter tasks in afternoon)
3. Includes short breaks and meals
4. Groups related tasks together efficiently
5. Respects any timestamps the user mentioned — if none given, pick sensible defaults

USER GOALS:
{goals_text}

Respond with a clean, well-structured schedule:
- Use clear time blocks, e.g.  6:00 AM – 7:00 AM · Morning run
- Group by day if weekly, by time if daily
- Add a one-line "Why" note after each block explaining the placement
- End with 3 personalised tips for sticking to this schedule
- Be specific and actionable, not generic
- Keep it under 450 words"""


def generate_schedule(
    goals_text: str,
    api_key: str,
    model: str = MODELS[0],
    on_token: Callable[[str], None] | None = None,
    on_done: Callable[[str], None] | None = None,
    on_error: Callable[[str], None] | None = None,
) -> None:
    """Generate schedule asynchronously via OpenRouter (streaming SSE)."""

    def _run():
        full = ""
        try:
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://habittracker.local",
                "X-Title": "HabitTracker Schedule",
            }
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": build_schedule_prompt(goals_text)}],
                "stream": True,
                "max_tokens": 700,
            }
            with requests.post(
                OPENROUTER_URL, headers=headers, json=payload,
                stream=True, timeout=60
            ) as resp:
                if resp.status_code != 200:
                    err_text = resp.text[:200]
                    if on_error:
                        on_error(f"API error {resp.status_code}: {err_text}")
                    return
                for raw in resp.iter_lines():
                    if raw and raw.startswith(b"data: "):
                        chunk_str = raw[6:].decode("utf-8")
                        if chunk_str.strip() == "[DONE]":
                            break
                        try:
                            chunk = json.loads(chunk_str)
                            delta = chunk["choices"][0]["delta"]
                            token = delta.get("content", "")
                            if token:
                                full += token
                                if on_token:
                                    on_token(token)
                        except Exception:
                            pass
            if on_done:
                on_done(full)
        except Exception as e:
            if "ConnectionError" in type(e).__name__:
                if on_error:
                    on_error("No internet connection. Check your network and try again.")
            else:
                if on_error:
                    on_error(f"Error: {e}")

    threading.Thread(target=_run, daemon=True).start()
