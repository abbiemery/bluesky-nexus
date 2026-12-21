"""Entrypoint for running NeXus hdf5 ".nxs" writer through zmq."""

from ._cli import add_cli_args, run
from ._zmq import run_zmq_dispatcher

__all__ = [
    "add_cli_args",
    "run",
    "run_zmq_dispatcher"
    ]
