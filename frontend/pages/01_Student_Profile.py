import json
import re
from datetime import date

import streamlit as st

from frontend.ui import api_client, request_result, student_access_control

st.set_page_config(page_title="Student Profile | CareerPath AI", layout="wide")
student_access_control()
st.title("Student Profile")
st.caption("Create or view the profile used by recommendations and learning tools.")

with st.form("create_student"):
    st.subheader("Create profile")
    name = st.text_input("Full name")
    email = st.text_input("Email")
    dob = st.date_input("Date of birth", value=date(2000, 1, 1), max_value=date.today())
    education = st.text_input("Education level", placeholder="undergraduate, diploma, ...")
    interests = st.text_input("Interests (comma separated)")
    skills = st.text_input("Skills (comma separated, optional)")
    experience = st.text_area("Experience (one item per line, optional)")
    academic_json = st.text_area("Academic results JSON (optional)", value="{}")
    create = st.form_submit_button("Create student")

if create:
    if not name.strip() or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()) or not education.strip() or dob >= date.today():
        st.error("Enter a name, valid email address, past date of birth, and education level.")
    else:
        try:
            academic_results = json.loads(academic_json or "{}")
            if not isinstance(academic_results, dict):
                raise ValueError("Academic results must be a JSON object.")
        except (json.JSONDecodeError, ValueError) as exc:
            st.error(f"Academic results are invalid: {exc}")
        else:
            payload = {
                "full_name": name.strip(), "email": email.strip(), "date_of_birth": dob.isoformat(),
                "education_level": education.strip(),
                "skills": [v.strip() for v in skills.split(",") if v.strip()],
                "experience": [v.strip() for v in experience.splitlines() if v.strip()],
                "interests": [v.strip() for v in interests.split(",") if v.strip()],
                "academic_results": academic_results,
            }
            result = request_result(lambda: api_client().post("/students", json=payload), loading="Creating profile…")
            if result is not None:
                st.session_state["student_id"] = result["student_id"]
                st.session_state["pending_student_access_token"] = result["access_token"]
                api_client().set_access_token(result["access_token"])
                st.success(f"Created student profile {result['student_id']}.")
                st.success("A private access token was created. Save it securely; it is shown only once.")
                st.code(result["access_token"], language=None)
                st.json({key: value for key, value in result.items() if key != "access_token"})

st.divider()
st.subheader("View or update profile")
student_id = st.number_input("Student ID", min_value=1, step=1, value=int(st.session_state.get("student_id", 1)))
if st.button("Load profile"):
    result = request_result(lambda: api_client().get(f"/students/{int(student_id)}"), loading="Loading profile…")
    if result is not None:
        st.session_state["student_profile"] = result
profile = st.session_state.get("student_profile")
if profile and profile.get("student_id") == int(student_id):
    with st.form("update_student"):
        updated_name = st.text_input("Full name", value=profile["full_name"])
        updated_email = st.text_input("Email", value=profile["email"])
        updated_dob = st.date_input("Date of birth", value=date.fromisoformat(profile["date_of_birth"]))
        updated_education = st.text_input("Education level", value=profile["education_level"])
        updated_skills = st.text_input("Skills", value=", ".join(profile.get("skills", [])))
        updated_interests = st.text_input("Interests", value=", ".join(profile.get("interests", [])))
        updated_experience = st.text_area("Experience", value="\n".join(profile.get("experience", [])))
        update = st.form_submit_button("Save profile changes")
    if update:
        if not updated_name.strip() or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", updated_email.strip()) or not updated_education.strip() or updated_dob >= date.today():
            st.error("Enter a name, valid email address, past date of birth, and education level.")
            st.stop()
        payload = {
            **profile, "full_name": updated_name.strip(), "email": updated_email.strip(),
            "date_of_birth": updated_dob.isoformat(), "education_level": updated_education.strip(),
            "skills": [v.strip() for v in updated_skills.split(",") if v.strip()],
            "interests": [v.strip() for v in updated_interests.split(",") if v.strip()],
            "experience": [v.strip() for v in updated_experience.splitlines() if v.strip()],
        }
        result = request_result(lambda: api_client().put(f"/students/{int(student_id)}", json=payload), loading="Saving profile…")
        if result is not None:
            st.session_state["student_profile"] = result
            st.success("Profile updated.")
