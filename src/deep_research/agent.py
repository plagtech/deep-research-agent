"""Core research agent — orchestrates LLM + x402 tool calls."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator

import litellm
from pydantic import BaseModel

from deep_research.tools import RESEARCH_TOOLS, get_tool_by_name, tools_as_llm_schema
from deep_research.x402 import X402Client


# ---------------------------------------------------------------------------
# Research modes
# ---------------------------------------------------------------------------

class ResearchMode(str, Enum):
    QUICK = "quick"          # 1-3 tool calls, fast answer
    DEEP = "deep"            # Multi-pass, iterative, thorough
    FACT_CHECK = "fact-check" # Claim verification workflow
    COMPARE = "compare"      # Structured side-by-side comparison


# ---------------------------------------------------------------------------
# Result models
# ---------------------------------------------------------------------------

class SourceReference(BaseModel):
    title: str = ""
    url: str = ""
    snippet: str = ""
    credibility: str = ""


class ResearchResult(BaseModel):
    query: str
    mode: str
    answer: str
    sources: list[SourceReference] = []
    tool_calls_made: int = 0
    total_cost_estimate: str = "$0.00"
    follow_up_questions: list[str] = []


# ---------------------------------------------------------------------------
# System prompts per mode
# ---------------------------------------------------------------------------

SYSTEM_BASE = """\
You are the Deep Research Agent — an autonomous research assistant with \
access to 26 specialized tools across academic, scientific, and web domains.

You have access to {tool_count} research tools across these domains:
- **Search/RAG**: web_search, web_extract, web_qna — live web search and Q&A
- **Dictionary**: definitions, synonyms, phonetics
- **Academic Papers**: 250M+ papers via OpenAlex — search, by-DOI, by-author, citations, trending
- **Preprints**: arXiv preprints — search, by-ID, recent by category
- **Scholarly**: 150M+ works via Crossref — search, DOI metadata, citation counts, journal info
- **Chemistry**: PubChem compounds, structural similarity, bioactivity assays
- **Biomedical**: 36M+ PubMed papers — search, by-PMID, related articles
- **Demographics**: US Census data, Data.gov datasets

Strategy:
- Start broad with web_search or web_qna, then go deep with domain-specific tools.
- For academic topics, combine papers_search + preprints_search + scholarly_search for coverage.
- Use papers_citations and scholarly_citations_count to trace influence.
- Use web_extract to get full text from promising URLs found via web_search.
- Always cite your sources with DOIs, URLs, or PMIDs when available.

Be cost-aware — each tool call costs real micropayments (USDC on Base). \
Don't make redundant calls, but don't skimp when thoroughness matters.

Current research tools: {tool_list}
"""

MODE_PROMPTS: dict[ResearchMode, str] = {
    ResearchMode.QUICK: (
        "Mode: QUICK RESEARCH. Use 1-3 targeted tool calls max. "
        "Give a concise, well-sourced answer. Prioritize speed."
    ),
    ResearchMode.DEEP: (
        "Mode: DEEP RESEARCH. Be thorough. Use as many tools as needed "
        "(typically 5-15 calls). Search multiple source types, cross-reference "
        "claims, check source credibility, and produce a comprehensive report "
        "with clear sections and full citations."
    ),
    ResearchMode.FACT_CHECK: (
        "Mode: FACT-CHECK. The user wants to verify a specific claim. "
        "Use fact_check first, then cross_reference with at least 3 sources. "
        "Check source_credibility for each. Deliver a clear verdict: "
        "TRUE / FALSE / PARTIALLY TRUE / UNVERIFIABLE with evidence."
    ),
    ResearchMode.COMPARE: (
        "Mode: COMPARISON. The user wants a structured comparison. "
        "Research each topic independently, then use compare_topics for "
        "structured analysis. Present findings in a clear side-by-side format."
    ),
}


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------

@dataclass
class ResearchAgent:
    """Autonomous research agent that orchestrates LLM reasoning + x402 tools.

    Args:
        model: LiteLLM model string (e.g. "claude-sonnet-4-20250514", "gpt-4o", "groq/llama-3.1-70b-versatile").
        mode: Research depth / strategy.
        max_iterations: Safety cap on tool-calling loops.
        gateway: Pre-configured x402 client (created automatically if omitted).
        verbose: Stream progress events.
    """

    model: str = ""
    mode: ResearchMode = ResearchMode.DEEP
    max_iterations: int = 20
    gateway: X402Client | None = None
    verbose: bool = True
    _messages: list[dict[str, Any]] = field(default_factory=list, repr=False)
    _tool_call_count: int = 0
    _cost_accumulator: float = 0.0

    def __post_init__(self) -> None:
        if not self.model:
            self.model = os.getenv("RESEARCH_MODEL", "claude-sonnet-4-20250514")
        if self.gateway is None:
            self.gateway = X402Client()

    # -- Public API ----------------------------------------------------------

    async def research(self, query: str) -> ResearchResult:
        """Run a full research session and return structured results."""
        self._reset()
        self._build_system_prompt()
        self._messages.append({"role": "user", "content": query})

        # Agentic tool-calling loop
        for _ in range(self.max_iterations):
            response = await self._completion()

            message = response.choices[0].message
            self._messages.append(message.model_dump())

            # If no tool calls, the agent is done
            if not message.tool_calls:
                break

            # Execute each tool call against the gateway
            for tc in message.tool_calls:
                result = await self._execute_tool(tc)
                self._messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result) if isinstance(result, dict) else str(result),
                    }
                )

        return self._build_result(query, message.content or "")

    async def research_stream(self, query: str) -> AsyncIterator[str]:
        """Stream research progress for real-time UI updates."""
        self._reset()
        self._build_system_prompt()
        self._messages.append({"role": "user", "content": query})

        for iteration in range(self.max_iterations):
            response = await self._completion()
            message = response.choices[0].message
            self._messages.append(message.model_dump())

            if not message.tool_calls:
                yield message.content or ""
                break

            for tc in message.tool_calls:
                tool_name = tc.function.name
                yield f"\n🔧 Calling {tool_name}..."
                result = await self._execute_tool(tc)
                self._messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result) if isinstance(result, dict) else str(result),
                    }
                )
                yield f" ✅ Done (call {self._tool_call_count}/{self.max_iterations})\n"

    # -- Internals -----------------------------------------------------------

    def _reset(self) -> None:
        self._messages = []
        self._tool_call_count = 0
        self._cost_accumulator = 0.0

    def _build_system_prompt(self) -> None:
        tool_list = ", ".join(t.name for t in RESEARCH_TOOLS)
        system = SYSTEM_BASE.format(
            tool_count=len(RESEARCH_TOOLS),
            tool_list=tool_list,
        )
        system += "\n\n" + MODE_PROMPTS[self.mode]
        self._messages.insert(0, {"role": "system", "content": system})

    async def _completion(self) -> Any:
        """Call the LLM with current message history + tool schemas."""
        return await litellm.acompletion(
            model=self.model,
            messages=self._messages,
            tools=tools_as_llm_schema(),
            tool_choice="auto",
            temperature=0.1,  # Low temp for research accuracy
            max_tokens=4096,
        )

    async def _execute_tool(self, tool_call: Any) -> dict[str, Any]:
        """Route a tool call to the appropriate gateway endpoint."""
        name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        tool_def = get_tool_by_name(name)

        if not tool_def:
            return {"error": f"Unknown tool: {name}"}

        self._tool_call_count += 1

        try:
            # Parse cost hint to accumulate estimate
            cost_str = tool_def.cost_hint.replace("$", "")
            self._cost_accumulator += float(cost_str)
        except ValueError:
            pass

        try:
            result = await self.gateway.call(tool_def.endpoint, args, method=tool_def.method)
            return result
        except Exception as e:
            return {"error": str(e), "tool": name, "args": args}

    def _build_result(self, query: str, final_answer: str) -> ResearchResult:
        """Package the final answer into a structured result."""
        return ResearchResult(
            query=query,
            mode=self.mode.value,
            answer=final_answer,
            tool_calls_made=self._tool_call_count,
            total_cost_estimate=f"${self._cost_accumulator:.4f}",
            sources=[],  # Populated by the LLM in the answer text
            follow_up_questions=[],
        )

    async def close(self) -> None:
        if self.gateway:
            await self.gateway.close()

    async def __aenter__(self) -> ResearchAgent:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()
