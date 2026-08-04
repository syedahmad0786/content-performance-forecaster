# ChiroCandy aggregate outcome contract

One row represents one creative/campaign snapshot at a fixed outcome window. Use pseudonymous internal IDs only.

## Required for the first pilot

| Group | Fields |
|---|---|
| Key | `content_id`, `campaign_id`, `client_key`, `snapshot_window` (`24h`, `72h`, `7d`) |
| Cohort | `platform`, `country`, `state`, `dma`, `organic_or_paid`, `format` |
| Pre-publish | `published_at`, `followers_at_publish`, `duration_seconds`, `aspect_ratio`, `objective`, `budget_usd` |
| Creative labels | `topic`, `hook_type`, `cta_type`, `offer_type`, `language`, `caption_length` |
| Platform outcomes | `impressions`, `reach`, `views_3s`, `views_25pct`, `views_50pct`, `views_75pct`, `views_95pct`, `average_watch_seconds`, `likes`, `comments`, `shares`, `saves`, `clicks` |
| Paid outcomes | `spend_usd`, `cpm`, `cpc`, `ctr` |
| Funnel aggregates | `leads`, `qualified_leads`, `booked_appointments`, `shows`, `sales`, `attributed_revenue_usd` |

Null is allowed when a platform does not expose a metric. Timestamps must be UTC. Currency is USD. A snapshot window must never be mixed across rows.

## Reject at the boundary

Patient/customer names, emails, phone numbers, addresses, date of birth, medical or treatment details, free-text patient messages, GHL contact IDs, raw lead records, and credentials/tokens. The pilot needs aggregate counts—not the people behind them.

## Data-volume gates

- Fewer than 50 comparable rows: descriptive benchmark only.
- 50–199: low-confidence cohort calibration; no automated promotion.
- 200+: challenger training may begin, subject to time-split validation.
- A slice is suppressed whenever its count is below 20.

These are pilot safety gates, not a guarantee of statistical sufficiency. Validation error and coverage decide promotion.

## First local challenger

For the current reach/interactions model, map the approved aggregate export to `OWNED-TRAINING-TEMPLATE.csv` and run:

```bash
python train.py --input data/owned/chirocandy-aggregate.csv --output model/chirocandy-challenger.json
```

The trainer rejects unknown columns and requires at least 100 valid rows. Keep the owned file and challenger artifact private. The public repository contains only the header template.
