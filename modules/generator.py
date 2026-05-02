import json
import requests

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
MODEL = "openai/gpt-oss-120b:free" #"google/gemini-flash-1.5"


def _call_ai(api_key: str, messages: list, max_tokens: int = 3000) -> str:
    response = requests.post(
        f"{OPENROUTER_BASE}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://api-autotest.local",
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


def generate_test_cases(
    endpoint: dict,
    analysis: dict,
    api_key: str,
    context: dict,
    count: int = 5,
) -> list[dict]:
    """
    Generate test cases for a given endpoint using AI.
    Uses session context for realistic values (e.g., extracted IDs, tokens).
    """
    method = endpoint["method"]
    path = endpoint["path"]
    params = endpoint.get("parameters", [])
    body_schema = endpoint.get("body_schema")
    responses = endpoint.get("responses", {})
    extract_fields = endpoint.get("extract_fields", [])

    # Summarize other endpoints for context
    all_endpoints = [f"{e['method']} {e['path']}" for e in analysis.get("endpoints", [])
                     if f"{e['method']}:{e['path']}" != f"{method}:{path}"]

    # Format available context values
    context_str = json.dumps(context) if context else "{}"

    prompt = f"""You are an expert API tester. Generate exactly {count} test cases for this endpoint:

METHOD: {method}
PATH: {path}
SUMMARY: {endpoint.get('summary', '')}
DESCRIPTION: {endpoint.get('description', '')}

PARAMETERS:
{json.dumps(params, indent=2)}

REQUEST BODY SCHEMA:
{json.dumps(body_schema, indent=2) if body_schema else 'None'}

POSSIBLE RESPONSES:
{json.dumps(responses, indent=2)}

SESSION CONTEXT (values extracted from previously run endpoints, use these where relevant):
{context_str}

OTHER ENDPOINTS IN API (for reference):
{chr(10).join(all_endpoints[:20])}

Generate {count} diverse test cases including:
1. Happy path (valid data, expect success 2xx)
2. Missing required field (expect 400/422)
3. Invalid data type or format (expect 400/422)
4. Boundary/edge case (empty string, 0, max length)
5. Unauthorized (no auth, expect 401)
- Add more happy path cases if count > 5

For path params, use values from SESSION CONTEXT when available (e.g., if context has "userId", use it for {{userId}} in path).

Respond ONLY with a JSON array. Each test case:
{{
  "name": "Happy path - create user",
  "type": "happy_path",
  "description": "Creates a valid user with all required fields",
  "path_params": {{"userId": "123"}},
  "query_params": {{"page": 1}},
  "body": {{"name": "John Doe", "email": "john@example.com"}},
  "headers": {{}},
  "expected_status": 201,
  "expected_fields": ["id", "name"],
  "extract_fields": {extract_fields}
}}

Return ONLY the JSON array, no markdown fences, no extra text."""

    try:
        raw = _call_ai(api_key, [{"role": "user", "content": prompt}], max_tokens=4000)
        raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        cases = json.loads(raw)
        if not isinstance(cases, list):
            return []
        # Normalize
        for case in cases:
            if "path_params" not in case or not isinstance(case["path_params"], dict):
                case["path_params"] = {}
            if "query_params" not in case or not isinstance(case["query_params"], dict):
                case["query_params"] = {}
            if "body" not in case:
                case["body"] = None
            if "headers" not in case or not isinstance(case["headers"], dict):
                case["headers"] = {}
            if "expected_status" not in case:
                case["expected_status"] = 200
            if "expected_fields" not in case:
                case["expected_fields"] = []
            if "extract_fields" not in case:
                case["extract_fields"] = extract_fields
        return cases
    except Exception as e:
        print(f"Test case generation error: {e}")
        return _fallback_test_cases(endpoint)


def _fallback_test_cases(endpoint: dict) -> list[dict]:
    """Generate basic fallback test cases without AI."""
    method = endpoint["method"]
    return [
        {
            "name": "Basic request",
            "type": "happy_path",
            "description": f"Basic {method} request",
            "path_params": {},
            "query_params": {},
            "body": None,
            "headers": {},
            "expected_status": 200,
            "expected_fields": [],
            "extract_fields": [],
        }
    ]
