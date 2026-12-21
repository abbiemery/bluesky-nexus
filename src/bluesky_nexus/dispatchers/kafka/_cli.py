"""Command-line interface for the ``bluesky_nexus`` hdf writer service over kafka."""

import argparse
from pathlib import Path

from bluesky_nexus.logger import LOGGER

from ._kafka import run_kafka_dispatcher


def add_cli_args(parser: argparse.ArgumentParser) -> None:
    """Add Kafka dispatcher args to a ArgumentParser."""

    parser.add_argument(
        "root_output_directory",
        type=Path,
        help="Root directory for NeXus files.",
    )

    parser.add_argument(
        "kafka_brokers",
        type=str,
        help="Kafka bootstrap servers (e.g. 'host1:9092,host2:9092').",
    )

    parser.add_argument(
        "kafka_group",
        type=str,
        help="Kafka consumer group ID (e.g. nexus-writer).",
    )

    parser.add_argument(
        "kafka_topic",
        type=str,
        help="Kafka topic to subscribe to (e.g. bluesky.documents)",
    )


def run(ns: argparse.Namespace) -> None:
    """Run the Kafka dispatcher from parsed CLI args."""
    LOGGER.info("Starting kafka dispatcher.")
    run_kafka_dispatcher(ns.root_output_directory, ns.kafka_brokers, ns.kafka_group, ns.kafka_topic)
