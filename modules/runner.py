import httpx
import time
import json
import re
import streamlit as st
from typing import Any


def _build_auth_headers(session_state: dict) -> dict:
    """Build auth headers from session config."""
    auth_type = session_state.get("auth_type", "None")
    headers = {}

    if auth_type == "Bearer Token":
        token = session_state.get("auth_token", "")
        if token:
            headers["Authorization"] = f"Bearer {token}"

    elif auth_type == "API Key Header":
        header_name = session_state.get("auth_header", "X-API-Key")
        header_val = session_state.get("auth_value", "")
        if header_name and header_val:
            headers[header_name] = header_val

    elif auth_type == "Basic Auth":
        import base64
        user = session_state.get("basic_user", "")
        password = session_state.get("basic_pass", "")
        if user and password:
            creds = base64.b64encode(f"{user}:{password}".encode()).decode()
            headers["Authorization"] = f"Basic {creds}"

    return headers


def _resolve_path(path: str, path_params: dict, context: dict) -> str:
    """Replace {param} in path with values from path_params or context."""
    merged = {**context, **path_params}
    def replacer(match):
        key = match.group(1)
        return str(merged.get(key, match.group(0)))
    return re.sub(r"\{(\w+)\}", replacer, path)


def _extract_values(response_body: Any, fields: list[str], context: dict) -> dict:
    """Extract specified field values from response body and merge into context."""
    extracted = {}
    if not isinstance(response_body, dict) or not fields:
        return extracted

    def _deep_find(obj, key):
        if isinstance(obj, dict):
            if key in obj:
                return obj[key]
            for v in obj.values():
                result = _deep_find(v, key)
                if result is not None:
                    return result
        elif isinstance(obj, list):
            for item in obj:
                result = _deep_find(item, key)
                if result is not None:
                    return result
        return None

    for field in fields:
        val = _deep_find(response_body, field)
        if val is not None:
            extracted[field] = str(val)

    return extracted


def run_test_case(endpoint: dict, test_case: dict, session_state: dict) -> dict:
    """
    Execute a single test case against the real API.
    Returns result dict with status, response, pass/fail, extracted values.
    """
    base_url = session_state.get("base_url", "").rstrip("/")
    context = session_state.get("context", {})

    method = endpoint["method"].upper()
    path = endpoint["path"]

    # Resolve path params
    path_params = test_case.get("path_params", {})
    if isinstance(path_params, str):
        try:
            path_params = json.loads(path_params)
        except:
            path_params = {}

    resolved_path = _resolve_path(path, path_params, context)
    url = f"{base_url}{resolved_path}"

    # Query params
    query_params = test_case.get("query_params", {})
    if isinstance(query_params, str):
        try:
            query_params = json.loads(query_params)
        except:
            query_params = {}

    # Body
    body = test_case.get("body")
    if isinstance(body, str):
        try:
            body = json.loads(body)
        except:
            body = None

    # Headers: base auth + case-specific
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    headers.update(_build_auth_headers(session_state))
    case_headers = test_case.get("headers", {})
    if isinstance(case_headers, dict):
        headers.update(case_headers)

    # --- Skip auth for "unauthorized" test cases ---
    if test_case.get("type") in ["unauthorized", "no_auth"]:
        headers.pop("Authorization", None)

    expected_status = test_case.get("expected_status", 200)
    extract_fields = test_case.get("extract_fields", [])

    start = time.time()
    result = {
        "test_name": test_case.get("name", "Test"),
        "type": test_case.get("type", ""),
        "method": method,
        "path": resolved_path,
        "url": url,
        "request_body": body,
        "query_params": query_params,
        "expected_status": expected_status,
        "status_code": None,
        "response_body": None,
        "passed": False,
        "error": None,
        "duration_ms": 0,
        "extracted": {},
    }

    try:
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            resp = client.request(
                method=method,
                url=url,
                params=query_params if query_params else None,
                json=body if body and method in ["POST", "PUT", "PATCH"] else None,
                headers=headers,
            )

        elapsed = int((time.time() - start) * 1000)
        result["status_code"] = resp.status_code
        result["duration_ms"] = elapsed

        # Parse response
        try:
            response_body = resp.json()
        except:
            response_body = {"raw": resp.text[:2000]}

        result["response_body"] = response_body

        # Pass/fail
        result["passed"] = resp.status_code == expected_status

        # Extract values
        if result["passed"] and extract_fields:
            extracted = _extract_values(response_body, extract_fields, context)
            result["extracted"] = extracted
            # Merge into session context
            if extracted:
                if "context" not in st.session_state:
                    st.session_state["context"] = {}
                st.session_state["context"].update(extracted)

    except httpx.ConnectError as e:
        result["error"] = f"Connection failed: {e}"
        result["passed"] = False
    except httpx.TimeoutException:
        result["error"] = "Request timed out (30s)"
        result["passed"] = False
    except Exception as e:
        result["error"] = str(e)
        result["passed"] = False

    return result


def run_dependency_chain(endpoints_map: dict, chain: list[str], session_state: dict,
                          generator_fn, analysis: dict, api_key: str) -> dict[str, Any]:
    """Run a full dependency chain in order. Returns {key: result}"""
    chain_results = {}
    for key in chain:
        ep = endpoints_map.get(key)
        if not ep:
            continue
        context = session_state.get("context", {})
        cases = generator_fn(ep, analysis, api_key, context, count=1)
        if cases:
            r = run_test_case(ep, cases[0], session_state)
            chain_results[key] = r
    return chain_results
