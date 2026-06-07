"""Basic Deep Research Agent usage."""

import asyncio

from deep_research.agent import ResearchAgent, ResearchMode


async def main():
    # Quick mode — fast, 1-3 tool calls
    async with ResearchAgent(mode=ResearchMode.QUICK) as agent:
        result = await agent.research("Who founded Anthropic and when?")

        print(f"Answer: {result.answer}")
        print(f"Tool calls: {result.tool_calls_made}")
        print(f"Est. cost: {result.total_cost_estimate}")


if __name__ == "__main__":
    asyncio.run(main())
