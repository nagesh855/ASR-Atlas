from base64 import b64encode

import httpx

from app.config import get_settings


def gemini_compare(
    previous_content: bytes,
    current_content: bytes,
    *,
    previous_mime: str,
    current_mime: str,
) -> dict:
    settings = get_settings()
    if not settings.gemini_approved or not settings.gemini_api_key:
        raise RuntimeError("Gemini Vision is not approved/configured")
    prompt = (
        "Compare these two official inspection images. Return JSON with exactly one "
        "category: visible_progress, no_visible_change, possible_damage, cannot_compare. "
        "Also return explanation. Do not invent percentages. Do not certify work quantity, "
        "bill amount, payment, completion or contractor misconduct."
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": previous_mime,
                            "data": b64encode(previous_content).decode("ascii"),
                        }
                    },
                    {
                        "inline_data": {
                            "mime_type": current_mime,
                            "data": b64encode(current_content).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    url = f"{settings.gemini_endpoint}/{settings.gemini_model}:generateContent"
    response = httpx.post(
        url,
        params={"key": settings.gemini_api_key},
        json=payload,
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    import json
    parsed = json.loads(text)
    category = parsed.get("category")
    if category not in {
        "visible_progress",
        "no_visible_change",
        "possible_damage",
        "cannot_compare",
    }:
        return {"category": "cannot_compare", "explanation": "Invalid Gemini category"}
    return {
        "category": category,
        "explanation": str(parsed.get("explanation", "")),
    }
