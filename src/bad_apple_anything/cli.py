"""Command-line entry point."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from bad_apple_anything import __version__
from bad_apple_anything.playback import TargetError
from bad_apple_anything.targets import calc, neovim, terminal
from bad_apple_anything.video import DEFAULT_THRESHOLD, DEFAULT_VIDEO, VideoError

# Targets that draw in the terminal they are started from.
TERMINAL_TARGETS = ("terminal", "ascii", "neovim")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bad-apple-anything",
        description="Play Bad Apple!! on anything.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--video", type=Path, default=DEFAULT_VIDEO, help="video file (default: %(default)s)"
    )
    common.add_argument("--no-audio", action="store_true", help="play without sound")

    black_and_white = argparse.ArgumentParser(add_help=False, parents=[common])
    black_and_white.add_argument(
        "--threshold",
        type=int,
        default=DEFAULT_THRESHOLD,
        help="gray level from 0 to 255 that counts as white (default: %(default)s)",
    )

    targets = parser.add_subparsers(dest="target", metavar="target")
    targets.add_parser(
        "terminal", parents=[black_and_white], help="play in this terminal with half blocks"
    )
    targets.add_parser(
        "ascii", parents=[common], help="play in this terminal with ASCII characters"
    )
    targets.add_parser("neovim", parents=[black_and_white], help="play in a Neovim buffer")
    calc_parser = targets.add_parser(
        "calc", parents=[black_and_white], help="play in a LibreOffice Calc sheet"
    )
    calc_parser.add_argument(
        "--columns",
        type=int,
        default=calc.DEFAULT_COLUMNS,
        help="cells in each row, more is sharper but slower (default: %(default)s)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.target is None:
        parser.print_help()
        return 0
    if args.target in TERMINAL_TARGETS and not sys.stdout.isatty():
        print(f"error: the {args.target} target needs a terminal to draw on", file=sys.stderr)
        return 1
    try:
        if args.target == "ascii":
            stats = terminal.run_ascii(args.video, not args.no_audio)
        elif args.target == "neovim":
            stats = neovim.run(args.video, not args.no_audio, args.threshold)
        elif args.target == "calc":
            print("Starting LibreOffice. Close its window or press Ctrl+C to stop.", flush=True)
            stats = calc.run(args.video, not args.no_audio, args.threshold, args.columns)
        else:
            stats = terminal.run_blocks(args.video, not args.no_audio, args.threshold)
    except (VideoError, TargetError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    print(f"{stats.shown} frames shown, {stats.skipped} skipped")
    return 0
