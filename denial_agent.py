import ollama
import json
from pydantic import BaseModel, Field
from typing import Optional

MODEL = "mistral-nemo"

SYSTEM_PROMPT = """You are a medical claims pre-submission auditor. Your job is to review an insurance claim
BEFORE it is submitted and flag anything that is likely to cause a denial.

You analyze claims against the most common denial patterns in US healthcare billing:
- Missing or invalid prior authorization
- Diagnosis code (ICD-10) not supporting the procedure code (CPT)
- Missing or incorrect modifiers
- Eligibility or coverage issues (patient not covered, plan inactive)
- Timely filing risk (claim submitted past payer deadline)
- Medical necessity not documented
- Duplicate claim risk
- Coordination of benefits issues
- Incorrect or missing patient/provider identifiers
- Non-covered service under the plan

You are running 100% locally on this device. No claim data is transmitted to any server.
This is HIPAA-safe by design.

You never fabricate codes. If information is missing, you flag it as a risk rather than guessing."""


SCORING_PROMPT = """Analyze the following insurance claim for denial risk BEFORE submission.

Claim details:
{claim_text}

Return ONLY a valid JSON object with exactly these fields:
{{
  "risk_level": "one of: Low, Medium, High",
  "risk_score": a number from 0 to 100 where higher means more likely to be denied,
  "top_denial_reason": "the single most likely reason this claim gets denied, stated plainly",
  "contributing_factors": ["list", "of", "other", "risk", "factors"] or empty list,
  "recommended_fix": "the specific action to take before submitting to reduce denial risk",
  "estimated_revenue_impact": "a dollar estimate of revenue at risk, e.g. '$1,200 to $1,800' based on the claim",
  "confidence_note": "one sentence on what additional info would sharpen this assessment"
}}

Rules:
- risk_level must align with risk_score: 0-33 Low, 34-66 Medium, 67-100 High.
- Be specific and practical. A biller should be able to act on recommended_fix immediately.
- If the claim text is missing key data (codes, payer, dates), treat that absence as a risk.
- Return only the JSON. No explanation. No markdown. No code blocks. Just the raw JSON object."""


class DenialRiskReport(BaseModel):
    risk_level: str = Field(description="Low, Medium, or High")
    risk_score: int = Field(description="0-100 denial likelihood", ge=0, le=100)
    top_denial_reason: str
    contributing_factors: list[str] = Field(default_factory=list)
    recommended_fix: str
    estimated_revenue_impact: str = Field(default="Not estimated")
    confidence_note: str = Field(default="")


def _coerce(data: dict) -> dict:
    """Clean up common model quirks before validation."""
    import re
    score = data.get("risk_score")
    if isinstance(score, str):
        match = re.search(r"\d+", score)
        data["risk_score"] = int(match.group()) if match else 0
    if isinstance(data.get("risk_score"), (int, float)):
        data["risk_score"] = max(0, min(100, int(data["risk_score"])))
    if isinstance(data.get("contributing_factors"), str):
        data["contributing_factors"] = [data["contributing_factors"]]
    return data


def score_claim(claim_text: str) -> Optional[DenialRiskReport]:
    """Send a claim to the local model and return a structured denial risk report."""
    prompt = SCORING_PROMPT.format(claim_text=claim_text)

    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={
            "temperature": 0.2,
            "num_predict": 700,
        },
    )

    raw = response["message"]["content"].strip()
    raw = raw.replace("```json", "").replace("```", "").strip()

    try:
        data = _coerce(json.loads(raw))
        return DenialRiskReport(**data)
    except (json.JSONDecodeError, Exception):
        try:
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start != -1 and end > start:
                data = _coerce(json.loads(raw[start:end]))
                return DenialRiskReport(**data)
        except Exception:
            pass
        return None