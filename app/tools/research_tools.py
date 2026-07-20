from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from llama_index.core.tools import FunctionTool, QueryEngineTool

from app.services.index_service import load_query_engine


def save_report(title: str, content: str) -> str:
    """Save an approved Markdown report to the local reports directory."""
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)

    safe_name = "".join(
        ch for ch in title.lower().replace(" ", "_") if ch.isalnum() or ch == "_"
    )
    path = reports_dir / f"{safe_name[:60] or 'report'}.md"
    path.write_text(content, encoding="utf-8")
    return f"Report saved to {path}"


def record_audit_event(action: str, detail: str) -> str:
    """Record a concise audit event for important agent actions."""
    log_path = Path("reports/audit_log.jsonl")
    log_path.parent.mkdir(exist_ok=True)

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "detail": detail,
    }
    with log_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")
    return "Audit event recorded."


def compare_sources(topic_a: str, topic_b: str) -> str:
    """Query the knowledge base twice for two topics and return a structured
    comparison with overlap, differences, and evidence limitations.
    Does not write any files."""
    query_engine = load_query_engine()

    response_a = query_engine.query(topic_a)
    response_b = query_engine.query(topic_b)

    sources_a = {n.metadata.get("file_name", "unknown") for n in response_a.source_nodes}
    sources_b = {n.metadata.get("file_name", "unknown") for n in response_b.source_nodes}

    overlap_sources = sources_a & sources_b
    only_a = sources_a - sources_b
    only_b = sources_b - sources_a

    comparison = {
        "topic_a": topic_a,
        "findings_a": str(response_a),
        "sources_a": sorted(sources_a),
        "topic_b": topic_b,
        "findings_b": str(response_b),
        "sources_b": sorted(sources_b),
        "overlapping_sources": sorted(overlap_sources),
        "sources_only_in_a": sorted(only_a),
        "sources_only_in_b": sorted(only_b),
        "evidence_limitation": (
            "Comparison is limited to the indexed NEOM documents; "
            "topics without matching source_nodes should be treated as unverified."
        ),
    }
    return json.dumps(comparison, ensure_ascii=False, indent=2)


def build_tools():
    query_engine = load_query_engine()

    knowledge_tool = QueryEngineTool.from_defaults(
        query_engine=query_engine,
        name="knowledge_base_search",
        description=(
            "Search the indexed NEOM knowledge base. Use it before making factual "
            "claims and return source-grounded findings."
        ),
    )

    save_tool = FunctionTool.from_defaults(
        fn=save_report,
        name="save_report",
        description="Save an approved Markdown report to the local reports directory.",
    )

    audit_tool = FunctionTool.from_defaults(
        fn=record_audit_event,
        name="record_audit_event",
        description="Record a concise audit event for important agent actions.",
    )

    compare_tool = FunctionTool.from_defaults(
        fn=compare_sources,
        name="compare_sources",
        description=(
            "Compare two topics by querying the knowledge base twice. Returns overlap, "
            "differences, and evidence limitations. Does not write files."
        ),
    )

    return [knowledge_tool, save_tool, audit_tool, compare_tool]