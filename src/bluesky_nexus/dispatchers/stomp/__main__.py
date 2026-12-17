"""Command-line interface for the ``bluesky_nexus`` hdf writer service over STOMP.

Broker credentials, if required, are read from the environment variables
``BLUESKY_NEXUS_STOMP_USERNAME`` and ``BLUESKY_NEXUS_STOMP_PASSWORD`` so that
they don't appear in the process arguments.
"""

import argparse
import os
from pathlib import Path

from bluesky_nexus.logger import LOGGER, setup_logging

from ._stomp import DEFAULT_STOMP_TOPIC, run_stomp_dispatcher

USERNAME_ENV_VAR = "BLUESKY_NEXUS_STOMP_USERNAME"
PASSWORD_ENV_VAR = "BLUESKY_NEXUS_STOMP_PASSWORD"


def validate_port(port: str | int) -> int:
    """Validate a TCP port number."""
    parsed_port = int(port)
    if parsed_port < 1 or parsed_port > 65535:
        raise argparse.ArgumentTypeError("Port must be in the range 1-65535.")
    return parsed_port


def build_parser() -> argparse.ArgumentParser:
    """Define top-level arguments for the STOMP entrypoint."""
    parser = argparse.ArgumentParser(
        description="Bluesky NeXus writer STOMP service entry point.",
        epilog=(
            f"Broker credentials are read from ${USERNAME_ENV_VAR} and ${PASSWORD_ENV_VAR}, if set."
        ),
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Console log level.",
    )
    parser.add_argument(
        "--topic",
        default=DEFAULT_STOMP_TOPIC,
        help=f"STOMP topic to subscribe to (default: {DEFAULT_STOMP_TOPIC}, as used by blueapi).",
    )
    parser.add_argument(
        "root_output_directory",
        type=Path,
        help="Root directory for NeXus files.",
    )
    parser.add_argument(
        "stomp_host",
        type=str,
        help="STOMP broker host.",
    )
    parser.add_argument(
        "stomp_port",
        type=validate_port,
        help="STOMP broker port (e.g. 61613).",
    )
    return parser


def main() -> None:
    """Run the CLI entry point for ``python -m bluesky_nexus.dispatchers.stomp``."""
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(level=args.log_level)
    LOGGER.info("Starting STOMP dispatcher.")
    run_stomp_dispatcher(
        args.root_output_directory,
        args.stomp_host,
        args.stomp_port,
        args.topic,
        username=os.environ.get(USERNAME_ENV_VAR),
        password=os.environ.get(PASSWORD_ENV_VAR),
    )


if __name__ == "__main__":
    main()
