"""Deep research with streaming progress and Markdown export."""

import asyncio

from deep_research.agent import ResearchAgent, ResearchMode
from deep_research.formatter import OutputFormat, render


async def main():
    agent = ResearchAgent(
        mode=ResearchMode.DEEP,
        model="claude-sonnet-4-20250514",
    )

    # Stream progress to terminal
    print("Starting deep research...\n")

    async for event in agent.research_stream(
        "What are the most promising zero-knowledge proof systems in 2026? "
        "Compare their approaches, performance benchmarks, and ecosystem adoption."
    ):
        print(event, end="", flush=True)

    # Batch mode with Markdown export
    result = await agent.research(
        "Comprehensive analysis of the L2 scaling landscape: "
        "Optimistic rollups vs ZK rollups vs Validium vs Optimium."
    )

    md = render(result, OutputFormat.MARKDOWN)
    with open("l2_report.md", "w") as f:
        f.write(md)
    print(f"\nSaved report to l2_report.md")

    await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
