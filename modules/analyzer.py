import json
import requests
from modules.parser import extract_endpoints

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
MODEL = "openai/gpt-oss-120b:free" #"google/gemini-flash-1.5"


def _call_ai(api_key: str, messages: list, max_tokens: int = 2000) -> str:
    """Call OpenRouter with Gemini Flash."""
    response = requests.post(
        f"{OPENROUTER_BASE}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": MODEL,
            "max_tokens": max_tokens,
            "messages": messages,
        },
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def analyze_spec(spec: dict, api_key: str) -> dict:
    """
    Analyze an OpenAPI spec:
    - Extract all endpoints
    - For each, get AI to infer dependencies + key fields to extract
    """
    endpoints = extract_endpoints(spec)
    info = spec.get("info", {})

    # Build a compact spec summary for AI
    endpoint_summaries = []
    for ep in endpoints:
        params_summary = [f"{p.get('in','?')}: {p.get('name','?')}" for p in ep["parameters"][:5]]
        endpoint_summaries.append(
            f"- {ep['method']} {ep['path']}: {ep.get('summary','')} | params: {params_summary}"
        )

    spec_text = "\n".join(endpoint_summaries)

    # AI: analyze dependencies for ALL endpoints at once
    prompt = f"""You are an API testing expert. Analyze this OpenAPI spec:
API: {info.get('title','')} v{info.get('version','')}

Endpoints:
{spec_text}

For EACH endpoint, determine:
1. Which other endpoints MUST be called first (dependencies) - both schema-based (uses IDs from other endpoints) and logical (auth before data endpoints)
2. What fields should be extracted from the response to be used by dependent endpoints (e.g., id, token, userId)
3. A brief reason for each dependency

Respond ONLY with a JSON array. Each item:
{{
  "method": "POST",
  "path": "/users",
  "depends_on": ["POST:/auth/login"],
  "extract_fields": ["id", "token"],
  "ai_dependency_reason": "Needs auth token from login"
}}

Return ONLY the JSON array, no markdown fences."""

    try:
        raw = _call_ai(api_key, [{"role": "user", "content": prompt}], max_tokens=3000)
        # Strip possible fences
        raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        ai_deps = json.loads(raw)
        if not isinstance(ai_deps, list):
            ai_deps = []
    except Exception as e:
        print(f"AI analysis error: {e}")
        ai_deps = []

    # Merge AI analysis back into endpoints
    ai_map = {}
    for item in ai_deps:
        key = f"{item.get('method','')}:{item.get('path','')}"
        ai_map[key] = item

    for ep in endpoints:
        key = f"{ep['method']}:{ep['path']}"
        ai_info = ai_map.get(key, {})
        ep["depends_on"] = ai_info.get("depends_on", [])
        ep["extract_fields"] = ai_info.get("extract_fields", [])
        ep["ai_dependency_reason"] = ai_info.get("ai_dependency_reason", "")

    return {
        "title": info.get("title", "API"),
        "version": info.get("version", ""),
        "description": info.get("description", ""),
        "endpoints": endpoints,
        "servers": spec.get("servers", []),
    }
