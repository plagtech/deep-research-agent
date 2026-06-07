"""CLI entry point — ``deep-research``."""

from __future__ import annotations

import asyncio

import click
from dotenv import load_dotenv
from rich.console import Console

from deep_research.agent import ResearchAgent, ResearchMode
from deep_research.formatter import OutputFormat, render, stream_progress

load_dotenv()
console = Console()

BANNER = r"""
[cyan]
  ___                  ___                          _
 |   \ ___ ___ _ __   | _ \___ ___ ___ __ _ _ _ __| |_
 | |) / -_) -_) '_ \  |   / -_|_-</ -_) _` | '_/ _| ' \
 |___/\___\___| .__/  |_|_\___/__/\___\__,_|_| \__|_||_|
              |_|
[/cyan]
[dim]  26-tool autonomous research agent · academic · scientific · web[/dim]
[dim]  https://github.com/plagtech/deep-research-agent[/dim]
"""


@click.group()
def main() -> None:
    """Deep Research Agent — autonomous multi-domain research via x402 micropayments.

    \b
    Commands:
      run       Execute a research query
      tools     List all available research tools
      config    Show current configuration
    """


@main.command()
@click.argument("query")
@click.option(
    "-m", "--mode",
    type=click.Choice(["quick", "deep", "fact-check", "compare"]),
    default="deep",
    help="Research mode — controls depth and strategy.",
)
@click.option(
    "-o", "--output",
    type=click.Choice(["rich", "markdown", "json", "plain"]),
    default="rich",
    help="Output format.",
)
@click.option(
    "--model",
    default=None,
    envvar="RESEARCH_MODEL",
    help="LLM model (litellm format). Default: claude-sonnet-4-20250514",
)
@click.option("--max-iterations", default=20, help="Max tool-calling iterations.")
@click.option("--save", default=None, help="Save output to file.")
@click.option("--stream/--no-stream", default=True, help="Stream progress to terminal.")
def run(
    query: str,
    mode: str,
    output: str,
    model: str | None,
    max_iterations: int,
    save: str | None,
    stream: bool,
) -> None:
    """Execute a research query.

    \b
    Examples:
      deep-research run "What is the current state of restaking on Ethereum?"
      deep-research run --mode quick "Who founded Anthropic?"
      deep-research run --mode fact-check "Bitcoin processes 7 TPS"
      deep-research run --mode compare "Optimism vs Arbitrum vs Base"
      deep-research run --output markdown --save report.md "L2 scaling landscape"

    \b
    Configuration (env vars or .env file):
      RESEARCH_MODEL        LLM model string (default: claude-sonnet-4-20250514)
      RESEARCH_API_KEY      Subscription API key (bypasses x402)
      RESEARCH_WALLET_KEY   Private key for x402 auto-pay
      RESEARCH_GATEWAY_URL  Gateway URL (default: https://gateway.spraay.app)
      RESEARCH_NETWORK      Payment chain (default: base)
      ANTHROPIC_API_KEY     Required when using Claude models
      OPENAI_API_KEY        Required when using OpenAI models
    """
    if output == "rich":
        console.print(BANNER)

    research_mode = ResearchMode(mode)
    output_format = OutputFormat(output)

    asyncio.run(
        _run_research(
            query=query,
            mode=research_mode,
            output_format=output_format,
            model=model,
            max_iterations=max_iterations,
            save_path=save,
            stream=stream,
        )
    )


@main.command()
def tools() -> None:
    """List all available research tools and their costs."""
    from deep_research.tools import RESEARCH_TOOLS

    console.print("\n[bold cyan]Deep Research — Available Tools[/bold cyan]\n")
    console.print(f"[dim]{len(RESEARCH_TOOLS)} endpoints available via x402 gateway[/dim]\n")

    for i, t in enumerate(RESEARCH_TOOLS, 1):
        console.print(
            f"  [bold]{i:2d}.[/bold] [green]{t.name:<22}[/green] {t.cost_hint:<8} {t.description[:80]}"
        )

    console.print(f"\n[dim]Gateway: https://gateway.spraay.app[/dim]\n")


@main.command()
def config() -> None:
    """Show current configuration."""
    import os

    console.print("\n[bold cyan]Deep Research — Configuration[/bold cyan]\n")

    keys = [
        ("RESEARCH_MODEL", "claude-sonnet-4-20250514"),
        ("RESEARCH_GATEWAY_URL", "https://gateway.spraay.app"),
        ("RESEARCH_NETWORK", "base"),
        ("RESEARCH_API_KEY", None),
        ("RESEARCH_WALLET_KEY", None),
        ("ANTHROPIC_API_KEY", None),
        ("OPENAI_API_KEY", None),
    ]

    for key, default in keys:
        val = os.getenv(key)
        if val:
            if "KEY" in key or "WALLET" in key:
                display = val[:8] + "..." + val[-4:]
            else:
                display = val
            console.print(f"  [green]✓[/green] {key}: {display}")
        elif default:
            console.print(f"  [yellow]○[/yellow] {key}: {default} [dim](default)[/dim]")
        else:
            console.print(f"  [red]✗[/red] {key}: [dim]not set[/dim]")

    console.print()


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

async def _run_research(
    query: str,
    mode: ResearchMode,
    output_format: OutputFormat,
    model: str | None,
    max_iterations: int,
    save_path: str | None,
    stream: bool,
) -> None:
    """Execute a research session."""
    agent_kwargs: dict = {
        "mode": mode,
        "max_iterations": max_iterations,
    }
    if model:
        agent_kwargs["model"] = model

    async with ResearchAgent(**agent_kwargs) as agent:
        if stream and output_format == OutputFormat.RICH:
            console.print(f"\n[bold]Researching:[/bold] {query}")
            console.print(f"[dim]Mode: {mode.value} · Model: {agent.model}[/dim]\n")

            final_text = ""
            async for event in agent.research_stream(query):
                if event.startswith("\n🔧") or event.startswith(" ✅"):
                    stream_progress(event)
                else:
                    final_text = event

            from deep_research.agent import ResearchResult

            result = ResearchResult(
                query=query,
                mode=mode.value,
                answer=final_text,
                tool_calls_made=agent._tool_call_count,
                total_cost_estimate=f"${agent._cost_accumulator:.4f}",
            )
        else:
            result = await agent.research(query)

        output_text = render(result, output_format)

        if output_format != OutputFormat.RICH and output_text:
            click.echo(output_text)

        if save_path:
            with open(save_path, "w") as f:
                if output_format == OutputFormat.JSON:
                    f.write(output_text)
                elif output_format == OutputFormat.MARKDOWN:
                    f.write(output_text)
                else:
                    f.write(output_text or result.answer)
            console.print(f"\n[green]✓[/green] Saved to {save_path}")


if __name__ == "__main__":
    main()
