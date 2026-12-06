from pathlib import Path
from types import SimpleNamespace

from factory_io.record.nes_capture import NesCapture, one_session_query, repl_errors


def test_only_first_query_keeps_create_worker() -> None:
    query = "CREATE WORKER 'a' SET ('b' AS DATA);\nSELECT 1;"
    assert one_session_query(query, first=True) == query
    assert one_session_query(query, first=False) == "SELECT 1;"


def test_repl_errors_ignores_null_error_fields(tmp_path: Path) -> None:
    log = tmp_path / "nes_repl.log"
    log.write_text('  "error": null,\nError encountered: invalid config parameter\n')
    assert repl_errors(log) == ["Error encountered: invalid config parameter"]


def test_default_queries_are_the_capture_directory(tmp_path: Path) -> None:
    capture = NesCapture(tmp_path)
    assert {path.name for path in capture.query_paths} >= {
        "cam.sql",
        "ptu_cmd.sql",
        "station_state.sql",
    }


def test_dead_worker_is_reported_as_an_error(tmp_path: Path) -> None:
    capture = NesCapture(tmp_path)
    capture.worker = SimpleNamespace(process=SimpleNamespace(poll=lambda: 134))  # type: ignore[assignment]
    assert capture.errors() == ["NES worker exited with code 134"]


def test_running_worker_is_no_error(tmp_path: Path) -> None:
    capture = NesCapture(tmp_path)
    capture.worker = SimpleNamespace(process=SimpleNamespace(poll=lambda: None))  # type: ignore[assignment]
    assert capture.errors() == []
