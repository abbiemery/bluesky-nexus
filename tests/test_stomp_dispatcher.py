from pathlib import Path
from typing import Any

import pytest
from bluesky import RunEngine
from bluesky import plans as bp
from bluesky_stomp.serdes import (
    deserialize_message,
    determine_callback_deserialization_type,
    serialize_message,
)
from ophyd_async.sim import SimPointDetector

from bluesky_nexus.callbacks import HdfWriterCallback
from bluesky_nexus.dispatchers.stomp import make_document_listener, run_stomp_dispatcher

from . import load_only_generated_nexus_file


class _RecordingCallback:
    def __init__(self) -> None:
        self.received: list[tuple[str, dict]] = []

    def __call__(self, name: str, document: Any) -> None:
        self.received.append((name, document))


def _send_over_the_wire(listener, message: Any) -> None:
    """Round trip ``message`` through the same serialization bluesky-stomp uses
    between blueapi and a subscriber, then call the listener with it."""
    message_type = determine_callback_deserialization_type(listener)
    listener(deserialize_message(serialize_message(message), message_type), None)


def test_listener_deserializes_messages_as_dict() -> None:
    listener = make_document_listener(_RecordingCallback())  # type: ignore[arg-type]
    assert determine_callback_deserialization_type(listener) == dict[str, Any]


@pytest.mark.parametrize(
    "message",
    [
        # blueapi WorkerEvent.
        {"state": "RUNNING", "task_status": None, "errors": [], "warnings": []},
        # blueapi ProgressEvent.
        {"task_id": "abc", "statuses": {}},
        # Not a bluesky document name.
        {"name": "not_a_document", "doc": {}},
        # Document isn't a dictionary.
        {"name": "start", "doc": "not a dictionary"},
    ],
)
def test_listener_ignores_messages_which_are_not_bluesky_documents(message: dict) -> None:
    writer = _RecordingCallback()
    _send_over_the_wire(make_document_listener(writer), message)  # type: ignore[arg-type]
    assert writer.received == []


def test_documents_in_blueapi_data_events_are_written_to_nexus(tmpdir: Path) -> None:
    writer = HdfWriterCallback(tmpdir)
    listener = make_document_listener(writer)

    def publish_like_blueapi(name: str, doc: dict) -> None:
        _send_over_the_wire(listener, {"name": name, "doc": doc, "task_id": "some-task"})

    RE = RunEngine()
    RE.subscribe(publish_like_blueapi)
    RE(bp.count([SimPointDetector(None, name="det")], num=3))

    nexus_file = load_only_generated_nexus_file(tmpdir)
    devices = nexus_file["entry"]["streams"]["primary"]["devices"]
    assert "det" in devices
    assert len(nexus_file["entry"]["streams"]["primary"]["stream_info"]["time"]["time"]) == 3


def test_run_stomp_dispatcher_requires_username_and_password_together(tmpdir: Path) -> None:
    with pytest.raises(ValueError, match="username and password"):
        run_stomp_dispatcher(tmpdir, "localhost", 61613, username="only-a-user")
