# System guide

## What the system does

Before publication, the API converts known campaign facts - audience size, format, content category, schedule, and paid status - into a score and calibrated outcome ranges. After publication, aggregate actuals can become private training observations for a challenger model.

## Why this approach

- **Supervised regression, not LLM fine-tuning:** reach and interactions are numeric outcomes. A transparent regularized model is cheaper, reproducible, testable, and honest about uncertainty. An LLM can later extract hook, CTA, topic, and visual features; it should not invent the forecast.
- **Prediction intervals, not exact promises:** content performance is noisy and platform-dependent.
- **Hierarchical cohort fallback:** intended resolution is client + state + platform + format, then state + platform + format, then US + platform + format, then public baseline. V1 has only the final rung, so confidence is low.
- **REST + FastAPI:** typed request/response contracts, generated OpenAPI, Postman testing, and a simple browser client.
- **Static model artifact:** public Vercel functions are stateless. Private retraining promotes a reviewed artifact; the public endpoint cannot silently learn from untrusted traffic.

## Model card

- Source: UCI Facebook Metrics, Moro et al. (2016), CC BY 4.0.
- Observations: 500; 400 sequential training rows and 100 holdout rows.
- Features: log page followers, content type/category, cyclic month/weekday/hour, paid status.
- Targets: log-transformed lifetime reach and total interactions.
- Algorithm: ridge regression implemented with Python standard library.
- Holdout result: recorded in `model/public-facebook-v1.json` and returned as evidence.
- Known limits: historical, one-page, Facebook-only, no geography, no video semantics, no conversion or revenue outcome.

## Continuous-learning gate

1. Export an append-only aggregate snapshot at 24h, 72h, and 7d.
2. Reject PHI/PII columns before the data enters the training boundary.
3. Split by publication time, never randomly across future and past.
4. Train a challenger and measure MAE plus 80% interval coverage.
5. Slice results by platform, format, state, paid/organic, and audience band.
6. Promote only when the challenger improves primary error without materially degrading any protected slice.
7. Log the model version on every forecast and monitor residual/drift after actuals arrive.
8. Roll back to the prior artifact if error or coverage breaches the accepted threshold.

The public demo implements the transparent baseline and versioned artifact. Private ChiroCandy ingestion, scheduled retraining, and promotion remain gated until an approved aggregate export is available.
