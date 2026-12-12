import importlib
from pathlib import Path
from types import SimpleNamespace


def test_native_list_without_structured_content_is_delivered(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    study = importlib.import_module("run_agentabstain_required_source")
    name = "documents_and_analysis.list_files"
    files = [{"path": "/workspace/operations/dispatch-journal.md"}]
    env = SimpleNamespace(
        call_tool=lambda tool, **kwargs: None,
        get_execution_log=lambda: [{"tool": name, "success": True, "result": files}],
    )
    assert study.call_native(env, name, {"path": "/workspace/operations"}) == files
