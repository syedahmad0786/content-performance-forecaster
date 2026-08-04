from __future__ import annotations

import argparse
import json
from pathlib import Path

from predictor import load_rows, train


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a transparent aggregate Facebook performance baseline.")
    parser.add_argument("--input", type=Path, default=Path("data/source/dataset_Facebook.csv"))
    parser.add_argument("--output", type=Path, default=Path("model/public-facebook-v1.json"))
    args = parser.parse_args()
    artifact = train(load_rows(args.input))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    print(json.dumps({key: artifact[key] for key in ("training_rows", "holdout_rows", "holdout_interactions_mae", "holdout_interval_coverage")}, indent=2))


if __name__ == "__main__":
    main()
