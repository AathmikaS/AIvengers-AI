import streamlit as st

from frontend.ui import api_client, fetch_roles, request_result, student_access_control

st.set_page_config(page_title="Skill-Gap Analysis | CareerPath AI", layout="wide")
student_access_control()
st.title("Skill-Gap Analysis")
st.write("Compare a student's stored skills and experience with one career's requirements.")
student_id = st.number_input("Student ID", min_value=1, step=1, value=int(st.session_state.get("student_id", 1)))
roles = fetch_roles()
if roles:
    role = st.selectbox("Career role", roles, format_func=lambda item: item["title"], key="gap_role")
    if st.button("Analyze skill gaps", type="primary"):
        profile = request_result(lambda: api_client().get(f"/students/{int(student_id)}"), loading="Loading profile…")
        if profile:
            payload = {"career_id": role["career_id"], "student_profile": {"skills": profile.get("skills", []), "experience": profile.get("experience", [])}}
            result = request_result(lambda: api_client().post("/skill-gaps/analyze", json=payload), loading="Comparing career requirements…")
            if result is not None:
                st.json(result)
