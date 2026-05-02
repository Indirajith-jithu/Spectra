import streamlit as st
import json
from modules.parser import parse_spec
from modules.analyzer import analyze_spec
from modules.dependency import build_dependency_graph, get_dependencies, get_run_order
from modules.generator import generate_test_cases
from modules.runner import run_test_case, run_dependency_chain
from modules.exporter import export_json, export_html
from utils.session import init_session, store_result, get_result
import networkx as nx

st.set_page_config(
    page_title="API AutoTest",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Styles ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Syne:wght@400;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Syne', sans-serif; }
code, pre, .stCode { font-family: 'JetBrains Mono', monospace !important; }

.stApp { background: #0a0a0f; color: #e8e8f0; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0f0f1a;
    border-right: 1px solid #1e1e3a;
}
[data-testid="stSidebar"] .stMarkdown { color: #a0a0c0; }

/* Cards */
.card {
    background: #12121f;
    border: 1px solid #1e1e3a;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
}
.card-accent {
    background: linear-gradient(135deg, #12121f 0%, #1a1040 100%);
    border: 1px solid #3d2b7a;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
}

/* Method badges */
.badge { display:inline-block; padding:2px 10px; border-radius:6px; font-family:'JetBrains Mono'; font-size:12px; font-weight:700; margin-right:8px; }
.badge-GET    { background:#0d3321; color:#34d399; border:1px solid #064e2e; }
.badge-POST   { background:#1a2d00; color:#a3e635; border:1px solid #365314; }
.badge-PUT    { background:#1a2200; color:#fbbf24; border:1px solid #451a03; }
.badge-PATCH  { background:#1a1a00; color:#f59e0b; border:1px solid #451a03; }
.badge-DELETE { background:#2d0a0a; color:#f87171; border:1px solid #7f1d1d; }

/* Status */
.status-pass { color:#34d399; font-weight:700; }
.status-fail { color:#f87171; font-weight:700; }
.status-skip { color:#a0a0c0; font-weight:700; }

/* Endpoint item */
.endpoint-item {
    padding: 10px 14px;
    border-radius: 8px;
    border: 1px solid #1e1e3a;
    margin-bottom: 6px;
    cursor: pointer;
    transition: all 0.2s;
}
.endpoint-item:hover { border-color: #5b4fcf; background: #16163a; }
.endpoint-item.selected { border-color: #7c6cf8; background: #1a1650; }

/* Dep chain */
.dep-item { 
    display:inline-flex; align-items:center; gap:6px;
    background:#1a1040; border:1px solid #3d2b7a; border-radius:8px;
    padding:4px 12px; margin:4px; font-family:'JetBrains Mono'; font-size:12px;
}
.dep-done { background:#0d3321; border-color:#064e2e; }
.dep-pending { background:#2d1a0a; border-color:#7c3d00; }

/* Section headers */
.section-header {
    font-size: 11px; font-weight: 700; letter-spacing: 3px;
    text-transform: uppercase; color: #5b4fcf; margin-bottom: 12px;
    padding-bottom: 6px; border-bottom: 1px solid #1e1e3a;
}

/* Inputs */
.stTextInput input, .stTextArea textarea {
    background: #0f0f1a !important;
    border: 1px solid #1e1e3a !important;
    color: #e8e8f0 !important;
    border-radius: 8px !important;
    font-family: 'JetBrains Mono' !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #5b4fcf !important;
    box-shadow: 0 0 0 2px rgba(91,79,207,0.2) !important;
}

/* Buttons */
.stButton button {
    background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    padding: 8px 20px !important;
    transition: all 0.2s !important;
}
.stButton button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 20px rgba(91,79,207,0.4) !important;
}

/* Tab styling */
.stTabs [data-baseweb="tab-list"] {
    background: #0f0f1a;
    border-radius: 10px;
    padding: 4px;
    gap: 4px;
    border: 1px solid #1e1e3a;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    color: #a0a0c0;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
    color: white !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: #12121f !important;
    border: 1px solid #1e1e3a !important;
    border-radius: 8px !important;
    color: #e8e8f0 !important;
}

/* Metric */
[data-testid="stMetric"] {
    background: #12121f;
    border: 1px solid #1e1e3a;
    border-radius: 10px;
    padding: 12px;
}

/* Scrollbar */
::-webkit-scrollbar { width:6px; height:6px; }
::-webkit-scrollbar-track { background:#0a0a0f; }
::-webkit-scrollbar-thumb { background:#2a2a4a; border-radius:3px; }
::-webkit-scrollbar-thumb:hover { background:#4f46e5; }
</style>
""", unsafe_allow_html=True)

# ── Session init ─────────────────────────────────────────────────────────────
init_session()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚡ API AutoTest")
    st.markdown('<div class="section-header">Configuration</div>', unsafe_allow_html=True)

    api_key = st.text_input("OpenRouter API Key", type="password",
                             value=st.session_state.get("api_key", ""),
                             placeholder="sk-or-v1-...")
    if api_key:
        st.session_state["api_key"] = api_key

    base_url = st.text_input("Base URL", value=st.session_state.get("base_url", ""),
                              placeholder="https://api.example.com")
    if base_url:
        st.session_state["base_url"] = base_url.rstrip("/")

    st.markdown('<div class="section-header" style="margin-top:20px">Auth</div>', unsafe_allow_html=True)
    auth_type = st.selectbox("Auth Type", ["None", "Bearer Token", "API Key Header", "Basic Auth"],
                              index=["None","Bearer Token","API Key Header","Basic Auth"].index(
                                  st.session_state.get("auth_type","None")))
    st.session_state["auth_type"] = auth_type

    if auth_type == "Bearer Token":
        token = st.text_input("Token", type="password", value=st.session_state.get("auth_token",""))
        st.session_state["auth_token"] = token
    elif auth_type == "API Key Header":
        col1, col2 = st.columns(2)
        with col1:
            hdr = st.text_input("Header", value=st.session_state.get("auth_header","X-API-Key"))
            st.session_state["auth_header"] = hdr
        with col2:
            val = st.text_input("Value", type="password", value=st.session_state.get("auth_value",""))
            st.session_state["auth_value"] = val
    elif auth_type == "Basic Auth":
        u = st.text_input("Username", value=st.session_state.get("basic_user",""))
        p = st.text_input("Password", type="password", value=st.session_state.get("basic_pass",""))
        st.session_state["basic_user"] = u
        st.session_state["basic_pass"] = p

    # Spec upload
    st.markdown('<div class="section-header" style="margin-top:20px">Spec</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Upload OpenAPI Spec", type=["json","yaml","yml"])
    if uploaded and st.button("🔍 Analyze Spec", use_container_width=True):
        if not api_key:
            st.error("Add OpenRouter API Key first")
        else:
            with st.spinner("Parsing & analyzing spec..."):
                raw = uploaded.read()
                spec = parse_spec(raw, uploaded.name)
                if spec:
                    st.session_state["spec"] = spec
                    with st.spinner("AI analyzing endpoints..."):
                        analysis = analyze_spec(spec, api_key)
                        st.session_state["analysis"] = analysis
                    with st.spinner("Building dependency graph..."):
                        graph = build_dependency_graph(analysis)
                        st.session_state["graph"] = graph
                    st.session_state["results"] = {}
                    st.session_state["selected_endpoint"] = None
                    st.success(f"✓ {len(analysis['endpoints'])} endpoints loaded")
                else:
                    st.error("Failed to parse spec")

    # Endpoint list
    if st.session_state.get("analysis"):
        st.markdown('<div class="section-header" style="margin-top:20px">Endpoints</div>', unsafe_allow_html=True)
        endpoints = st.session_state["analysis"]["endpoints"]
        method_colors = {"GET":"🟢","POST":"🟡","PUT":"🟠","PATCH":"🟠","DELETE":"🔴"}
        for ep in endpoints:
            key = f"{ep['method']}:{ep['path']}"
            done = key in st.session_state.get("results",{})
            label = f"{'✓ ' if done else ''}{method_colors.get(ep['method'],'⚪')} {ep['method']} {ep['path']}"
            if st.button(label, key=f"ep_{key}", use_container_width=True):
                st.session_state["selected_endpoint"] = key
                st.session_state["test_cases"] = None  # reset

    # Export buttons
    if st.session_state.get("results"):
        st.markdown('<div class="section-header" style="margin-top:20px">Export</div>', unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            json_data = export_json(st.session_state["results"], st.session_state.get("analysis"))
            st.download_button("📄 JSON", json_data, "api_test_results.json", "application/json", use_container_width=True)
        with col2:
            html_data = export_html(st.session_state["results"], st.session_state.get("analysis"))
            st.download_button("🌐 HTML", html_data, "api_test_results.html", "text/html", use_container_width=True)

# ── Main Area ─────────────────────────────────────────────────────────────────
if not st.session_state.get("analysis"):
    # Landing
    st.markdown("""
    <div style="text-align:center; padding:80px 40px;">
        <div style="font-size:64px; margin-bottom:20px;">⚡</div>
        <h1 style="font-size:48px; font-weight:800; background:linear-gradient(135deg,#7c6cf8,#34d399);
                   -webkit-background-clip:text; -webkit-text-fill-color:transparent; margin-bottom:12px;">
            API AutoTest
        </h1>
        <p style="color:#6060a0; font-size:18px; max-width:500px; margin:0 auto 40px;">
            Upload your OpenAPI spec. AI maps dependencies, generates test cases, and runs them automatically.
        </p>
    </div>
    <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:16px; max-width:700px; margin:0 auto;">
        <div class="card" style="text-align:center">
            <div style="font-size:28px">🗺️</div>
            <div style="font-weight:700; margin:8px 0">Dependency Mapping</div>
            <div style="color:#6060a0; font-size:13px">AI infers which endpoints depend on others</div>
        </div>
        <div class="card" style="text-align:center">
            <div style="font-size:28px">🧪</div>
            <div style="font-weight:700; margin:8px 0">Test Generation</div>
            <div style="color:#6060a0; font-size:13px">5+ test cases per endpoint with realistic data</div>
        </div>
        <div class="card" style="text-align:center">
            <div style="font-size:28px">🚀</div>
            <div style="font-weight:700; margin:8px 0">Auto Execution</div>
            <div style="color:#6060a0; font-size:13px">Runs chains, extracts values, validates responses</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown('<p style="text-align:center; color:#3a3a6a; margin-top:40px;">← Upload an OpenAPI spec in the sidebar to begin</p>', unsafe_allow_html=True)
    st.stop()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["🧪 Test Runner", "🗺️ Dependency Graph", "📊 Results Dashboard", "🔑 Session Context"])

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TAB 1 – Test Runner
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab1:
    selected_key = st.session_state.get("selected_endpoint")
    if not selected_key:
        st.markdown('<p style="color:#6060a0; text-align:center; padding:40px">← Select an endpoint from the sidebar</p>', unsafe_allow_html=True)
    else:
        analysis = st.session_state["analysis"]
        endpoints_map = {f"{e['method']}:{e['path']}": e for e in analysis["endpoints"]}
        ep = endpoints_map.get(selected_key)
        if not ep:
            st.error("Endpoint not found")
            st.stop()

        method, path = ep["method"], ep["path"]
        method_class = f"badge-{method}"

        # Header
        st.markdown(f"""
        <div class="card-accent">
            <span class="badge {method_class}">{method}</span>
            <code style="font-size:18px; color:#c4b5fd">{path}</code>
            <p style="color:#8080c0; margin:10px 0 0; font-size:14px">{ep.get('summary','')}</p>
            <p style="color:#6060a0; font-size:13px; margin:6px 0 0">{ep.get('description','')}</p>
        </div>
        """, unsafe_allow_html=True)

        # Dependencies
        graph = st.session_state.get("graph")
        deps = get_dependencies(graph, selected_key) if graph else []
        run_order = get_run_order(graph, selected_key) if graph else []
        results = st.session_state.get("results", {})

        if deps:
            st.markdown('<div class="section-header">Dependencies</div>', unsafe_allow_html=True)
            dep_html = ""
            for dep_key in deps:
                done = dep_key in results
                cls = "dep-done" if done else "dep-pending"
                icon = "✓" if done else "○"
                dep_ep = endpoints_map.get(dep_key, {})
                dep_html += f'<span class="dep-item {cls}">{icon} {dep_key}</span>'
            st.markdown(f'<div>{dep_html}</div>', unsafe_allow_html=True)
            st.markdown("")

            unmet = [d for d in deps if d not in results]
            if unmet:
                st.warning(f"⚠️ {len(unmet)} dependencies not yet run: {', '.join(unmet)}")
                if st.button("🔗 Auto-Run Dependency Chain", type="primary"):
                    if not st.session_state.get("base_url"):
                        st.error("Set Base URL in sidebar first")
                    else:
                        chain = [k for k in run_order if k != selected_key]
                        progress = st.progress(0)
                        for i, dep_key in enumerate(chain):
                            if dep_key in results:
                                continue
                            dep_ep_data = endpoints_map.get(dep_key)
                            if not dep_ep_data:
                                continue
                            with st.spinner(f"Running {dep_key}..."):
                                dep_cases = generate_test_cases(dep_ep_data, st.session_state.get("analysis"), st.session_state.get("api_key"), st.session_state.get("context",{}), count=1)
                                if dep_cases:
                                    r = run_test_case(dep_ep_data, dep_cases[0], st.session_state)
                                    store_result(dep_key, r)
                            progress.progress((i+1)/len(chain))
                        st.success("✓ Dependency chain complete")
                        st.rerun()

        # Generate test cases
        st.markdown('<div class="section-header" style="margin-top:20px">Test Cases</div>', unsafe_allow_html=True)
        col_gen, col_run_all = st.columns([1, 1])
        with col_gen:
            if st.button("🤖 Generate Test Cases", use_container_width=True):
                if not st.session_state.get("api_key"):
                    st.error("Add OpenRouter API Key")
                else:
                    with st.spinner("AI generating test cases..."):
                        cases = generate_test_cases(
                            ep, analysis,
                            st.session_state["api_key"],
                            st.session_state.get("context", {}),
                            count=5
                        )
                        st.session_state["test_cases"] = cases

        test_cases = st.session_state.get("test_cases")
        if test_cases:
            with col_run_all:
                if st.button("▶ Run All Cases", type="primary", use_container_width=True):
                    if not st.session_state.get("base_url"):
                        st.error("Set Base URL in sidebar")
                    else:
                        all_results = []
                        prog = st.progress(0)
                        for i, case in enumerate(test_cases):
                            r = run_test_case(ep, case, st.session_state)
                            all_results.append(r)
                            prog.progress((i+1)/len(test_cases))
                        store_result(selected_key, all_results)
                        st.rerun()

            for i, case in enumerate(test_cases):
                with st.expander(f"Case {i+1}: {case.get('name','Test Case')} — {case.get('type','').upper()}", expanded=(i==0)):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown("**Description**")
                        st.caption(case.get("description",""))
                        if case.get("path_params"):
                            st.markdown("**Path Params**")
                            case["path_params"] = st.text_area("", json.dumps(case["path_params"], indent=2),
                                                                key=f"pp_{i}", height=80)
                        if case.get("query_params"):
                            st.markdown("**Query Params**")
                            case["query_params"] = st.text_area("", json.dumps(case["query_params"], indent=2),
                                                                  key=f"qp_{i}", height=80)
                    with c2:
                        if case.get("body"):
                            st.markdown("**Request Body**")
                            edited = st.text_area("", json.dumps(case["body"], indent=2),
                                                   key=f"body_{i}", height=150)
                            try:
                                case["body"] = json.loads(edited)
                            except:
                                pass
                        st.markdown(f"**Expected Status:** `{case.get('expected_status',200)}`")

                    col_run, col_space = st.columns([1,3])
                    with col_run:
                        if st.button(f"▶ Run", key=f"run_{i}"):
                            if not st.session_state.get("base_url"):
                                st.error("Set Base URL")
                            else:
                                with st.spinner("Running..."):
                                    r = run_test_case(ep, case, st.session_state)
                                    store_result(selected_key, r)

                                # Show inline result
                                status_code = r.get("status_code")
                                expected = case.get("expected_status", 200)
                                passed = status_code == expected
                                if passed:
                                    st.success(f"✓ PASS — {status_code}")
                                else:
                                    st.error(f"✗ FAIL — Got {status_code}, expected {expected}")
                                with st.expander("Response"):
                                    st.json(r.get("response_body", {}))
                                if r.get("extracted"):
                                    st.info(f"📦 Extracted to context: {list(r['extracted'].keys())}")

        # Previous results for this endpoint
        ep_results = results.get(selected_key)
        if ep_results:
            st.markdown('<div class="section-header" style="margin-top:24px">Previous Run Results</div>', unsafe_allow_html=True)
            if not isinstance(ep_results, list):
                ep_results = [ep_results]
            passed = sum(1 for r in ep_results if r.get("passed"))
            failed = len(ep_results) - passed
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Runs", len(ep_results))
            m2.metric("Passed", passed)
            m3.metric("Failed", failed)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TAB 2 – Dependency Graph
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab2:
    graph = st.session_state.get("graph")
    analysis = st.session_state.get("analysis")
    if not graph or not analysis:
        st.info("Upload and analyze a spec first")
    else:
        endpoints = analysis["endpoints"]
        results = st.session_state.get("results", {})

        st.markdown(f"**{graph.number_of_nodes()} endpoints · {graph.number_of_edges()} dependencies**")

        # Show adjacency table
        st.markdown('<div class="section-header">Dependency Map</div>', unsafe_allow_html=True)
        rows = []
        for ep in endpoints:
            key = f"{ep['method']}:{ep['path']}"
            deps = list(graph.predecessors(key))
            status = "✓ Done" if key in results else "○ Pending"
            rows.append({
                "Endpoint": f"{ep['method']} {ep['path']}",
                "Summary": ep.get("summary",""),
                "Depends On": ", ".join(deps) if deps else "—",
                "Status": status
            })
        st.table(rows)

        # Execution order
        try:
            order = list(nx.topological_sort(graph))
            st.markdown('<div class="section-header" style="margin-top:20px">Suggested Execution Order</div>', unsafe_allow_html=True)
            for i, key in enumerate(order):
                done = key in results
                icon = "✓" if done else str(i+1)
                color = "#34d399" if done else "#7c6cf8"
                st.markdown(f'<div style="display:flex;align-items:center;gap:10px;padding:8px;margin-bottom:4px;background:#12121f;border-radius:8px;border:1px solid #1e1e3a">'
                            f'<span style="color:{color};font-family:JetBrains Mono;font-weight:700;width:24px">{icon}</span>'
                            f'<code style="color:#c4b5fd">{key}</code>'
                            f'</div>', unsafe_allow_html=True)
        except nx.NetworkXUnfeasible:
            st.warning("Circular dependency detected — check spec")

        # AI insights
        st.markdown('<div class="section-header" style="margin-top:20px">AI Dependency Insights</div>', unsafe_allow_html=True)
        for ep in endpoints:
            key = f"{ep['method']}:{ep['path']}"
            if ep.get("ai_dependency_reason"):
                st.markdown(f'<div class="card"><code style="color:#c4b5fd">{key}</code><br>'
                            f'<span style="color:#8080c0; font-size:13px">{ep["ai_dependency_reason"]}</span></div>',
                            unsafe_allow_html=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TAB 3 – Results Dashboard
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab3:
    results = st.session_state.get("results", {})
    if not results:
        st.info("No tests run yet. Go to Test Runner and run some tests.")
    else:
        all_runs = []
        for key, val in results.items():
            if isinstance(val, list):
                for r in val:
                    all_runs.append({**r, "endpoint": key})
            elif isinstance(val, dict):
                all_runs.append({**val, "endpoint": key})

        total = len(all_runs)
        passed = sum(1 for r in all_runs if r.get("passed"))
        failed = total - passed
        pass_rate = int(passed/total*100) if total else 0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total", total)
        m2.metric("✓ Passed", passed)
        m3.metric("✗ Failed", failed)
        m4.metric("Pass Rate", f"{pass_rate}%")

        st.markdown('<div class="section-header" style="margin-top:20px">All Results</div>', unsafe_allow_html=True)
        for r in all_runs:
            status = "✓ PASS" if r.get("passed") else "✗ FAIL"
            color = "#34d399" if r.get("passed") else "#f87171"
            with st.expander(f"{status} · {r.get('endpoint','')} · {r.get('test_name','')} · {r.get('status_code','')}"):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(f"**Status Code:** `{r.get('status_code','—')}`")
                    st.markdown(f"**Duration:** `{r.get('duration_ms','—')}ms`")
                    st.markdown(f"**Expected:** `{r.get('expected_status','—')}`")
                    if r.get("error"):
                        st.error(r["error"])
                with c2:
                    if r.get("response_body"):
                        st.markdown("**Response:**")
                        st.json(r["response_body"])
                if r.get("extracted"):
                    st.success(f"Extracted values: {r['extracted']}")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TAB 4 – Session Context
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab4:
    st.markdown('<div class="section-header">Extracted Values (Session Context)</div>', unsafe_allow_html=True)
    ctx = st.session_state.get("context", {})
    if not ctx:
        st.info("No values extracted yet. Run tests with response extraction to populate this.")
    else:
        for k, v in ctx.items():
            st.markdown(f"""
            <div class="card" style="display:flex;justify-content:space-between;align-items:center">
                <code style="color:#c4b5fd">{k}</code>
                <code style="color:#34d399">{v}</code>
            </div>
            """, unsafe_allow_html=True)

    st.markdown('<div class="section-header" style="margin-top:20px">Manual Context Injection</div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns([2,3,1])
    with col1:
        new_key = st.text_input("Key", placeholder="userId")
    with col2:
        new_val = st.text_input("Value", placeholder="abc123")
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Add"):
            if new_key and new_val:
                if "context" not in st.session_state:
                    st.session_state["context"] = {}
                st.session_state["context"][new_key] = new_val
                st.rerun()

    if ctx and st.button("🗑️ Clear Context"):
        st.session_state["context"] = {}
        st.rerun()