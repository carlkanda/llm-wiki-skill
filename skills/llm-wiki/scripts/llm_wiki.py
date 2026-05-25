#!/usr/bin/env python3
import os
import sys
import re
import json
import argparse
from datetime import datetime

# Default template content
DEFAULT_SCHEMA = """# LLM Wiki Schema & Conventions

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
"""

DEFAULT_INDEX = """# Wiki Index

Welcome to your LLM Wiki. This file is automatically updated by the `index-sync` tool.

## Sources
*No sources registered yet. Ingest your first source!*

## Wiki Pages
*No pages created yet.*
"""

DEFAULT_LOG = """# Operations Log

Chronological log of LLM Wiki operations.

"""

def init_wiki(base_path):
    """Initializes a new LLM Wiki directory structure and default files."""
    os.makedirs(os.path.join(base_path, "raw"), exist_ok=True)
    os.makedirs(os.path.join(base_path, "wiki", "assets"), exist_ok=True)
    
    files = {
        "schema.md": DEFAULT_SCHEMA,
        "index.md": DEFAULT_INDEX,
        "log.md": DEFAULT_LOG
    }
    
    initialized_any = False
    for filename, content in files.items():
        file_path = os.path.join(base_path, filename)
        if not os.path.exists(file_path):
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Created: {filename}")
            initialized_any = True
        else:
            print(f"Skipped existing file: {filename}")
            
    if initialized_any:
        print("Success: LLM Wiki initialized successfully.")
    else:
        print("Note: LLM Wiki structure already fully initialized.")

def parse_frontmatter(content):
    """Parses simple YAML frontmatter from a markdown string."""
    frontmatter = {}
    lines = content.splitlines()
    if not lines or not lines[0].strip() == "---":
        return frontmatter, content
        
    fm_lines = []
    content_start_idx = 1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            content_start_idx = i + 1
            break
        fm_lines.append(lines[i])
    else:
        # No closing dashes found
        return frontmatter, content
        
    body = "\n".join(lines[content_start_idx:])
    
    # Parse key-value pairs
    current_key = None
    for line in fm_lines:
        if line.strip().startswith("-") and current_key:
            # Bullet point array value
            val = line.strip().lstrip("-").strip().strip('"').strip("'")
            if isinstance(frontmatter.get(current_key), list):
                frontmatter[current_key].append(val)
            else:
                frontmatter[current_key] = [val]
        elif ":" in line:
            parts = line.split(":", 1)
            key = parts[0].strip()
            val = parts[1].strip().strip('"').strip("'")
            current_key = key
            if val == "":
                frontmatter[key] = []
            else:
                frontmatter[key] = val
                
    return frontmatter, body

def search_wiki(base_path, query_str):
    """Searches wiki files and raw sources for keywords."""
    results = []
    
    # Search wiki folder
    wiki_dir = os.path.join(base_path, "wiki")
    if os.path.exists(wiki_dir):
        for root, _, files in os.walk(wiki_dir):
            for file in files:
                if file.endswith(".md"):
                    path = os.path.join(root, file)
                    rel_path = os.path.relpath(path, base_path)
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            content = f.read()
                        
                        # Case insensitive check
                        lines = content.splitlines()
                        for line_num, line in enumerate(lines, 1):
                            if query_str.lower() in line.lower():
                                results.append({
                                    "file": rel_path,
                                    "line": line_num,
                                    "content": line.strip()
                                })
                    except Exception as e:
                        print(f"Error reading {rel_path}: {e}", file=sys.stderr)

    # Search raw folder
    raw_dir = os.path.join(base_path, "raw")
    if os.path.exists(raw_dir):
        for root, _, files in os.walk(raw_dir):
            for file in files:
                path = os.path.join(root, file)
                rel_path = os.path.relpath(path, base_path)
                try:
                    # Try text/markdown reading
                    if file.endswith((".md", ".txt", ".csv", ".json", ".xml")):
                        with open(path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                        lines = content.splitlines()
                        for line_num, line in enumerate(lines, 1):
                            if query_str.lower() in line.lower():
                                results.append({
                                    "file": rel_path,
                                    "line": line_num,
                                    "content": line.strip()
                                })
                except Exception as e:
                    print(f"Error reading {rel_path}: {e}", file=sys.stderr)
                    
    return results

def lint_wiki(base_path):
    """Lints the wiki for broken links, orphan pages, and stub files."""
    wiki_dir = os.path.join(base_path, "wiki")
    index_file = os.path.join(base_path, "index.md")
    
    if not os.path.exists(wiki_dir):
        return {"error": "Wiki directory does not exist."}
        
    pages = {}
    all_links = []
    
    # 1. Collect all pages and their links
    for root, _, files in os.walk(wiki_dir):
        for file in files:
            if file.endswith(".md"):
                file_path = os.path.join(root, file)
                page_name = os.path.splitext(file)[0]
                
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    frontmatter, body = parse_frontmatter(content)
                    pages[page_name] = {
                        "path": file_path,
                        "size": len(body),
                        "tags": frontmatter.get("tags", []),
                        "sources": frontmatter.get("sources", [])
                    }
                    
                    # Regex for [[Wikilinks]]
                    links = re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', body)
                    for target in links:
                        all_links.append({
                            "source": page_name,
                            "target": target.strip()
                        })
                except Exception as e:
                    print(f"Error processing page {page_name}: {e}", file=sys.stderr)
                    
    # Also parse index.md for outgoing links
    index_links = []
    if os.path.exists(index_file):
        try:
            with open(index_file, "r", encoding="utf-8") as f:
                index_content = f.read()
            links = re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', index_content)
            for target in links:
                index_links.append(target.strip())
        except Exception as e:
            print(f"Error reading index.md: {e}", file=sys.stderr)

    # 2. Check for broken links
    broken_links = []
    for link in all_links:
        if link["target"] not in pages:
            broken_links.append(link)
            
    for target in index_links:
        if target not in pages and target != "index" and target != "schema" and target != "log":
            broken_links.append({
                "source": "index.md",
                "target": target
            })
            
    # 3. Check for orphan pages (no inbound links, and not linked in index)
    inbound_counts = {p: 0 for p in pages}
    for link in all_links:
        t = link["target"]
        if t in inbound_counts:
            inbound_counts[t] += 1
            
    for t in index_links:
        if t in inbound_counts:
            inbound_counts[t] += 1
            
    orphans = [p for p, count in inbound_counts.items() if count == 0]
    
    # 4. Check for stubs (very short content)
    stubs = [p for p, info in pages.items() if info["size"] < 50]
    
    return {
        "total_pages": len(pages),
        "broken_links": broken_links,
        "orphan_pages": orphans,
        "stubs": stubs
    }

def log_entry(base_path, entry_type, message):
    """Appends an entry to log.md."""
    log_file = os.path.join(base_path, "log.md")
    if not os.path.exists(log_file):
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(DEFAULT_LOG)
            
    date_str = datetime.now().strftime("%Y-%m-%d")
    log_line = f"## [{date_str}] {entry_type} | {message}\n\n"
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_line)
    print(f"Logged {entry_type} operation.")

def sync_index(base_path):
    """Scans wiki and raw sources, updating index.md."""
    wiki_dir = os.path.join(base_path, "wiki")
    raw_dir = os.path.join(base_path, "raw")
    index_file = os.path.join(base_path, "index.md")
    
    if not os.path.exists(wiki_dir):
        print("Error: Wiki directory does not exist.", file=sys.stderr)
        return
        
    pages = []
    for root, _, files in os.walk(wiki_dir):
        for file in files:
            if file.endswith(".md"):
                file_path = os.path.join(root, file)
                page_name = os.path.splitext(file)[0]
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    frontmatter, body = parse_frontmatter(content)
                    
                    # Try to extract first paragraph as summary
                    summary = ""
                    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
                    if paragraphs:
                        first_p = paragraphs[0]
                        # Remove markdown links/headers formatting for neatness
                        first_p = re.sub(r'#+\s+', '', first_p)
                        first_p = re.sub(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]', r'\1', first_p)
                        summary = first_p[:120] + "..." if len(first_p) > 120 else first_p
                        
                    pages.append({
                        "name": page_name,
                        "tags": frontmatter.get("tags", []),
                        "summary": summary
                    })
                except Exception as e:
                    print(f"Error parsing {file}: {e}", file=sys.stderr)
                    
    sources = []
    if os.path.exists(raw_dir):
        for root, _, files in os.walk(raw_dir):
            for file in files:
                if not file.startswith("."):
                    sources.append(file)
                    
    # Generate new index.md content
    new_content = []
    new_content.append("# Wiki Index\n")
    new_content.append("Welcome to your LLM Wiki. This file is automatically updated by the `index-sync` tool.\n")
    
    new_content.append("## Sources")
    if sources:
        for src in sorted(sources):
            new_content.append(f"- `{src}`")
    else:
        new_content.append("*No sources registered yet. Ingest your first source!*")
        
    new_content.append("\n## Wiki Pages")
    if pages:
        # Group by tag
        by_tag = {}
        for p in pages:
            tags = p["tags"]
            if not tags:
                tags = ["uncategorized"]
            for tag in tags:
                by_tag.setdefault(tag, []).append(p)
                
        for tag, tag_pages in sorted(by_tag.items()):
            new_content.append(f"### #{tag}")
            for p in sorted(tag_pages, key=lambda x: x["name"]):
                sum_part = f" - *{p['summary']}*" if p['summary'] else ""
                new_content.append(f"- [[{p['name']}]]{sum_part}")
    else:
        new_content.append("*No pages created yet.*")
        
    with open(index_file, "w", encoding="utf-8") as f:
        f.write("\n".join(new_content) + "\n")
        
    print("Success: synced index.md with current wiki state.")

def main():
    parser = argparse.ArgumentParser(description="LLM Wiki Helper CLI")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Init parser
    init_parser = subparsers.add_parser("init", help="Initialize a new wiki")
    init_parser.add_argument("--path", default=".", help="Directory to initialize")
    
    # Search parser
    search_parser = subparsers.add_parser("search", help="Search the wiki and sources")
    search_parser.add_argument("--query", required=True, help="Search query")
    search_parser.add_argument("--path", default=".", help="Wiki root directory")
    search_parser.add_argument("--output", help="Write JSON results to this file")
    
    # Lint parser
    lint_parser = subparsers.add_parser("lint", help="Health-check the wiki")
    lint_parser.add_argument("--path", default=".", help="Wiki root directory")
    lint_parser.add_argument("--output", help="Write JSON report to this file")
    
    # Log parser
    log_parser = subparsers.add_parser("log-entry", help="Add an entry to the log")
    log_parser.add_argument("--type", required=True, choices=["ingest", "query", "lint"], help="Operation type")
    log_parser.add_argument("--msg", required=True, help="Log message")
    log_parser.add_argument("--path", default=".", help="Wiki root directory")
    
    # Sync parser
    sync_parser = subparsers.add_parser("index-sync", help="Synchronize the index.md with wiki state")
    sync_parser.add_argument("--path", default=".", help="Wiki root directory")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
        
    base_path = os.path.abspath(args.path)
    
    if args.command == "init":
        init_wiki(base_path)
    elif args.command == "search":
        results = search_wiki(base_path, args.query)
        if args.output:
            out_path = os.path.abspath(args.output)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            print(f"Results written to {out_path}")
        else:
            if not results:
                print("No matches found.")
            else:
                for r in results:
                    print(f"{r['file']}:{r['line']}: {r['content']}")
    elif args.command == "lint":
        report = lint_wiki(base_path)
        if "error" in report:
            print(f"Error: {report['error']}", file=sys.stderr)
            sys.exit(1)
            
        if args.output:
            out_path = os.path.abspath(args.output)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
            print(f"Lint report written to {out_path}")
        else:
            print(f"Total Pages: {report['total_pages']}")
            print("\nBroken Links:")
            if not report['broken_links']:
                print("  None")
            else:
                for link in report['broken_links']:
                    print(f"  {link['source']} -> [[{link['target']}]] (Target file missing)")
                    
            print("\nOrphan Pages:")
            if not report['orphan_pages']:
                print("  None")
            else:
                for orphan in report['orphan_pages']:
                    print(f"  {orphan} (No incoming links)")
                    
            print("\nStubs:")
            if not report['stubs']:
                print("  None")
            else:
                for stub in report['stubs']:
                    print(f"  {stub} (Less than 50 bytes of body content)")
    elif args.command == "log-entry":
        log_entry(base_path, args.type, args.msg)
    elif args.command == "index-sync":
        sync_index(base_path)

if __name__ == "__main__":
    main()
