import streamlit as st

from frontend.ui import api_client, request_result, student_access_control

st.set_page_config(page_title="Performance Prediction | CareerPath AI", layout="wide")
student_access_control()
st.title("Student Performance Prediction")
st.warning("Experimental supportive estimate only. Do not use it to exclude, rank, or make high-stakes decisions about a student.")
st.caption("Enter the validated academic features required by the trained model.")
with st.form("performance"):
    studytime = st.number_input("Weekly study-time band (1–4)", min_value=1, max_value=4, value=2)
    failures = st.number_input("Prior class failures (0–3)", min_value=0, max_value=3, value=0)
    fields = {}
    cols = st.columns(2)
    labels = [("schoolsup", "School support"), ("famsup", "Family support"), ("paid", "Extra paid classes"), ("activities", "Extracurricular activities"), ("higher", "Plans higher education"), ("internet", "Internet access")]
    for index, (key, label) in enumerate(labels):
        with cols[index % 2]:
            fields[key] = st.selectbox(label, ["no", "yes"], key=f"performance_{key}")
    g1 = st.number_input("First-period grade G1 (0–20)", min_value=0, max_value=20, value=10)
    g2 = st.number_input("Second-period grade G2 (0–20)", min_value=0, max_value=20, value=10)
    submit = st.form_submit_button("Predict outcome", type="primary")
if submit:
    payload = {"studytime": int(studytime), "failures": int(failures), **fields, "G1": int(g1), "G2": int(g2)}
    result = request_result(lambda: api_client().post("/performance/predict", json=payload), loading="Running the trained model…")
    if result is not None:
        st.metric("Predicted outcome", result["predicted_outcome"].replace("_", " "))
        st.write(f"Below-threshold estimate: {result['below_threshold_probability']:.1%}")
        st.caption(result["limitation_notice"])
        st.json(result)
