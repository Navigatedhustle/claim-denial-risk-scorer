# Pre-Submission Claim Denial Risk Scorer

**A local-compute AI tool that scores an insurance claim for denial risk BEFORE you submit it. No claim data ever leaves the machine.**

A biller drops in a claim in plain English. A local language model checks it against common denial patterns and returns a structured report: denial risk level (Low / Medium / High), the top reason it is likely to be denied, the exact fix to make before submission, and the estimated revenue at stake.

Every token is processed on-device. No cloud API, no third party, no PHI transmission. This is HIPAA compliance by architecture, not by policy.

---

## Why this exists

US hospitals lose over **$20 billion a year** to claim denials. Every denied claim costs roughly **$25 just to rework**, before counting the revenue that is never recovered. The cheapest denial is the one that never happens, so this tool moves the catch upstream: it flags risk before the claim is ever submitted.

There is also a compliance shift underway. On January 6, 2025, the HHS Office for Civil Rights proposed the first major update to the HIPAA Security Rule in 20 years. The proposed rule explicitly requires that any AI tool processing PHI be included in an organization's formal risk analysis, and it removes the old "addressable" distinction so those safeguards become mandatory. It sits on the HHS regulatory agenda for May 2026. Meanwhile, consumer tools like ChatGPT are not HIPAA-compliant for PHI under any plan, which means every claim a biller pastes into a cloud chatbot today is unaudited exposure.

Local compute removes that exposure entirely. The model runs on your hardware. The data never leaves.

---

## How it works

```
  Biller pastes a claim (plain English)
              |
              v
  +----------------------+
  |   Streamlit UI       |   <- runs locally in your browser
  +----------------------+
              |
              v
  +----------------------+
  |   Local LLM          |   <- Mistral-Nemo (12B) via Ollama, on GPU
  |   (Ollama runtime)   |
  +----------------------+
              |
              v
  +----------------------+
  |   Structured output  |   <- Pydantic-validated risk report
  +----------------------+
              |
              v
  Risk level + top reason + fix + revenue impact (+ PDF)

  No network calls. No cloud API. Nothing leaves this machine.
```

Unplug your network and the entire tool still runs end to end.

---

## The stack

| Layer | Tool | Role |
|-------|------|------|
| Inference | [Ollama](https://ollama.com) | Runs the model locally on the GPU |
| Model | Mistral-Nemo (12B) | Claim analysis + structured scoring |
| Backend | Python 3.12 | Application logic |
| Validation | Pydantic | Enforces clean structured output |
| UI | Streamlit | Browser-based scoring interface |
| Reporting | fpdf2 | Generates the PDF risk report |

---

## Hardware this was built on

- AMD Ryzen 7 9800X3D
- NVIDIA RTX 5070 Ti (16GB VRAM)
- 64GB RAM

The 16GB of VRAM holds the entire 12B model in memory, so scoring runs fast with no CPU offloading.

---

## Run it yourself

**Prerequisites:** [Python 3.11+](https://www.python.org/downloads/), [Ollama](https://ollama.com), and [Git](https://git-scm.com/).

```bash
# 1. Clone the repo
git clone https://github.com/Navigatedhustle/claim-denial-risk-scorer.git
cd claim-denial-risk-scorer

# 2. Pull the local model (about 7GB, one time)
ollama pull mistral-nemo

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Launch
streamlit run app.py
```

Your browser opens at `localhost:8501`. Make sure the Ollama app is running before you launch. Click "Load sample claim" to try it instantly.

---

## What it returns

For any claim, the scorer extracts and validates:

- **Risk level** (Low / Medium / High) and a 0 to 100 risk score
- **Top denial reason** stated in plain language
- **Contributing factors**
- **Recommended fix** to apply before submission
- **Estimated revenue impact** (dollars at risk)

Output is enforced as a Pydantic schema, so the result is reliable structured data, not free text a biller has to clean up.

---

## Important disclaimers

This is a demonstration project that uses mock claim data only. It is **not** a guarantee of claim payment or denial, is **not** coding or legal advice, and does **not** replace review by a certified medical coder or billing professional. Any real deployment would require validation against actual payer rules and denial datasets, plus appropriate clinical and compliance oversight.

The point being demonstrated is architectural: capable revenue-cycle AI can run entirely on local compute, removing the third-party data transmission that creates most healthcare AI privacy risk.

---

## License

The original application source in this revision is licensed under the [Apache License, Version 2.0](LICENSE) (`Apache-2.0`).

Earlier revisions carried an MIT statement in the README. Those terms remain available for copies obtained under that grant.

Separately licensed components, model weights, datasets and media retain their own terms. The license does not grant rights to use third party branding or imply endorsement.
