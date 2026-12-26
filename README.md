# Ops Playbook Compiler — Source-Verified Print, KDP & EPUB3 Preflight Engine

[![Start](https://github.com/mohan-n-swamy/ops-playbook-public/actions/workflows/start.yml/badge.svg)](https://github.com/mohan-n-swamy/ops-playbook-public/actions/workflows/start.yml)

A docs-as-code operations manual compiler and mechanical preflight suite that enforces word-for-word source number provenance, blocks deprecated SOP claims, slices role-specific editions from one TOC, and inspects finished PDFs and EPUBs for ink collisions, bleed errors, and dark-mode contrast defects.

![Ops Playbook Compiler — Source-Verified Print, KDP & EPUB3 Preflight Engine Overview](docs/screens/overview.png)

![Workflow & Execution Surface](docs/screens/workflow.png)

## Why This Exists

Operations manuals and technical books rot when numbers drift from underlying SOPs, deprecated policies sneak back into edits, or print/EPUB builds ship with clipped footers, overlapping boxes, and unreadable dark-mode CSS.

## Key Capabilities

- Single-source multi-edition TOC & Amazon KDP 6x9 trim/bleed/gutter engine (`build/toc.py`).
- Directive-aware Markdown + `source:` provenance parser (`build/md.py`).
- Mechanical number, contact, and verbatim-quote provenance verifier (`build/fact_gate.py`).
- Deprecated-claim firewall (`build/conflict_gate.py`) and source-nuance completeness gate (`build/coverage_gate.py`).
- Finished-PDF PyMuPDF box-breakout & ink-collision gate (`build/overlap_gate.py`, `build/pdf_gate.py`) and EPUB3 dark-mode/accessibility auditor (`build/audit_epub.py`).

## Quickstart

```bash
git clone https://github.com/mohan-n-swamy/ops-playbook-public.git && cd ops-playbook-public && make start
```

When it works, you see JSON gate-pass output from `bin/playbook-demo.py` followed by `6 passed` from `pytest`.

Prerequisites: Python 3.10+ (with `venv` and `pip`), `make`.

## Configure for Your Organization

Set your inputs in `.env` (see `.env.example` for every option):

| Variable | Example | Purpose |
|---|---|---|
| `PLAYBOOK_TOC_CSV` | `./content/reference/toc.csv` | Path to the master CSV defining chapters, role tracks, and numbered sub-topics |
| `EDITION_TARGET` | `full` | Edition key (`hub`, `field`, or `full`) to build or audit |
| `KDP_TRIM_SIZE` | `6.0x9.0` | Trim width x height in inches for Amazon KDP print geometry |
| `KDP_DPI_MIN` | `300` | Minimum embedded image resolution enforced during print preflight |
| `FOOTER_BAND_PT` | `34.0` | Footer band height in points reserved at the bottom of every PDF page |
| `PLAYBOOK_FOOTER_WORDS` | `ISO,CERTIFIED,OPERATIONS,PLAYBOOK` | Comma-separated wordmark tokens permitted inside the reserved PDF footer band |

## Adaptation Steps

1. Edit `content/reference/toc.csv` and `PARTS` in `build/toc.py` to define your organization's role tracks and editions.
2. Place canonical SOP markdown files in `content/sources/` and author chapters in `content/book/chNN.md` with `source:` lines under each heading.
3. Wire `python3 build/fact_gate.py`, `conflict_gate.py`, and `overlap_gate.py` into CI so no unverified claim or layout collision can merge.

## Documentation & AI Agent Web Discovery

- **Live Web & AI Index Page:** `https://mohan-n-swamy.github.io/repos/ops-playbook-public/`
- **[AI-README.md](AI-README.md)** — Machine-readable capabilities, required inputs, and adaptation playbook for Claude Code, Codex, Cursor, and AI agents.
- **[llms.txt](llms.txt)** & **[llms-full.txt](llms-full.txt)** — `llmstxt.org` structured index and single-file complete specification corpus for instant LLM ingestion.
- **[ai-manifest.json](ai-manifest.json)** & **[.well-known/agent.json](.well-known/agent.json)** — Schema.org `SoftwareSourceCode` & Agent Card JSON metadata for web/AI indexers.
- **[AGENTS.md](AGENTS.md)** — Repository commands and invariants for coding agents.
- **[Product Requirements (PRD)](docs/PRD.md)** — Personas, jobs-to-be-done, inputs, and phasing.
- **[Working-Backwards PR-FAQ](docs/PR-FAQ.md)** — Press release, adopter FAQ, and engineering FAQ.
- **[High-Level Design (HLD)](docs/HLD.md)** — Mermaid architecture diagram, decisions, and scaling boundaries.
- **[Low-Level Design & Runbook (LLD)](docs/LLD.md)** — Module map, `.env` contract, and operational runbook.
- **[2026 Research & Landscape Notes](docs/RESEARCH-2026.md)** — Ecosystem comparison, standards alignment, and modernization decisions.

## Search Keywords

`sop`, `operations-manual`, `paged-media`, `print-css`, `documentation-generator`, `training-manual`, `design-system`, `html-to-pdf`, `open-source`

## License

MIT — see [LICENSE](LICENSE).
