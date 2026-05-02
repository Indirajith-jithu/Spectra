import json
import yaml
import streamlit as st
from typing import Optional


def parse_spec(raw: bytes, filename: str) -> Optional[dict]:
    """Parse OpenAPI YAML or JSON spec into a dict."""
    try:
        if filename.endswith(".json"):
            spec = json.loads(raw.decode("utf-8"))
        else:
            spec = yaml.safe_load(raw.decode("utf-8"))

        # Basic validation
        if not isinstance(spec, dict):
            st.error("Spec must be a JSON/YAML object")
            return None
        if "paths" not in spec:
            st.error("No 'paths' found in spec")
            return None

        return spec
    except json.JSONDecodeError as e:
        st.error(f"JSON parse error: {e}")
        return None
    except yaml.YAMLError as e:
        st.error(f"YAML parse error: {e}")
        return None
    except Exception as e:
        st.error(f"Parse error: {e}")
        return None


def extract_endpoints(spec: dict) -> list[dict]:
    """Extract flat list of endpoints from OpenAPI paths."""
    endpoints = []
    paths = spec.get("paths", {})
    components = spec.get("components", {})

    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method in ["get", "post", "put", "patch", "delete", "head", "options"]:
            if method not in path_item:
                continue
            op = path_item[method]
            if not isinstance(op, dict):
                continue

            # Parameters – merge path-level + operation-level
            all_params = []
            for p in path_item.get("parameters", []):
                all_params.append(_resolve_ref(p, components))
            for p in op.get("parameters", []):
                all_params.append(_resolve_ref(p, components))

            # Request body
            body_schema = None
            if "requestBody" in op:
                rb = _resolve_ref(op["requestBody"], components)
                content = rb.get("content", {})
                for media_type in ["application/json", "application/x-www-form-urlencoded", "*/*"]:
                    if media_type in content:
                        body_schema = content[media_type].get("schema")
                        body_schema = _resolve_ref(body_schema, components) if body_schema else None
                        break

            # Responses
            responses = {}
            for status, resp in op.get("responses", {}).items():
                resp = _resolve_ref(resp, components)
                resp_schema = None
                resp_content = resp.get("content", {})
                for media_type in ["application/json", "*/*"]:
                    if media_type in resp_content:
                        resp_schema = resp_content[media_type].get("schema")
                        resp_schema = _resolve_ref(resp_schema, components) if resp_schema else None
                        break
                responses[str(status)] = {
                    "description": resp.get("description", ""),
                    "schema": resp_schema
                }

            # Tags
            tags = op.get("tags", [])

            endpoints.append({
                "method": method.upper(),
                "path": path,
                "summary": op.get("summary", ""),
                "description": op.get("description", ""),
                "operation_id": op.get("operationId", ""),
                "tags": tags,
                "parameters": all_params,
                "body_schema": body_schema,
                "responses": responses,
                "security": op.get("security", spec.get("security", [])),
            })

    return endpoints


def _resolve_ref(obj: dict, components: dict) -> dict:
    """Resolve $ref in schema objects one level deep."""
    if not isinstance(obj, dict):
        return obj or {}
    if "$ref" in obj:
        ref = obj["$ref"]
        # e.g. #/components/schemas/User
        parts = ref.lstrip("#/").split("/")
        resolved = components
        for part in parts[1:]:  # skip 'components'
            resolved = resolved.get(part, {})
        return resolved if isinstance(resolved, dict) else {}
    return obj
