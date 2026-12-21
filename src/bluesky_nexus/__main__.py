from argparse import ArgumentParser
from collections.abc import Sequence

from bluesky_nexus.dispatchers import kafka, stomp, zmq
from bluesky_nexus.logger import setup_logging

from . import __version__

DISPATCHERS = {
    "zmq": (zmq, "Receive documents from a ZeroMQ publisher."),
    "kafka": (kafka, "Consume documents from a Kafka topic."),
    "stomp": (stomp, "Subscribe to a STOMP broker (e.g. blueapi)."),
}

def build_parser() -> ArgumentParser:
    parser = ArgumentParser(description="Bluesky NeXus writer service.")
    parser.add_argument("-v", "--version", action="version", version=__version__)
    parser.add_argument("--log-level", default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    sub = parser.add_subparsers(dest="dispatcher", required=True, metavar="DISPATCHER")
    for name, (module, help_) in DISPATCHERS.items():
        p = sub.add_parser(name, help=help_, description=help_)
        module.add_cli_args(p)
        p.set_defaults(func=module.run)
    return parser

def main(args: Sequence[str] | None = None) -> None:
    ns = build_parser().parse_args(args)
    setup_logging(level=ns.log_level)
    ns.func(ns)


if __name__ == "__main__":
    main()

