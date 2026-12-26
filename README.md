# A/B Testing & Causal Inference

A compact Python toolkit for designing and analyzing online experiments with variance reduction.

## What is included

- **Experiment sizing** — two-sided two-proportion sample size for a baseline conversion rate and relative lift.
- **Welch's t-test** — treatment-versus-control inference without assuming equal variances.
- **CUPED** — uses a pre-experiment covariate to reduce variance and sharpen treatment estimates.
- **Synthetic data generator** — reproduces a correlated pre/post experiment and reports both raw and CUPED estimates.
- **Unit tests** — ten standard-library `unittest` tests covering design, inference, and API behavior.
- **FastAPI service** — `/power` and `/analyze` endpoints for sample-size and experiment analysis.
- **Streamlit demo** — interactive sample-size calculator and experiment analyzer that calls the API.

## Demo results

Running `python demo.py` produced:

- Sample size per arm for a 10% baseline conversion rate and 5% relative lift: **56,886**.
- Synthetic experiment with 5,000 users per arm and a true lift of 0.50:
  - Raw effect: **0.5736** (SE 0.0256)
  - CUPED effect: **0.5584** (SE 0.0200)
  - Variance reduction from CUPED: **36.9%**

These are synthetic data results designed to exercise the methods, not a claim about a production experiment.

## Interactive API + Streamlit demo

```bash
pip install -r requirements.txt -r requirements-web.txt
uvicorn app.main:app --reload --port 8000
# in a second terminal
streamlit run app/streamlit_app.py
```

- API docs: http://localhost:8000/docs
- Streamlit UI: http://localhost:8501

The Streamlit app can generate synthetic experiments or accept a CSV with `treatment`, `outcome`, and optional `pre_experiment` columns. It sends the data to the FastAPI `/analyze` endpoint and displays the Welch test and CUPED results.

Architecture: `Streamlit UI → FastAPI → abtest` (sample-size, Welch, and CUPED functions). The API and UI are provided as a local, reviewable demo; no hosted deployment is included.

## Run it

```bash
pip install -r requirements.txt
python demo.py
python -m unittest discover -s tests -v
```

## Files

- `abtest/design.py` — sample-size calculation.
- `abtest/inference.py` — simulation, Welch's t-test, and CUPED.
- `tests/` — unit tests.
- `app/main.py` — FastAPI endpoints for power analysis and experiment analysis.
- `app/streamlit_app.py` — interactive Streamlit front end.
- `demo.py` — reproducible example output.
