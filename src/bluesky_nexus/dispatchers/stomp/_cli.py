"""Command-line interface for the ``bluesky_nexus`` hdf writer service over STOMP.

Broker credentials, if required, are read from the environment variables
``BLUESKY_NEXUS_STOMP_USERNAME`` and ``BLUESKY_NEXUS_STOMP_PASSWORD`` so that
they don't appear in the process arguments.

The root output directory, broker host and port are given with the
``--output-dir``, ``--host`` and ``--port`` options or, if omitted, read from
``BLUESKY_NEXUS_STOMP_ROOT_OUTPUT_DIRECTORY``, ``BLUESKY_NEXUS_STOMP_HOST`` and
``BLUESKY_NEXUS_STOMP_PORT``.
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
ROOT_OUTPUT_DIRECTORY_ENV_VAR = "BLUESKY_NEXUS_STOMP_ROOT_OUTPUT_DIRECTORY"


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
        "Options given on the command line take precedence over environment variables."
    )

    parser.add_argument(
        "--topic",
        default=DEFAULT_STOMP_TOPIC,
        help=f"STOMP topic to subscribe to (default: {DEFAULT_STOMP_TOPIC}, as used by blueapi).",
    )

    parser.add_argument(
        "--output-dir",
        dest="root_output_directory",
        metavar="DIR",
        default=os.environ.get(ROOT_OUTPUT_DIRECTORY_ENV_VAR),
        type=Path,
        help=f"Root directory for NeXus files (default: ${ROOT_OUTPUT_DIRECTORY_ENV_VAR}).",
    )

    parser.add_argument(
        "--host",
        dest="stomp_host",
        metavar="HOST",
        default=os.environ.get(HOST_ENV_VAR),
        type=str,
        help=f"STOMP broker host (default: ${HOST_ENV_VAR}).",
    )

    parser.add_argument(
        "--port",
        dest="stomp_port",
        metavar="PORT",
        default=os.environ.get(PORT_ENV_VAR),
        type=validate_port,
        help=f"STOMP broker port, e.g. 61613 (default: ${PORT_ENV_VAR}).",
    )


def run(ns: argparse.Namespace) -> None:
    """Run the STOMP dispatcher from parsed CLI args."""
    if ns.root_output_directory is None:
        raise SystemExit(
            "A root output directory is required: pass --output-dir or set "
            f"${ROOT_OUTPUT_DIRECTORY_ENV_VAR}."
        )
    if ns.stomp_host is None or ns.stomp_port is None:
        raise SystemExit(
            "A STOMP host and port are required: pass --host and --port or set "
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
