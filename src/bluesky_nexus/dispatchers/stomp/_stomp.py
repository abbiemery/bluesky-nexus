"""STOMP-based dispatcher service for Bluesky NeXus writing.

This module implements the STOMP backend for the ``bluesky_nexus.HdfWriterCallback`` service.
It consumes Bluesky documents from a STOMP broker (e.g. RabbitMQ or ActiveMQ) and forwards
them to :class:`HdfWriterCallback`, which produces NeXus-compatible HDF5 files.

Messages are expected to be JSON objects with ``name`` and ``doc`` keys, which is the shape
blueapi publishes its data events in, e.g::

    {"name": "start", "doc": {...}, "task_id": "..."}

Any other message on the topic (e.g. blueapi worker or progress events) is ignored.

Note: this module purposefully doesn't use ``from __future__ import annotations``.
``bluesky-stomp`` deserializes messages using the type annotation of the listener,
which must be a real type rather than a string.
"""

import signal
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from bluesky_nexus.callbacks import BaseCallback, HdfWriterCallback
from bluesky_nexus.logger import LOGGER

DEFAULT_STOMP_TOPIC = "public.worker.event"
"""The topic blueapi publishes its worker, progress and data events to."""

_DOCUMENT_NAMES = frozenset(
    {"start", "descriptor", "event", "event_page", "stop", "resource", "datum", "datum_page"}
)


def make_document_listener(
    writer: BaseCallback,
) -> Callable[[dict[str, Any], Any], None]:
    """Make a ``bluesky-stomp`` listener which forwards bluesky documents to ``writer``.

    The listener's message annotation, ``dict[str, Any]``, tells ``bluesky-stomp``
    to deserialize each message body from JSON into a dictionary.
    """

    def on_message(message: dict[str, Any], context: Any) -> None:
        name = message.get("name")
        doc = message.get("doc")
        if name not in _DOCUMENT_NAMES or not isinstance(doc, dict):
            # Not a bluesky document, e.g. a blueapi worker or progress event.
            return
        writer(name, doc)  # type: ignore[arg-type]

    return on_message


def run_stomp_dispatcher(
    root_output_directory: Path,
    stomp_host: str,
    stomp_port: int,
    stomp_topic: str = DEFAULT_STOMP_TOPIC,
    username: str | None = None,
    password: str | None = None,
) -> None:
    """Start a STOMP subscriber which writes a NeXus file for every bluesky run.

    Runs until interrupted with ``SIGINT`` or ``SIGTERM``.

    Parameters
    ----------
    root_output_directory : pathlib.Path
        The root directory that the nexus writer should write files to.
    stomp_host : str
        Host name of the STOMP broker.
    stomp_port : int
        STOMP port of the broker, e.g ``61613``.
    stomp_topic : str
        The topic to subscribe to, defaults to blueapi's ``public.worker.event``.
    username : str | None
        Username for the broker, if it requires authentication.
    password : str | None
        Password for the broker, if it requires authentication.
    """
    try:
        from bluesky_stomp.messaging import StompClient
        from bluesky_stomp.models import BasicAuthentication, Broker, MessageTopic
    except Exception as exception:
        raise RuntimeError(
            "Could not import `bluesky_stomp`. Did you install `bluesky-nexus[stomp]`?"
        ) from exception

    if (username is None) != (password is None):
        raise ValueError("Both a username and password are required for STOMP authentication.")

    writer = HdfWriterCallback(root_output_directory)

    auth = (
        BasicAuthentication(username=username, password=password)  # type: ignore[arg-type]
        if username is not None
        else None
    )
    client = StompClient.for_broker(Broker(host=stomp_host, port=stomp_port, auth=auth))

    def log_error(exception: Exception) -> None:
        LOGGER.error("Failed to process STOMP message.", exc_info=exception)

    # Subscriptions made before connecting are applied on connection, and
    # re-applied by bluesky-stomp if the connection drops and is re-established.
    client.subscribe(
        MessageTopic(name=stomp_topic), make_document_listener(writer), on_error=log_error
    )

    stop = threading.Event()
    if threading.current_thread() is threading.main_thread():
        for signal_number in (signal.SIGINT, signal.SIGTERM):
            signal.signal(signal_number, lambda *_: stop.set())

    LOGGER.info(
        "Connecting to STOMP broker %s:%s, topic '%s'.", stomp_host, stomp_port, stomp_topic
    )
    client.connect()
    LOGGER.info("STOMP dispatcher ready. Send SIGINT or SIGTERM to stop.")

    try:
        stop.wait()
    finally:
        LOGGER.warning("Shutdown requested, disconnecting from STOMP broker.")
        try:
            client.disconnect()
        except Exception:
            LOGGER.exception("Error disconnecting from the STOMP broker cleanly.")
    LOGGER.info("STOMP dispatcher stopped.")
