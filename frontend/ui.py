"""Shared rendering helpers used by the Streamlit pages."""

from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClient, APIError


@st.cache_resource
def api_client() -> APIClient:
    return APIClient()


def request_result(operation, *, loading: str = "Contacting the backend…"):
    try:
        with st.spinner(loading):
            return operation()
    except APIError as exc:
        st.error(str(exc))
    except Exception as exc:  # Keep UI failures readable; never show tracebacks or secrets.
        st.error(f"The request could not be completed ({type(exc).__name__}). Check the input and try again.")
    return None


def show_json_result(result, *, title: str = "Result") -> None:
    if result is not None:
        st.subheader(title)
        st.json(result)


def fetch_roles() -> list[dict]:
    result = request_result(lambda: api_client().get("/interviews/roles"))
    return result or []
