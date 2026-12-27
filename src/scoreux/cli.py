import argparse
import json
from pathlib import Path

from pydantic import ValidationError

from .errors import AnalysisError
from .model import download
from .pipeline import analyze
from .schema import Config
from .video import inspect


def main():
    parser = argparse.ArgumentParser(description="SCORE-UX local serve feasibility POC")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download-model", help="One-time official model download; requires network")
    check = commands.add_parser("inspect")
    check.add_argument("video", type=Path)
    run = commands.add_parser("analyze")
    run.add_argument("video", type=Path)
    run.add_argument(
        "--start", type=float, required=True, help="Manual preparation start in seconds"
    )
    run.add_argument("--end", type=float, required=True, help="Manual preparation end in seconds")
    run.add_argument("--side", choices=["left", "right"], required=True)
    run.add_argument(
        "--role", choices=["development", "held_out", "synthetic_test"], default="development"
    )
    run.add_argument("--playback-start", type=float)
    run.add_argument("--playback-end", type=float)
    run.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        if args.command == "download-model":
            print(download())
        elif args.command == "inspect":
            print(inspect(args.video).model_dump_json(indent=2))
        else:
            config = Config(
                start_s=args.start,
                end_s=args.end,
                side=args.side,
                clip_role=args.role,
                playback_start_s=args.playback_start,
                playback_end_s=args.playback_end,
            )
            print(analyze(args.video, config, args.output))
    except (AnalysisError, ValidationError, OSError) as exc:
        print(
            json.dumps(
                exc.diagnostic()
                if isinstance(exc, AnalysisError)
                else {"code": "invalid_request", "message": str(exc)}
            )
        )
        raise SystemExit(2)


if __name__ == "__main__":
    main()
