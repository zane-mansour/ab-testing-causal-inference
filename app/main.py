from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from abtest.design import sample_size_proportion
from abtest.inference import cuped_effect, welch_ttest

app = FastAPI(
    title="A/B Testing & Causal Inference API",
    description="Power analysis, Welch inference, and CUPED for online experiments.",
    version="0.2.0",
)


class PowerRequest(BaseModel):
    baseline_rate: float = Field(..., gt=0, lt=1, description="Baseline conversion rate, e.g. 0.10")
    relative_lift: float = Field(..., gt=0, description="Relative lift, e.g. 0.05 for 5%")
    alpha: float = Field(0.05, gt=0, lt=1)
    power: float = Field(0.8, gt=0, lt=1)


class AnalyzeRequest(BaseModel):
    control: list[float] = Field(..., min_length=2)
    treatment: list[float] = Field(..., min_length=2)
    pre_experiment: list[float] | None = Field(
        default=None,
        description="Optional pre-period covariate, one value per observation in control then treatment.",
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ab-testing-api", "version": "0.2.0"}


@app.post("/power")
def power(request: PowerRequest) -> dict[str, float | int]:
    try:
        n = sample_size_proportion(
            baseline_rate=request.baseline_rate,
            relative_lift=request.relative_lift,
            alpha=request.alpha,
            power=request.power,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"sample_size_per_arm": n, "alpha": request.alpha, "power": request.power}


@app.post("/analyze")
def analyze(request: AnalyzeRequest) -> dict[str, object]:
    control = request.control
    treatment = request.treatment
    if len(control) < 2 or len(treatment) < 2:
        raise HTTPException(status_code=400, detail="Each arm needs at least two observations.")

    raw = welch_ttest(control, treatment)
    response: dict[str, object] = {
        "n_control": len(control),
        "n_treatment": len(treatment),
        "raw": raw,
        "cuped": None,
    }

    if request.pre_experiment is not None:
        expected = len(control) + len(treatment)
        if len(request.pre_experiment) != expected:
            raise HTTPException(
                status_code=400,
                detail=f"pre_experiment needs {expected} values in control-then-treatment order.",
            )
        treatment_indicator = [0] * len(control) + [1] * len(treatment)
        outcome = [float(x) for x in control] + [float(x) for x in treatment]
        response["cuped"] = cuped_effect(treatment_indicator, outcome, request.pre_experiment)
    return response
