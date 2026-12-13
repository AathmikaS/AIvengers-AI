"""Shared rendering helpers used by the Streamlit pages."""

from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClient, APIError


def api_client() -> APIClient:
    # Keep bearer credentials isolated per Streamlit browser session. A globally
    # cached APIClient would share its mutable Authorization header across users.
    client = st.session_state.get("careerpath_api_client")
    if client is None:
        client = APIClient()
        st.session_state["careerpath_api_client"] = client
    client.set_access_token(st.session_state.get("student_access_token"))
    return client


def student_access_control() -> None:
    """Collect the per-student owner token in the current Streamlit session."""
    pending = st.session_state.pop("pending_student_access_token", None)
    if pending:
        st.session_state["student_access_token_input"] = pending
        st.session_state["student_access_token"] = pending
    token = st.sidebar.text_input(
        "Student access token",
        type="password",
        key="student_access_token_input",
        help="Created with a new profile. Paste it here in a later session to access that profile.",
    )
    if token:
        st.session_state["student_access_token"] = token
    api_client().set_access_token(st.session_state.get("student_access_token"))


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
