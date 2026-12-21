"""Command-line interface for the ``bluesky_nexus`` hdf writer service over zmq."""

import argparse
from pathlib import Path

from bluesky_nexus.logger import LOGGER

from ._zmq import run_zmq_dispatcher


def validate_port(port: str | int) -> int:
    """Validate a TCP port number."""
    parsed_port = int(port)
    if parsed_port < 1 or parsed_port > 65535:
        raise argparse.ArgumentTypeError("Port must be in the range 1-65535.")
    return parsed_port


def add_cli_args(parser: argparse.ArgumentParser) -> None:
    """Add ZMQ dispatcher args to a ArgumentParser."""

    parser.add_argument(
        "root_output_directory",
        type=Path,
        help="Root directory for NeXus files.",
    )

    parser.add_argument(
        "zmq_ip",
        type=str,
        help="ZeroMQ publisher IP.",
    )

    parser.add_argument(
        "zmq_port",
        type=validate_port,
        help="ZeroMQ publisher port.",
    )


def run(ns: argparse.Namespace) -> None:
    """Run the ZMQ dispatcher from parsed CLI args."""
    LOGGER.info("Starting zmq dispatcher.")
    run_zmq_dispatcher(ns.root_output_directory, ns.zmq_ip, ns.zmq_port)
