import streamlit as st

from frontend.ui import api_client, request_result, student_access_control

st.set_page_config(page_title="Admission Assistant | CareerPath AI", layout="wide")
student_access_control()
st.title("Admission Assistant")
st.caption("Answers are based on approved indexed documents. Unverified answers are identified clearly.")
with st.form("admission_question"):
    question = st.text_area("Ask an admission question", max_chars=1500, placeholder="What documents are required?")
    submit = st.form_submit_button("Ask", type="primary")
if submit:
    if len(question.strip()) < 3:
        st.error("Enter a question with at least 3 characters.")
    else:
        result = request_result(lambda: api_client().post("/admissions/ask", json={"question": question.strip()}), loading="Searching approved admission documents…")
        if result is not None:
            if not result["verified_from_documents"]:
                st.warning(result["answer"])
            else:
                st.write(result["answer"])
            if result.get("message"):
                st.caption(result["message"])
            for source in result.get("sources", []):
                if source.get("page_number") is not None:
                    location = f"page {source['page_number']}"
                elif source.get("line_start") is not None:
                    location = f"lines {source['line_start']}–{source['line_end']}"
                else:
                    location = "source"
                with st.expander(f"{source['document_name']} · {location}"):
                    st.write(source["excerpt"])
