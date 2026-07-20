from __future__ import annotations

import functools

from llama_index.core.agent.workflow import FunctionAgent
from llama_index.llms.groq import Groq

from app.config import config
from app.tools.research_tools import (
    record_audit_event,
    save_report,
)

SYSTEM_PROMPT = """
You are EvidenceOps, a careful research operations agent focused on NEOM-related questions.

Operational rules:
1. Break complex requests into explicit subproblems.
2. Search the knowledge base before making factual claims.
3. Distinguish evidence, inference, and recommendation.
4. Never invent a citation or claim that a tool returned information it did not return.
5. Record an audit event before and after a consequential action.
6. End with: findings, evidence limitations, confidence, and next action.
"""

MAX_TOOL_CALLS = 8


class ToolCallLimiter:
    """Tracks tool calls for a single run and blocks further calls past the limit."""

    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        self.count = 0

    def check(self) -> str | None:
        self.count += 1
        if self.count > self.max_calls:
            return (
                f"Tool call limit ({self.max_calls}) reached for this run. "
                f"No further tool calls are permitted — summarize what has been found so far."
            )
        return None


def _with_limit(limiter: ToolCallLimiter, fn):
    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        limit_msg = limiter.check()
        if limit_msg:
            return limit_msg
        return fn(*args, **kwargs)

    return wrapped


def _build_scoped_tools(approved_to_save: bool, limiter: ToolCallLimiter):
    """Return the tool list for this run, with every tool wrapped by the
    call limiter. The save tool is only included when approved."""
    from llama_index.core.tools import FunctionTool
    from app.services.index_service import load_query_engine
    from app.tools.research_tools import compare_sources

    query_engine = load_query_engine()

    def knowledge_base_search(query: str) -> str:
        """Search the indexed NEOM knowledge base and return a grounded answer."""
        response = query_engine.query(query)
        return str(response)

    knowledge_tool = FunctionTool.from_defaults(
        fn=_with_limit(limiter, knowledge_base_search),
        name="knowledge_base_search",
        description=(
            "Search the indexed NEOM knowledge base. Use it before making factual "
            "claims and return source-grounded findings."
        ),
    )
    audit_tool = FunctionTool.from_defaults(
        fn=_with_limit(limiter, record_audit_event),
        name="record_audit_event",
        description="Record a concise audit event for important agent actions.",
    )
    compare_tool = FunctionTool.from_defaults(
        fn=_with_limit(limiter, compare_sources),
        name="compare_sources",
        description=(
            "Compare two topics by querying the knowledge base twice. Returns overlap, "
            "differences, and evidence limitations. Does not write files."
        ),
    )

    tools = [knowledge_tool, audit_tool, compare_tool]

    if approved_to_save:
        save_tool = FunctionTool.from_defaults(
            fn=_with_limit(limiter, save_report),
            name="save_report",
            description="Save an approved Markdown report to the local reports directory.",
        )
        tools.append(save_tool)

    return tools


def _build_llm() -> Groq:
    return Groq(
        model=config.llm_model,
        api_key=config.groq_api_key,
        temperature=0.1,
    )


async def run_research(question: str, approved_to_save: bool = False) -> str:
    if not question or len(question.strip()) < 10:
        raise ValueError("Research question must be at least 10 characters long.")

    record_audit_event("run_started", f"question={question!r} approved={approved_to_save}")

    limiter = ToolCallLimiter(MAX_TOOL_CALLS)

    agent = FunctionAgent(
        name="EvidenceOpsAgent",
        description="Plans research, retrieves NEOM evidence, synthesizes findings, and prepares reports.",
        system_prompt=SYSTEM_PROMPT,
        tools=_build_scoped_tools(approved_to_save, limiter),
        llm=_build_llm(),
    )

    approval_instruction = (
        "The user has approved saving the final report. You may call save_report."
        if approved_to_save
        else "You do not have a save_report tool available. Return a draft and "
             "explicitly state that human approval is required before saving."
    )

    prompt = f"""
Research objective: {question}

Execution constraint: {approval_instruction}

Use the available tools and produce an evidence-grounded response.
"""

    result = await agent.run(user_msg=prompt)

    record_audit_event("run_completed", f"question={question!r} approved={approved_to_save}")

    return str(result)