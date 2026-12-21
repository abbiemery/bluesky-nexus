import argparse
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
from bluesky_nexus.dispatchers.stomp import _cli, make_document_listener, run_stomp_dispatcher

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


DIR_ENV = _cli.ROOT_OUTPUT_DIRECTORY_ENV_VAR
HOST_ENV = _cli.STOMP_HOST_ENV_VAR
PORT_ENV = _cli.STOMP_PORT_ENV_VAR
FULL_ENV = {DIR_ENV: "/env-data", HOST_ENV: "env-broker", PORT_ENV: "61614"}
FULL_ARGS = ("--output-dir", "/data", "--host", "broker", "--port", "61613")


def _parse_cli(*args: str, env: dict[str, str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    _cli.add_cli_args(parser, env={} if env is None else env)
    return parser.parse_args(args)


def test_cli_reads_options() -> None:
    ns = _parse_cli(*FULL_ARGS)
    assert ns.root_output_directory == Path("/data")
    assert ns.stomp_host == "broker"
    assert ns.stomp_port == 61613


def test_cli_falls_back_to_env_vars() -> None:
    ns = _parse_cli(env=FULL_ENV)
    assert ns.root_output_directory == Path("/env-data")
    assert ns.stomp_host == "env-broker"
    assert ns.stomp_port == 61614


def test_cli_options_override_env_vars() -> None:
    ns = _parse_cli(*FULL_ARGS, env=FULL_ENV)
    assert ns.root_output_directory == Path("/data")
    assert ns.stomp_host == "broker"
    assert ns.stomp_port == 61613


def test_cli_mixes_options_and_env_vars() -> None:
    ns = _parse_cli("--host", "broker", "--port", "61613", env={DIR_ENV: "/env-data"})
    assert ns.root_output_directory == Path("/env-data")
    assert ns.stomp_host == "broker"
    assert ns.stomp_port == 61613


def test_cli_output_dir_defaults_to_tmp_nxs_output() -> None:
    ns = _parse_cli("--host", "broker", "--port", "61613")
    assert ns.root_output_directory == Path("/tmp/nxs-output")


def test_run_creates_output_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    output_dir = tmp_path / "nested" / "nxs-output"
    monkeypatch.setattr(_cli, "run_stomp_dispatcher", lambda *args, **kwargs: None)
    _cli.run(
        argparse.Namespace(
            root_output_directory=output_dir,
            stomp_host="broker",
            stomp_port=61613,
            topic="topic",
            username=None,
            password=None,
        )
    )
    assert output_dir.is_dir()


@pytest.mark.parametrize("port", ["0", "65536", "not-a-port"])
def test_cli_rejects_invalid_port_env_var(port: str) -> None:
    with pytest.raises(SystemExit):
        _parse_cli(env={**FULL_ENV, PORT_ENV: port})


@pytest.mark.parametrize("port", ["0", "65536", "not-a-port"])
def test_cli_rejects_invalid_port_option(port: str) -> None:
    with pytest.raises(SystemExit):
        _parse_cli("--port", port, env=FULL_ENV)


@pytest.mark.parametrize(
    ("missing_env_var", "option"),
    [(HOST_ENV, "--host"), (PORT_ENV, "--port")],
)
def test_cli_requires_each_value_from_option_or_env_var(
    capsys: pytest.CaptureFixture[str], missing_env_var: str, option: str
) -> None:
    env = {k: v for k, v in FULL_ENV.items() if k != missing_env_var}
    with pytest.raises(SystemExit):
        _parse_cli(env=env)
    assert option in capsys.readouterr().err


def test_cli_reads_credentials_from_env_vars() -> None:
    ns = _parse_cli(
        *FULL_ARGS,
        env={_cli.STOMP_USERNAME_ENV_VAR: "user", _cli.STOMP_PASSWORD_ENV_VAR: "secret"},
    )
    assert (ns.username, ns.password) == ("user", "secret")


def test_cli_credentials_default_to_none() -> None:
    ns = _parse_cli(*FULL_ARGS)
    assert (ns.username, ns.password) == (None, None)
