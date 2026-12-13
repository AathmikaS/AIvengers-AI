import streamlit as st

from frontend.ui import api_client, request_result, student_access_control

st.set_page_config(page_title="Career Recommendations | CareerPath AI", layout="wide")
student_access_control()
st.title("Career Recommendations")
st.caption("Compatibility scores are profile matches, not job probabilities.")
student_id = st.number_input("Student ID", min_value=1, step=1, value=int(st.session_state.get("student_id", 1)))
if st.button("Get recommendations", type="primary"):
    result = request_result(lambda: api_client().get(f"/students/{int(student_id)}/recommendations"), loading="Matching profile to careers…")
    if result is not None:
        st.json(result)
        if not result.get("recommendations"):
            st.info(result.get("message") or "Add skills, interests, or experience to improve matching.")
