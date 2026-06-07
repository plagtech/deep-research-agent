"""Research & Reference + Search/RAG tool definitions.

Each tool maps 1:1 to a live gateway endpoint at gateway.spraay.app.
All endpoints, prices, and HTTP methods pulled directly from the gateway.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolDef:
    """A single research tool backed by a gateway endpoint."""

    name: str
    description: str
    endpoint: str
    method: str  # GET or POST
    parameters: dict[str, Any]
    cost_hint: str = "$0.001"


# ---------------------------------------------------------------------------
# 23 Research & Reference endpoints + 3 Search/RAG = 26 total
# ---------------------------------------------------------------------------

RESEARCH_TOOLS: list[ToolDef] = [
    # ── Search & RAG (3) ──────────────────────────────────────────────────
    ToolDef(
        name="web_search",
        description="Web search powered by Tavily. Returns ranked URLs with snippets. Best for current events, general knowledge, and broad topic exploration.",
        endpoint="/api/v1/search/web",
        method="POST",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
            },
            "required": ["query"],
        },
        cost_hint="$0.02",
    ),
    ToolDef(
        name="web_extract",
        description="Extract clean readable content from one or more URLs. Use after web_search to get full article text from promising results.",
        endpoint="/api/v1/search/extract",
        method="POST",
        parameters={
            "type": "object",
            "properties": {
                "urls": {"type": "array", "items": {"type": "string"}, "description": "URLs to extract content from"},
            },
            "required": ["urls"],
        },
        cost_hint="$0.02",
    ),
    ToolDef(
        name="web_qna",
        description="Question-answering over fresh web results. RAG out of the box — ask a question, get a sourced answer from the live web.",
        endpoint="/api/v1/search/qna",
        method="POST",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language question"},
            },
            "required": ["query"],
        },
        cost_hint="$0.03",
    ),

    # ── Dictionary (3) ────────────────────────────────────────────────────
    ToolDef(
        name="dictionary_define",
        description="Dictionary definition with phonetics and examples. Look up any English word.",
        endpoint="/api/v1/research/dictionary/define",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "word": {"type": "string", "description": "Word to define"},
            },
            "required": ["word"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="dictionary_synonyms",
        description="Synonyms and antonyms for a word. Useful for expanding search queries or finding related terms.",
        endpoint="/api/v1/research/dictionary/synonyms",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "word": {"type": "string", "description": "Word to look up synonyms for"},
            },
            "required": ["word"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="dictionary_phonetics",
        description="Phonetic transcription and audio URL for a word.",
        endpoint="/api/v1/research/dictionary/phonetics",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "word": {"type": "string", "description": "Word to get phonetics for"},
            },
            "required": ["word"],
        },
        cost_hint="$0.001",
    ),

    # ── Academic Papers — OpenAlex (5) ────────────────────────────────────
    ToolDef(
        name="papers_search",
        description="Search 250M+ academic papers via OpenAlex (CC0). Returns titles, abstracts, authors, citations, DOIs. Best for academic and scientific research.",
        endpoint="/api/v1/research/papers/search",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Academic search query"},
            },
            "required": ["query"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="papers_by_doi",
        description="Get full paper metadata by DOI via OpenAlex. Use when you have a specific DOI and need title, abstract, authors, citations.",
        endpoint="/api/v1/research/papers/by-doi",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "doi": {"type": "string", "description": "DOI identifier (e.g. 10.1038/s41586-021-03819-2)"},
            },
            "required": ["doi"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="papers_by_author",
        description="Find papers by author name or ORCID via OpenAlex. Use to explore a researcher's body of work.",
        endpoint="/api/v1/research/papers/by-author",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "author": {"type": "string", "description": "Author name or ORCID ID"},
            },
            "required": ["author"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="papers_citations",
        description="Citation graph for a paper — cited-by count and list of references. Use to trace influence and find related work.",
        endpoint="/api/v1/research/papers/citations",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "doi": {"type": "string", "description": "DOI of the paper to get citations for"},
            },
            "required": ["doi"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="papers_trending",
        description="Trending academic papers by topic in the last N days. Discover what's hot in any research field.",
        endpoint="/api/v1/research/papers/trending",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Research topic to find trending papers for"},
                "days": {"type": "integer", "description": "Number of days to look back", "default": 7},
            },
            "required": ["topic"],
        },
        cost_hint="$0.002",
    ),

    # ── Preprints — arXiv (3) ─────────────────────────────────────────────
    ToolDef(
        name="preprints_search",
        description="Search arXiv preprints by keyword and category. Covers physics, math, CS, biology, finance, and more.",
        endpoint="/api/v1/research/preprints/search",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query for arXiv"},
                "category": {"type": "string", "description": "arXiv category (cs.AI, cs.CR, q-fin, math, etc.)"},
            },
            "required": ["query"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="preprints_by_id",
        description="Get arXiv preprint metadata by ID (e.g. 2301.07041). Returns title, abstract, authors, PDF link.",
        endpoint="/api/v1/research/preprints/by-id",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "arXiv paper ID (e.g. 2301.07041)"},
            },
            "required": ["id"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="preprints_recent",
        description="Latest arXiv preprints by category. Stay current on cutting-edge research in any field.",
        endpoint="/api/v1/research/preprints/recent",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "arXiv category (cs.AI, cs.LG, cs.CR, math.CO, etc.)"},
            },
            "required": ["category"],
        },
        cost_hint="$0.002",
    ),

    # ── Scholarly — Crossref (4) ──────────────────────────────────────────
    ToolDef(
        name="scholarly_by_doi",
        description="Full Crossref metadata for any DOI — publisher, journal, issue, volume, license, funders, references.",
        endpoint="/api/v1/research/scholarly/by-doi",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "doi": {"type": "string", "description": "DOI identifier"},
            },
            "required": ["doi"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="scholarly_search",
        description="Search 150M+ works via Crossref (CC0). Broader than OpenAlex — covers books, conference papers, datasets, and more.",
        endpoint="/api/v1/research/scholarly/search",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
            },
            "required": ["query"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="scholarly_citations_count",
        description="Citation count and reference list for a DOI via Crossref. Quick way to gauge a paper's impact.",
        endpoint="/api/v1/research/scholarly/citations-count",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "doi": {"type": "string", "description": "DOI to get citation count for"},
            },
            "required": ["doi"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="scholarly_journal_info",
        description="Journal metadata by ISSN — publisher, subjects, DOAJ status, impact metrics.",
        endpoint="/api/v1/research/scholarly/journal-info",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "issn": {"type": "string", "description": "ISSN of the journal"},
            },
            "required": ["issn"],
        },
        cost_hint="$0.001",
    ),

    # ── Chemistry — PubChem (3) ───────────────────────────────────────────
    ToolDef(
        name="chemistry_compound",
        description="PubChem compound lookup by name, formula, or CID. Returns structure, properties, and identifiers.",
        endpoint="/api/v1/research/chemistry/compound",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Compound name, formula, or PubChem CID"},
            },
            "required": ["query"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="chemistry_similarity",
        description="Find structurally similar compounds in PubChem. Useful for drug discovery and chemical research.",
        endpoint="/api/v1/research/chemistry/similarity",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "cid": {"type": "string", "description": "PubChem CID to find similar compounds for"},
            },
            "required": ["cid"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="chemistry_bioactivity",
        description="Biological assay results for a PubChem compound. Activity data from bioassays — targets, potency, outcomes.",
        endpoint="/api/v1/research/chemistry/bioactivity",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "cid": {"type": "string", "description": "PubChem CID to get bioactivity for"},
            },
            "required": ["cid"],
        },
        cost_hint="$0.002",
    ),

    # ── Biomedical — PubMed (3) ───────────────────────────────────────────
    ToolDef(
        name="biomedical_search",
        description="Search 36M+ biomedical papers in PubMed. Covers medicine, biology, pharmacology, public health, and more.",
        endpoint="/api/v1/research/biomedical/search",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Biomedical search query"},
            },
            "required": ["query"],
        },
        cost_hint="$0.002",
    ),
    ToolDef(
        name="biomedical_by_pmid",
        description="Paper metadata by PubMed ID (PMID). Returns title, abstract, authors, journal, MeSH terms.",
        endpoint="/api/v1/research/biomedical/by-pmid",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "pmid": {"type": "string", "description": "PubMed ID"},
            },
            "required": ["pmid"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="biomedical_related",
        description="Related articles for a PubMed ID. PubMed's algorithm finds conceptually similar papers.",
        endpoint="/api/v1/research/biomedical/related",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "pmid": {"type": "string", "description": "PubMed ID to find related articles for"},
            },
            "required": ["pmid"],
        },
        cost_hint="$0.002",
    ),

    # ── Demographics (2) ──────────────────────────────────────────────────
    ToolDef(
        name="demographics_census",
        description="US Census data by state, county, or zip code. Population, income, education, housing, and more.",
        endpoint="/api/v1/research/demographics/census",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "State name, county, or zip code"},
            },
            "required": ["location"],
        },
        cost_hint="$0.001",
    ),
    ToolDef(
        name="demographics_datasets",
        description="Search Data.gov datasets by keyword. Find open government data on any topic.",
        endpoint="/api/v1/research/demographics/datasets",
        method="GET",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Dataset search query"},
            },
            "required": ["query"],
        },
        cost_hint="$0.001",
    ),
]


def get_tool_by_name(name: str) -> ToolDef | None:
    """Look up a tool definition by name."""
    for t in RESEARCH_TOOLS:
        if t.name == name:
            return t
    return None


def tools_as_llm_schema() -> list[dict[str, Any]]:
    """Convert all tools to the OpenAI-style function-calling schema
    understood by litellm (and therefore every supported LLM provider).
    """
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": f"{t.description} [Cost: ~{t.cost_hint} USDC per call via x402]",
                "parameters": t.parameters,
            },
        }
        for t in RESEARCH_TOOLS
    ]


def tool_names() -> list[str]:
    return [t.name for t in RESEARCH_TOOLS]
