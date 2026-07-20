from pathlib import Path

from app.tools.research_tools import record_audit_event, save_report
import json

from app.tools.research_tools import compare_sources

def test_save_report_creates_markdown_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    message = save_report("Test Report", "# Result")
    assert "saved" in message.lower()
    assert Path("reports/test_report.md").exists()


def test_save_report_sanitizes_filename(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    save_report("../../etc/passwd", "malicious content")
    assert not Path("../../etc/passwd.md").exists()
    files = list(Path("reports").glob("*.md"))
    assert len(files) == 1


def test_record_audit_event_creates_jsonl(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    record_audit_event("test", "tool executed")
    assert Path("reports/audit_log.jsonl").exists()


def test_record_audit_event_appends_multiple_events(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    record_audit_event("test1", "first event")
    record_audit_event("test2", "second event")
    lines = Path("reports/audit_log.jsonl").read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) == 2


def test_compare_sources_returns_valid_json():
    result = compare_sources("THE LINE project", "OXAGON project")
    parsed = json.loads(result)

    assert "topic_a" in parsed
    assert "topic_b" in parsed
    assert "overlapping_sources" in parsed
    assert "evidence_limitation" in parsed


def test_compare_sources_does_not_write_files():
    reports_dir = Path("reports")
    files_before = set(reports_dir.glob("*.md")) if reports_dir.exists() else set()

    compare_sources("NEOM vision", "NEOM location")

    files_after = set(reports_dir.glob("*.md")) if reports_dir.exists() else set()
    assert files_after == files_before