from argparse import ArgumentParser
from collections.abc import Sequence

from bluesky_nexus.logger import setup_logging

from . import __version__

__all__ = ["main"]

def build_parser() -> ArgumentParser:
    parser = ArgumentParser(description="Bluesky NeXus writer service entry point.")

    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=__version__,
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Console log level.",
    )

def main(args: Sequence[str] | None = None) -> None:
    """Argument parser for the CLI."""

    parser = build_parser()
    ns = parser.parse_args(args)

    sub = parser.add_subparsers(dest="dispatcher", help="Select dispatcher to use", required=True)

    sub.add_parser()


    setup_logging(level=args.log_level)

if __name__ == "__main__":
    main()
