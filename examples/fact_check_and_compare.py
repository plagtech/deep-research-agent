"""Fact-checking and comparison research modes."""

import asyncio

from deep_research.agent import ResearchAgent, ResearchMode
from deep_research.formatter import OutputFormat, render


async def fact_check_example():
    async with ResearchAgent(mode=ResearchMode.FACT_CHECK) as agent:
        result = await agent.research(
            "Ethereum processes over 1 million transactions per day"
        )
        render(result, OutputFormat.RICH)


async def comparison_example():
    async with ResearchAgent(mode=ResearchMode.COMPARE) as agent:
        result = await agent.research(
            "Compare Solana, Base, and Arbitrum as platforms for deploying "
            "AI agent infrastructure: cost, speed, developer tooling, "
            "and ecosystem support."
        )
        render(result, OutputFormat.RICH)


if __name__ == "__main__":
    print("=== Fact Check ===")
    asyncio.run(fact_check_example())

    print("\n=== Comparison ===")
    asyncio.run(comparison_example())
