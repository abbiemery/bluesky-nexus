"""Entrypoint for running NeXus hdf5 ".nxs" writer through kafka."""

from ._cli import add_cli_args, run
from ._kafka import run_kafka_dispatcher

__all__ = [
    "add_cli_args",
    "run",
    "run_kafka_dispatcher"
    ]
