from __future__ import annotations

import argparse
import json
from pathlib import Path

from config.scenarios import DEFAULT_SCENARIO_ID
from src.app_factory import build_file_pipeline, build_realtime_pipeline, build_settings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Turtalk AI realtime demo")
    parser.add_argument("--mode", choices=("file", "realtime"), required=True)
    parser.add_argument("--audio", type=Path, help="Path to WAV file for file mode")
    parser.add_argument(
        "--scenario",
        default=DEFAULT_SCENARIO_ID,
        help="Scenario ID from config/scenarios.py",
    )
    parser.add_argument(
        "--reference-transcript",
        help="Optional reference transcript for WER",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = build_settings()

    if args.mode == "file":
        if args.audio is None:
            raise ValueError("--audio is required for --mode file")
        pipeline = build_file_pipeline(settings)
        result = pipeline.run(
            audio_path=args.audio,
            scenario_id=args.scenario,
            reference_transcript=args.reference_transcript,
        )
    else:
        pipeline = build_realtime_pipeline(settings)
        result = pipeline.run(scenario_id=args.scenario)

    print(json.dumps(result.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
