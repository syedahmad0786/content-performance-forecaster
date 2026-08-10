# Content Performance Forecaster

A transparent pre-publish Facebook score and outcome-range API trained on 500 licensed public aggregate observations. It returns reach and interaction intervals, confidence, evidence, and the exact cohort fallback rather than presenting an exact view count as fact.

**Live:** https://content-performance-forecaster.vercel.app

## Run

```bash
python train.py
uv sync
uv run uvicorn app:app --reload
uv run pytest
```

Open `http://127.0.0.1:8000`. The live model is intentionally a **historical global Facebook baseline**, not a Florida-local predictor.

## ChiroCandy path

Export aggregate, non-PHI post/ad outcomes to the contract in [data/OWNED-DATA-CONTRACT.md](data/OWNED-DATA-CONTRACT.md). Keep the file private, train a challenger, verify time-split error and interval coverage, then promote the versioned model only if it beats the champion. See [SYSTEM-GUIDE.md](SYSTEM-GUIDE.md).
## Technical proof package

- [Full case study](CASE-STUDY.md)
- [System guide](SYSTEM-GUIDE.md)
- [Observability and evaluation protocol](docs/OBSERVABILITY-AND-EVALUATION.md)
- [System context](docs/diagrams/system-context.svg)
- [Agent collaboration](docs/diagrams/agent-collaboration.svg)
- [Runtime and observability](docs/diagrams/runtime-observability.svg)

Every architecture visual is committed as Mermaid source, editable Excalidraw, SVG, and PNG. The live page labels synthetic, replay, statistical, and human-gated behavior explicitly.

## Theme system

The product surface follows the visitor's operating-system preference on first load and provides a keyboard-accessible light and dark theme switch. The selected theme is stored only in local browser storage, updates the browser theme color, and persists after reload. Both themes are checked at 1440 pixels and 390 pixels for visibility, overflow, browser errors, and page errors.
