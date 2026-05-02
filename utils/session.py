import streamlit as st


def init_session():
    """Initialize all session state keys with defaults."""
    defaults = {
        "api_key": "",
        "base_url": "",
        "auth_type": "None",
        "auth_token": "",
        "auth_header": "X-API-Key",
        "auth_value": "",
        "basic_user": "",
        "basic_pass": "",
        "spec": None,
        "analysis": None,
        "graph": None,
        "selected_endpoint": None,
        "test_cases": None,
        "results": {},
        "context": {},  # extracted values from run endpoints
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def store_result(endpoint_key: str, result):
    """Store a result (or list of results) for an endpoint."""
    if "results" not in st.session_state:
        st.session_state["results"] = {}

    existing = st.session_state["results"].get(endpoint_key, [])
    if not isinstance(existing, list):
        existing = [existing]

    if isinstance(result, list):
        existing.extend(result)
    else:
        existing.append(result)

    st.session_state["results"][endpoint_key] = existing


def get_result(endpoint_key: str):
    """Get stored results for an endpoint."""
    return st.session_state.get("results", {}).get(endpoint_key)


def update_context(new_values: dict):
    """Merge new extracted values into session context."""
    if "context" not in st.session_state:
        st.session_state["context"] = {}
    st.session_state["context"].update(new_values)


def clear_results():
    st.session_state["results"] = {}


def clear_context():
    st.session_state["context"] = {}
