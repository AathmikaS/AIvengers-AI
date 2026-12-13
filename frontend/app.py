"""CareerPath AI Streamlit dashboard entry point."""

import streamlit as st

from frontend.ui import api_client, request_result, student_access_control


st.set_page_config(page_title="AIvengers-AI", page_icon="🎓", layout="wide")
student_access_control()
st.title("CareerPath AI")
st.caption("A practical workspace for student profiles, careers, learning, and interview preparation.")

st.header("Dashboard")
st.write("Start by creating a student profile, then import a resume or open any tool from the page menu.")
left, right = st.columns(2)
with left:
    if st.button("Check backend connection", type="primary"):
        result = request_result(lambda: api_client().get("/health"), loading="Checking backend…")
        if result is not None:
            st.success("Backend is reachable.")
            st.json(result)
with right:
    student_id = st.number_input("Student ID", min_value=1, step=1, value=1, key="dashboard_student_id")
    if st.button("Load student journey"):
        result = request_result(lambda: api_client().get(f"/students/{int(student_id)}/journey"))
        if result is not None:
            st.session_state["journey"] = result
if st.session_state.get("journey"):
    st.subheader("Journey overview")
    st.json(st.session_state["journey"])
st.info("Use the page navigation menu to open Student Profile, Resume Analyzer, Career Recommendations, Skill-Gap Analysis, Learning Roadmap, Performance Prediction, Admission Assistant, or Interview Practice.")
