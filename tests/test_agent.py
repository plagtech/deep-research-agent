"""Tests for Deep Research Agent."""

import pytest

from deep_research.tools import (
    RESEARCH_TOOLS,
    get_tool_by_name,
    tool_names,
    tools_as_llm_schema,
)
from deep_research.agent import ResearchAgent, ResearchMode, ResearchResult
from deep_research.formatter import OutputFormat, render
from deep_research.x402 import X402Client, GATEWAY_BASE


class TestTools:
    def test_tool_count(self):
        assert len(RESEARCH_TOOLS) == 26

    def test_all_tools_have_endpoints(self):
        for t in RESEARCH_TOOLS:
            assert t.endpoint.startswith("/api/v1/"), f"{t.name} has bad endpoint: {t.endpoint}"

    def test_unique_names(self):
        names = tool_names()
        assert len(names) == len(set(names)), "Duplicate tool names found"

    def test_unique_endpoints(self):
        endpoints = [t.endpoint for t in RESEARCH_TOOLS]
        assert len(endpoints) == len(set(endpoints)), "Duplicate endpoints found"

    def test_get_tool_by_name(self):
        tool = get_tool_by_name("web_search")
        assert tool is not None
        assert tool.endpoint == "/api/v1/search/web"

    def test_get_tool_by_name_missing(self):
        assert get_tool_by_name("nonexistent") is None

    def test_llm_schema_format(self):
        schema = tools_as_llm_schema()
        assert len(schema) == 26
        for entry in schema:
            assert entry["type"] == "function"
            assert "name" in entry["function"]
            assert "description" in entry["function"]
            assert "parameters" in entry["function"]

    def test_all_tools_have_cost_hints(self):
        for t in RESEARCH_TOOLS:
            assert t.cost_hint.startswith("$"), f"{t.name} missing cost hint"

    def test_all_tools_have_valid_methods(self):
        for t in RESEARCH_TOOLS:
            assert t.method in ("GET", "POST"), f"{t.name} has invalid method: {t.method}"


class TestAgent:
    def test_default_model(self):
        agent = ResearchAgent()
        assert "claude" in agent.model or agent.model != ""

    def test_modes(self):
        for mode in ResearchMode:
            agent = ResearchAgent(mode=mode)
            assert agent.mode == mode

    def test_custom_model(self):
        agent = ResearchAgent(model="gpt-4o")
        assert agent.model == "gpt-4o"


class TestX402Client:
    def test_default_gateway(self):
        client = X402Client()
        assert client.gateway_url == GATEWAY_BASE

    def test_custom_gateway(self):
        client = X402Client(gateway_url="https://custom.gateway.com")
        assert client.gateway_url == "https://custom.gateway.com"


class TestFormatter:
    def test_markdown_output(self):
        result = ResearchResult(
            query="test query",
            mode="deep",
            answer="Test answer with **bold** text.",
            tool_calls_made=5,
            total_cost_estimate="$0.015",
        )
        md = render(result, OutputFormat.MARKDOWN)
        assert "# Research: test query" in md
        assert "Deep Research Agent" in md

    def test_json_output(self):
        result = ResearchResult(
            query="test",
            mode="quick",
            answer="answer",
            tool_calls_made=1,
            total_cost_estimate="$0.002",
        )
        json_out = render(result, OutputFormat.JSON)
        assert '"query": "test"' in json_out

    def test_plain_output(self):
        result = ResearchResult(
            query="test",
            mode="quick",
            answer="plain answer",
            tool_calls_made=1,
            total_cost_estimate="$0.002",
        )
        plain = render(result, OutputFormat.PLAIN)
        assert "QUERY: test" in plain
        assert "plain answer" in plain
