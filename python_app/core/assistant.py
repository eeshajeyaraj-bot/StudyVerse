import json
import os
import urllib.error
import urllib.request


OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"
SYSTEM_PROMPT = (
    "You are StudyVerse AI, a concise and encouraging study assistant. "
    "Give practical, student-friendly advice about learning, revision, planning "
    "and study habits. Prefer clear steps and realistic suggestions. Do not claim "
    "to be a doctor, lawyer or other professional."
)


class AssistantUnavailable(Exception):
    """Raised when the configured AI assistant cannot provide a response."""


def ask_study_assistant(history):
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise AssistantUnavailable(
            "The AI assistant is not configured yet. Add OPENAI_API_KEY to the server environment."
        )

    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *history],
        "temperature": 0.4,
        "max_tokens": 500,
    }
    request = urllib.request.Request(
        OPENAI_CHAT_COMPLETIONS_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        raise AssistantUnavailable(
            "The AI assistant is temporarily unavailable. Please try again in a moment."
        ) from error

    choices = result.get("choices") or []
    reply = choices[0].get("message", {}).get("content", "") if choices else ""
    if not isinstance(reply, str) or not reply.strip():
        raise AssistantUnavailable("The AI service returned an empty response. Please try again.")
    return reply.strip()
