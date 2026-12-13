import streamlit as st

from frontend.ui import api_client, fetch_roles, request_result, student_access_control

st.set_page_config(page_title="Learning Roadmap | CareerPath AI", layout="wide")
student_access_control()
st.title("Learning Roadmap")
st.write("Generate a skill roadmap from the stored profile and selected career.")
student_id = st.number_input("Student ID", min_value=1, step=1, value=int(st.session_state.get("student_id", 1)))
hours = st.number_input("Available study hours per week", min_value=1, max_value=168, value=6)
roles = fetch_roles()
if roles:
    role = st.selectbox("Target career", roles, format_func=lambda item: item["title"], key="roadmap_role")
    if st.button("Generate roadmap", type="primary"):
        profile = request_result(lambda: api_client().get(f"/students/{int(student_id)}"), loading="Loading profile…")
        if profile:
            fields = ("skills", "experience", "education_level", "interests")
            student_profile = {key: profile.get(key, "" if key == "education_level" else []) for key in fields}
            payload = {"career_id": role["career_id"], "available_hours_per_week": int(hours), "student_profile": student_profile}
            result = request_result(lambda: api_client().post("/learning-paths/generate", json=payload), loading="Building learning roadmap…")
            if result is not None:
                st.caption(result.get("estimate_note", "Study-time estimates are approximate."))
                st.json(result)
