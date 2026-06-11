import streamlit as st
import denial_agent
import report

st.set_page_config(
    page_title="Claim Denial Risk Scorer",
    page_icon="$",
    layout="centered",
)

st.markdown("""
<style>
.privacy-banner {
    background-color: #E1F5EE;
    border: 1px solid #1D9E75;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 20px;
    color: #0F6E56;
    font-size: 14px;
    font-weight: 500;
    text-align: center;
}
.main-title { font-size: 28px; font-weight: 600; color: #1a1a1a; margin-bottom: 4px; }
.subtitle { font-size: 15px; color: #666; margin-bottom: 20px; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">Pre-Submission Claim Denial Risk Scorer</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Catch denials before you submit. Powered entirely by on-device AI.</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="privacy-banner">No data transmitted - 100% local processing - HIPAA-safe by design</div>',
    unsafe_allow_html=True
)

with st.sidebar:
    st.header("About this demo")
    st.write(
        "This scorer runs a 12-billion parameter language model **entirely on local hardware**. "
        "No claim data ever leaves the device."
    )
    st.divider()
    st.subheader("Why it matters")
    st.write("- US hospitals lose $20B+ a year to claim denials")
    st.write("- ~$25 to rework each denied claim")
    st.write("- 2025 proposed HIPAA rule: AI tools touching PHI must be in your risk analysis")
    st.divider()
    st.subheader("Running on")
    st.write("- AMD Ryzen 7 9800X3D")
    st.write("- NVIDIA RTX 5070 Ti (16GB VRAM)")
    st.write("- Model: Mistral-Nemo via Ollama")
    st.divider()
    st.caption("Demonstration only. Not coding or legal advice. Uses mock claim data.")

st.subheader("Paste a claim to analyze")

sample = (
    "Patient seen for office visit, CPT 99214. Diagnosis ICD-10 M54.5 (low back pain). "
    "Commercial PPO plan. No prior authorization on file. Date of service 95 days ago. "
    "Provider in-network. No modifier attached."
)

if "claim_text" not in st.session_state:
    st.session_state.claim_text = ""

col_a, col_b = st.columns([1, 1])
with col_a:
    if st.button("Load sample claim", use_container_width=True):
        st.session_state.claim_text = sample
with col_b:
    if st.button("Clear", use_container_width=True):
        st.session_state.claim_text = ""
        st.session_state.pop("report", None)

claim_text = st.text_area(
    "Claim details (plain English is fine)",
    value=st.session_state.claim_text,
    height=160,
    placeholder="Describe the claim: CPT/procedure, diagnosis, payer, auth status, dates, modifiers...",
)

if "report" not in st.session_state:
    st.session_state.report = None

if st.button("Score Denial Risk", type="primary", use_container_width=True):
    if not claim_text.strip():
        st.warning("Paste a claim or load the sample first.")
    else:
        with st.spinner("Analyzing claim locally..."):
            result = denial_agent.score_claim(claim_text)
        if result is None:
            st.error("Could not analyze the claim. Try adding more detail, then score again.")
        else:
            st.session_state.report = result
            st.session_state.scored_claim = claim_text

if st.session_state.report is not None:
    rep = st.session_state.report
    st.divider()

    level = rep.risk_level.lower()
    if "high" in level:
        st.error(f"DENIAL RISK: {rep.risk_level.upper()}  ({rep.risk_score}/100)")
    elif "medium" in level:
        st.warning(f"DENIAL RISK: {rep.risk_level.upper()}  ({rep.risk_score}/100)")
    else:
        st.success(f"DENIAL RISK: {rep.risk_level.upper()}  ({rep.risk_score}/100)")

    c1, c2 = st.columns(2)
    c1.metric("Risk Score", f"{rep.risk_score}/100")
    c2.metric("Revenue at Risk", rep.estimated_revenue_impact)

    st.write("**Top denial reason:**", rep.top_denial_reason)

    if rep.contributing_factors:
        st.write("**Contributing factors:**")
        for f in rep.contributing_factors:
            st.write(f"- {f}")

    st.info(f"**Recommended fix before submission:** {rep.recommended_fix}")

    if rep.confidence_note:
        st.caption(rep.confidence_note)

    with st.expander("View raw JSON output"):
        st.json(rep.model_dump())

    pdf_bytes = report.generate_pdf(rep, st.session_state.get("scored_claim", ""))
    st.download_button(
        label="Download PDF Report",
        data=pdf_bytes,
        file_name="claim_denial_risk_report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )