import pytest

from app.orchestrator import ToolCallLimiter, _build_scoped_tools, run_research


@pytest.mark.asyncio
async def test_run_research_rejects_short_question():
    with pytest.raises(ValueError):
        await run_research("short", approved_to_save=False)


def test_unapproved_tools_exclude_save_report():
    tools = _build_scoped_tools(approved_to_save=False, limiter=ToolCallLimiter(8))
    tool_names = [t.metadata.name for t in tools]
    assert "save_report" not in tool_names
    assert "knowledge_base_search" in tool_names
    assert "record_audit_event" in tool_names


def test_approved_tools_include_save_report():
    tools = _build_scoped_tools(approved_to_save=True, limiter=ToolCallLimiter(8))
    tool_names = [t.metadata.name for t in tools]
    assert "save_report" in tool_names