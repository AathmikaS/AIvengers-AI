import streamlit as st

from frontend.ui import api_client, request_result, student_access_control

st.set_page_config(page_title="Resume Analyzer | CareerPath AI", layout="wide")
student_access_control()
st.title("Resume Analyzer")
st.write("PDF and DOCX resumes are processed by the backend. Original files are discarded after analysis.")
student_id = st.number_input("Student ID (optional; imports skills into this profile)", min_value=0, step=1, value=0)
resume = st.file_uploader("Choose a PDF or DOCX resume", type=["pdf", "docx"])
if st.button("Analyze resume", type="primary"):
    if resume is None or not resume.getvalue():
        st.error("Choose a non-empty resume file first.")
    else:
        mime = "application/pdf" if resume.name.lower().endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        path = f"/students/{int(student_id)}/resume" if student_id else "/resumes/analyze"
        if student_id:
            st.caption("Extracted skills and experience will be merged into this student profile.")
        result = request_result(
            lambda: api_client().post(path, files={"file": (resume.name, resume.getvalue(), mime)}),
            loading="Extracting resume information…",
        )
        if result is not None:
            st.success("Resume processed.")
            st.json(result)
