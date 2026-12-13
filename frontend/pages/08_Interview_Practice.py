import streamlit as st

from frontend.ui import api_client, fetch_roles, request_result, student_access_control

st.set_page_config(page_title="Interview Practice | CareerPath AI", layout="wide")
student_access_control()
st.title("Interview Practice")
st.caption("Scores are practice feedback, not objective measures of employability.")
roles = fetch_roles()
if roles:
    role = st.selectbox("Career role", roles, format_func=lambda item: item["title"])
    if st.button("Load practice questions"):
        response = request_result(lambda: api_client().get(f"/interviews/roles/{role['career_id']}/questions"), loading="Loading role-specific questions…")
        if response is not None:
            st.session_state["interview_questions"] = response

question_set = st.session_state.get("interview_questions")
if roles and question_set and question_set.get("career_id") == role["career_id"]:
    questions = question_set["questions"]
    selected = st.selectbox("Question", questions, format_func=lambda item: f"{item['category'].title()}: {item['question']}")
    answer = st.text_area("Your answer", max_chars=12000, height=220)
    consent = st.checkbox("Allow this answer and question to be sent to Gemini if the backend is configured for it.")
    if st.button("Evaluate answer", type="primary"):
        if not answer.strip():
            st.error("Write an answer before requesting feedback.")
        else:
            payload = {"career_id": role["career_id"], "question_id": selected["question_id"], "answer": answer.strip(), "allow_external_processing": consent}
            result = request_result(lambda: api_client().post("/interviews/evaluate", json=payload), loading="Reviewing your answer…")
            if result is not None:
                st.subheader("Rubric scores (1–5)")
                st.json(result["scores"])
                st.write(result["score_label"])
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Strengths**")
                    for item in result["strengths"]:
                        st.write(f"• {item}")
                with col2:
                    st.markdown("**Improvement areas**")
                    for item in result["improvement_areas"]:
                        st.write(f"• {item}")
                st.markdown("**A stronger answer structure**")
                st.write(result["stronger_answer_example"])
                st.caption(result["feedback_note"])
