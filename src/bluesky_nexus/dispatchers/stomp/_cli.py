"""Command-line interface for the ``bluesky_nexus`` hdf writer service over STOMP.

Broker credentials, if required, are read from the environment variables
``BLUESKY_NEXUS_STOMP_USERNAME`` and ``BLUESKY_NEXUS_STOMP_PASSWORD`` so that
they don't appear in the process arguments.

The broker host and port may be given on the command line or, if omitted, are
read from ``BLUESKY_NEXUS_STOMP_HOST`` and ``BLUESKY_NEXUS_STOMP_PORT``.
"""

import argparse
import os
from pathlib import Path

from bluesky_nexus.logger import LOGGER

from ._stomp import DEFAULT_STOMP_TOPIC, run_stomp_dispatcher

USERNAME_ENV_VAR = "BLUESKY_NEXUS_STOMP_USERNAME"
PASSWORD_ENV_VAR = "BLUESKY_NEXUS_STOMP_PASSWORD"
HOST_ENV_VAR = "BLUESKY_NEXUS_STOMP_HOST"
PORT_ENV_VAR = "BLUESKY_NEXUS_STOMP_PORT"


def validate_port(port: str | int) -> int:
    """Validate a TCP port number."""
    parsed_port = int(port)
    if parsed_port < 1 or parsed_port > 65535:
        raise argparse.ArgumentTypeError("Port must be in the range 1-65535.")
    return parsed_port


def add_cli_args(parser: argparse.ArgumentParser) -> None:
    """Add STOMP dispatcher args to a ArgumentParser."""

    parser.epilog = (
        f"Broker credentials are read from ${USERNAME_ENV_VAR} and ${PASSWORD_ENV_VAR}, if set. "
        f"The broker host and port fall back to ${HOST_ENV_VAR} and ${PORT_ENV_VAR} "
        "when not given on the command line."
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
        nargs="?",
        default=os.environ.get(HOST_ENV_VAR),
        type=str,
        help=f"STOMP broker host (default: ${HOST_ENV_VAR}).",
    )

    parser.add_argument(
        "stomp_port",
        nargs="?",
        default=os.environ.get(PORT_ENV_VAR),
        type=validate_port,
        help=f"STOMP broker port, e.g. 61613 (default: ${PORT_ENV_VAR}).",
    )


def run(ns: argparse.Namespace) -> None:
    """Run the STOMP dispatcher from parsed CLI args."""
    if ns.stomp_host is None or ns.stomp_port is None:
        raise SystemExit(
            "A STOMP host and port are required: pass them as arguments or set "
            f"${HOST_ENV_VAR} and ${PORT_ENV_VAR}."
        )
    LOGGER.info("Starting STOMP dispatcher.")
    run_stomp_dispatcher(
        ns.root_output_directory,
        ns.stomp_host,
        ns.stomp_port,
        ns.topic,
        username=os.environ.get(USERNAME_ENV_VAR),
        password=os.environ.get(PASSWORD_ENV_VAR),
    )
