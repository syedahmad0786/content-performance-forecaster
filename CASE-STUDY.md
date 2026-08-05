# Content Performance Forecaster: Technical Case Study

## Status and proof boundary

This is a live public statistical baseline trained on the UCI Facebook Metrics dataset under CC BY 4.0. It is not Florida-specific, chiropractic-specific, an LLM fine-tune, or a promise of future views.

Live system: https://content-performance-forecaster.vercel.app

Repository: https://github.com/syedahmad0786/content-performance-forecaster

## Scenario brief

A creator or marketing team wants evidence before publishing, but public post data is sparse and cannot support precise local forecasts. The product must provide a useful range while exposing the cohort fallback and uncertainty. It must also be able to learn later from approved owned aggregate outcomes without silently training on public visitors.

The system must use a licensed baseline, accept audience and publishing facts, change the result when inputs change, return ranges and evidence, expose input sensitivity, keep private training outside the request path, and reject unsupported geographic claims.

## System design

A dependency-free Python training job encodes numeric and categorical features and fits regularized linear models for reach and interactions. The versioned JSON artifact stores coefficients, residual intervals, training counts, holdout error, coverage, and engagement-rate percentiles. FastAPI loads that artifact and returns expected ranges, a score, resolved cohort, warning, evidence, and counterfactual sensitivity drivers.

## Technical decisions

| Decision | Choice and reason | Alternative not selected |
|---|---|---|
| Learning method | Ridge regression on log outcomes fits a small numeric dataset and stays reproducible. | LLM fine-tuning is expensive and not suited to numeric forecasting. |
| Artifact | Static versioned JSON prevents silent model changes. | Online learning from visitor traffic mixes untrusted and unlabelled data. |
| Validation | A sequential 400 and 100 split publishes error and interval coverage. | Training on all 500 rows removes independent validation. |
| Geography | State was removed because the dataset has no state field. | A Florida selector would falsely imply local evidence. |
| Explanation | Counterfactual sensitivity changes one input at a time and shows the interaction delta. | A generic feature list does not prove a control affects the result. |
| Runtime | FastAPI on Vercel is sufficient for a small static model. | GPU inference and Kubernetes provide no benefit here. |

## Quantified implementation proof

- 500 licensed aggregate Facebook observations.
- 400 sequential training rows.
- 100 holdout rows.
- 101.44 interaction mean absolute error on the stored holdout.
- 0.80 stored interval coverage.
- 14 encoded model features.
- 2 numeric outcome models.
- 6 input-sensitivity comparisons per forecast.
- Automated tests prove format and follower changes alter predictions.

The error and coverage figures describe this historical dataset. They are not accuracy claims for a new agency account.

## Architecture

- [System context](docs/diagrams/system-context.svg)
- [Forecast decision flow](docs/diagrams/agent-collaboration.svg)
- [Training, deployment, and monitoring](docs/diagrams/runtime-observability.svg)

Every diagram is supplied as Mermaid, editable Excalidraw, SVG, and PNG.

## Owned-data learning path

A private agency pilot exports aggregate post and ad outcomes to the documented schema. The ingestion gate rejects PHI, PII, unexpected columns, invalid outcomes, and fewer than 100 observations. A challenger is trained outside the serving request and compared against the current champion on a time-based holdout and interval coverage. Only a named human can promote the artifact.

The source represents one historical Facebook page and is dated. It does not cover TikTok, Instagram, current recommendation systems, creative semantics, Florida, or a specific vertical. The next credible version needs owned outcomes, platform-specific models, temporal validation, drift monitoring, and human-labelled creative features. An LLM may extract hook, topic, CTA, and visual attributes. It should not generate the numeric forecast.
