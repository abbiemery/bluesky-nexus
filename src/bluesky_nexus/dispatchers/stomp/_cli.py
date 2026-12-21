"""Command-line interface for the ``bluesky_nexus`` hdf writer service over STOMP.

Broker credentials, if required, are read from the environment variables
``BLUESKY_NEXUS_STOMP_USERNAME`` and ``BLUESKY_NEXUS_STOMP_PASSWORD`` so that
they don't appear in the process arguments.

The root output directory, broker host and port are given with the
``--output-dir``, ``--host`` and ``--port`` options or, if omitted, read from
``BLUESKY_NEXUS_ROOT_OUTPUT_DIRECTORY``, ``BLUESKY_NEXUS_STOMP_HOST`` and
``BLUESKY_NEXUS_STOMP_PORT``. The output directory defaults to ``/tmp/nxs-output``
if neither is given, and is created if it doesn't exist.
"""

import argparse
import os
from collections.abc import Mapping
from pathlib import Path

from bluesky_nexus.logger import LOGGER

from ._stomp import DEFAULT_STOMP_TOPIC, run_stomp_dispatcher

STOMP_USERNAME_ENV_VAR = "BLUESKY_NEXUS_STOMP_USERNAME"
STOMP_PASSWORD_ENV_VAR = "BLUESKY_NEXUS_STOMP_PASSWORD"
STOMP_HOST_ENV_VAR = "BLUESKY_NEXUS_STOMP_HOST"
STOMP_PORT_ENV_VAR = "BLUESKY_NEXUS_STOMP_PORT"
ROOT_OUTPUT_DIRECTORY_ENV_VAR = "BLUESKY_NEXUS_ROOT_OUTPUT_DIRECTORY"
DEFAULT_ROOT_OUTPUT_DIRECTORY = Path("/tmp/nxs-output")


def validate_port(port: str | int) -> int:
    """Validate a TCP port number."""
    parsed_port = int(port)
    if parsed_port < 1 or parsed_port > 65535:
        raise argparse.ArgumentTypeError("Port must be in the range 1-65535.")
    return parsed_port


def add_cli_args(parser: argparse.ArgumentParser, env: Mapping[str, str] | None = None) -> None:
    """Add STOMP dispatcher args to a ArgumentParser.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser to add the arguments to.
    env : Mapping[str, str] | None
        Environment to read defaults and broker credentials from. Defaults to
        ``os.environ``.
    """
    if env is None:
        env = os.environ

    parser.epilog = (
        f"Broker credentials are read from ${STOMP_USERNAME_ENV_VAR} and "
        f"${STOMP_PASSWORD_ENV_VAR}, if set. "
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
        default=env.get(ROOT_OUTPUT_DIRECTORY_ENV_VAR, DEFAULT_ROOT_OUTPUT_DIRECTORY),
        type=Path,
        help=(
            f"Root directory for NeXus files "
            f"(default: ${ROOT_OUTPUT_DIRECTORY_ENV_VAR}, or {DEFAULT_ROOT_OUTPUT_DIRECTORY})."
        ),
    )

    # Host and port are only required on the command line if their env var is unset.

    parser.add_argument(
        "--host",
        dest="stomp_host",
        metavar="HOST",
        default=env.get(STOMP_HOST_ENV_VAR),
        required=STOMP_HOST_ENV_VAR not in env,
        type=str,
        help=f"STOMP broker host (default: ${STOMP_HOST_ENV_VAR}).",
    )

    parser.add_argument(
        "--port",
        dest="stomp_port",
        metavar="PORT",
        default=env.get(STOMP_PORT_ENV_VAR),
        required=STOMP_PORT_ENV_VAR not in env,
        type=validate_port,
        help=f"STOMP broker port, e.g. 61613 (default: ${STOMP_PORT_ENV_VAR}).",
    )

    # Credentials are never accepted as options, so they don't appear in the process arguments.
    parser.set_defaults(
        username=env.get(STOMP_USERNAME_ENV_VAR), password=env.get(STOMP_PASSWORD_ENV_VAR)
    )


def run(ns: argparse.Namespace) -> None:
    """Run the STOMP dispatcher from parsed CLI args."""
    LOGGER.info("Starting STOMP dispatcher.")
    ns.root_output_directory.mkdir(parents=True, exist_ok=True)
    run_stomp_dispatcher(
        ns.root_output_directory,
        ns.stomp_host,
        ns.stomp_port,
        ns.topic,
        username=ns.username,
        password=ns.password,
    )
