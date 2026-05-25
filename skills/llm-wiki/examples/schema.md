# LLM Wiki Schema & Conventions

This document defines the conventions and workflows for this LLM Wiki.

## Directory Structure

- `/raw/` - Raw, immutable source files.
- `/wiki/` - Compounding markdown pages containing concept overviews, entity summaries, topic syntheses.
- `/wiki/assets/` - Local media files, screenshots, and diagrams.
- `/index.md` - The entry point catalog listing all pages, categories, and sources.
- `/log.md` - Chronological log of all wiki operations.

## Page Conventions

### File Naming
- Wiki pages should use Capitalized Title Case with spaces (e.g., `Deep Learning.md`).
- Avoid abbreviations in titles.

### Markdown Structure
Each page in `wiki/` must start with a YAML frontmatter block:
```yaml
---
title: "Exact Page Title"
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources:
  - "filename_in_raw.pdf"
tags:
  - concept
---
```

Use `[[Target Page]]` or `[[Target Page|Display Text]]` for all cross-references.

## Workflows

1. **Ingest**: Read source file, check index for existing pages, write/update pages in `wiki/`, run `index-sync`, log the ingest.
2. **Query**: Search index/pages, synthesize answer with citation wikilinks, compile down new insights back to wiki pages, log query.
3. **Lint**: Run `lint` command, resolve broken links and orphans, log linting session.
