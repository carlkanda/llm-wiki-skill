---
name: llm-wiki
description: >-
  Build and maintain a compounding personal knowledge base (LLM Wiki) containing raw sources, interlinked markdown pages, a schema, an index, and a chronological log. Use this skill when the user wants to ingest new articles/documents, query the knowledge base, or health-check (lint) the wiki structure.
---

# LLM Wiki Specialist

This skill provides instructions for managing an **LLM Wiki**—a persistent, compounding knowledge base that sits between raw source documents and the user. The wiki is a structured collection of markdown files designed to synthesize information incrementally so that knowledge is built up over time rather than re-derived from scratch on every query.

## Overview

The LLM Wiki architecture consists of three layers:
1. **Raw Sources (`raw/`)**: Immutable source files (PDFs, text, markdown, clipped web pages) that act as the source of truth.
2. **The Wiki (`wiki/`)**: Compounding markdown pages containing concept overviews, entity summaries, topic syntheses, and assets (`wiki/assets/`).
3. **The Schema (`schema.md`)**: The conventions and rules that govern page styling, frontmatter, logging, and ingest workflows.

Additionally, two core files coordinate the wiki:
- **`index.md`**: A content-oriented catalog of all pages, categories, and sources.
- **`log.md`**: A chronological record of all operations (ingests, queries, lints).

## Dependencies

- **`science-skills-common`**: Used internally by utility scripts if rate-limited HTTP requests are needed.

## Quick Start

To set up a new LLM Wiki in the current directory:
```bash
uv run python -m llm_wiki init
```
This command initializes the following structure:
```
.
├── raw/
├── wiki/
│   └── assets/
├── schema.md
├── index.md
└── log.md
```

## Utility Scripts

The CLI helper script `llm_wiki.py` provides commands to automate routine operations:

### 1. `init`
Initializes a new wiki project in the current directory.
```bash
uv run python -m llm_wiki init [--path <dir>]
```

### 2. `search`
Search all wiki pages and raw sources for keywords or patterns.
```bash
uv run python -m llm_wiki search --query "quantum computing" [--output search_results.json]
```

### 3. `lint`
Health-checks the wiki for dead links (internal wikilinks referencing pages that do not exist), orphan pages (pages not linked to by `index.md` or any other page), and empty pages.
```bash
uv run python -m llm_wiki lint [--output lint_report.json]
```

### 4. `log-entry`
Appends a chronological entry to `log.md`.
```bash
uv run python -m llm_wiki log-entry --type ingest --msg "Ingested 'Attention Is All You Need'"
```

### 5. `index-sync`
Automatically scans `wiki/*.md` and reconciles the entries with `index.md` to ensure all pages are cataloged.
```bash
uv run python -m llm_wiki index-sync
```

---

## Agent Workflows

As an AI agent, you must follow these structured workflows when interacting with the wiki.

### Ingest Workflow

When the user asks to ingest a new source document:
1. **Move to Raw**: Place the new source file in the `raw/` directory (if not already there).
2. **Analyze**: Read the source document fully. Identify key concepts, entities, timeline facts, and major assertions.
3. **Read Existing Index**: Examine `index.md` to see what pages already exist in the wiki.
4. **Determine Updates**:
   - Create new concept/entity pages in `wiki/` for topics introduced by the source.
   - Update existing pages in `wiki/` with new info, highlighting contradictions or evolutions in knowledge.
5. **Format Pages**:
   - All wiki pages MUST start with YAML frontmatter:
     ```yaml
     ---
     title: "Page Title"
     created: YYYY-MM-DD
     updated: YYYY-MM-DD
     sources:
       - "source_filename.ext"
     tags:
       - concept  # or entity, event, process
     ---
     ```
   - Use title-cased filenames with spaces (e.g. `wiki/Neural Networks.md`) and standard wikilinks `[[Neural Networks]]` or `[[Neural Networks|Display Text]]` for cross-references.
6. **Update Index**: Run `uv run python -m llm_wiki index-sync` to rebuild or update `index.md` with summaries.
7. **Log operation**: Run `uv run python -m llm_wiki log-entry --type ingest --msg "Ingested <Filename>"` to record the operation.

### Query Workflow

When the user asks a question about the knowledge base:
1. **Search**: Run `uv run python -m llm_wiki search --query "<keywords>"` to identify relevant pages.
2. **Review**: Read the matched wiki pages (and raw sources if necessary to verify details).
3. **Synthesize**: Formulate a comprehensive response referencing existing pages with wikilink syntax.
4. **Compile Down**: If the synthesis results in a valuable new comparison or summary, write it as a new page in `wiki/` and link it in the response and index.
5. **Log operation**: Run `uv run python -m llm_wiki log-entry --type query --msg "Queried: <Question>"`.

### Lint Workflow

Perform a periodic health check:
1. **Run Lint**: Execute `uv run python -m llm_wiki lint`.
2. **Fix Broken Links**: Edit pages with broken wikilinks to either point to existing pages or create stub pages for missing important concepts.
3. **Link Orphans**: Add links to orphan pages from `index.md` or related pages.
4. **Verify Consistency**: Review flagged contradictions or stale claims and resolve them with the user.
5. **Log operation**: Run `uv run python -m llm_wiki log-entry --type lint --msg "Cleaned up links and linked orphans"`.

---

## Common Mistakes

- **Creating Duplicate Concepts**: Forgetting to check `index.md` before creating a new page, resulting in two pages for the same topic (e.g., `ML.md` and `Machine Learning.md`). Always normalize to a single page and use aliases/redirect links if needed.
- **Forgetting Cross-Links**: Writing wiki pages like flat blog posts. A wiki's power comes from its graph. Make sure to aggressively use `[[Wiki Link]]` syntax to connect related terms.
- **Skipping Logs and Indices**: Making edits to wiki pages without recording them in `log.md` or syncing `index.md`. Always run `index-sync` and `log-entry`.
