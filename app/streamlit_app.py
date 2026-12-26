from __future__ import annotations

import os

import pandas as pd
import requests
import streamlit as st

from abtest.inference import simulate_ab_data

API_URL = os.environ.get("ABTEST_API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="A/B Testing & Causal Inference", page_icon="experiment", layout="wide")
st.title("A/B Testing & Causal Inference")
st.caption(f"FastAPI backend: {API_URL}  |  API docs: {API_URL}/docs")

power_tab, analyze_tab = st.tabs(["Power & sample size", "Analyze an experiment"])

with power_tab:
    st.subheader("How many users do I need?")
    col1, col2, col3, col4 = st.columns(4)
    baseline = col1.number_input("Baseline rate", min_value=0.001, max_value=0.999, value=0.10, step=0.01)
    lift = col2.number_input("Relative lift", min_value=0.01, value=0.05, step=0.01)
    alpha = col3.number_input("Alpha", min_value=0.001, max_value=0.2, value=0.05, step=0.01)
    power = col4.number_input("Power", min_value=0.1, max_value=0.99, value=0.80, step=0.05)
    if st.button("Calculate required sample size", type="primary"):
        payload = {"baseline_rate": baseline, "relative_lift": lift, "alpha": alpha, "power": power}
        try:
            response = requests.post(f"{API_URL}/power", json=payload, timeout=10)
            response.raise_for_status()
            st.metric("Required per arm", f"{response.json()['sample_size_per_arm']:,}")
        except requests.RequestException as exc:
            st.error(f"API request failed: {exc}")

with analyze_tab:
    st.subheader("Compare control vs. treatment")
    source = st.radio("Data source", ["Synthetic demonstration", "Upload CSV"], horizontal=True)
    if source == "Synthetic demonstration":
        n = st.slider("Users per arm", min_value=100, max_value=20000, value=5000, step=100)
        true_lift = st.slider("True lift", min_value=0.0, max_value=2.0, value=0.5, step=0.1)
        frame = simulate_ab_data(n_per_arm=n, lift=true_lift, pre_corr=0.8, seed=42)
        st.dataframe(frame.head(), use_container_width=True)
    else:
        upload = st.file_uploader("CSV with treatment, outcome, and optional pre_experiment columns", type=["csv"])
        frame = pd.read_csv(upload) if upload is not None else None
        if frame is not None:
            st.dataframe(frame.head(), use_container_width=True)

    if st.button("Analyze experiment", type="primary", disabled=frame is None):
        required = {"treatment", "outcome"}
        if not required.issubset(frame.columns):
            st.error("CSV must contain treatment and outcome columns.")
        else:
            treatment = frame["treatment"].astype(int).to_numpy()
            outcome = frame["outcome"].astype(float).to_numpy()
            control = outcome[treatment == 0].tolist()
            treated = outcome[treatment == 1].tolist()
            payload = {"control": control, "treatment": treated}
            if "pre_experiment" in frame.columns:
                pre = frame["pre_experiment"].astype(float).to_numpy()
                payload["pre_experiment"] = pre[treatment == 0].tolist() + pre[treatment == 1].tolist()
            try:
                response = requests.post(f"{API_URL}/analyze", json=payload, timeout=30)
                response.raise_for_status()
                result = response.json()
                raw = result["raw"]
                st.metric("Raw effect", f"{raw['difference']:.4f}", f"SE {raw['se']:.4f}")
                st.metric("Raw p-value", f"{raw['p_value']:.4g}")
                if result.get("cuped"):
                    cuped = result["cuped"]
                    st.metric("CUPED effect", f"{cuped['adjusted_effect']:.4f}", f"SE {cuped['adjusted_se']:.4f}")
                    st.metric("CUPED p-value", f"{cuped['adjusted_p_value']:.4g}")
                    st.metric("Variance reduction", f"{cuped['variance_reduction']:.1%}")
                    st.json(cuped)
                else:
                    st.info("Add a pre_experiment column to enable CUPED variance reduction.")
                st.json(result)
            except requests.RequestException as exc:
                st.error(f"API request failed: {exc}")
