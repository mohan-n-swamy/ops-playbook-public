# AGENTS.md — Ops Playbook Compiler — Source-Verified Print, KDP & EPUB3 Preflight Engine

Read this file first before modifying `ops-playbook-public`.

## Purpose

A docs-as-code operations manual compiler and mechanical preflight suite that enforces word-for-word source number provenance, blocks deprecated SOP claims, slices role-specific editions from one TOC, and inspects finished PDFs and EPUBs for ink collisions, bleed errors, and dark-mode contrast defects.

## Commands

```bash
python3 bin/playbook-demo.py     # run TOC + fact_gate + conflict_gate + coverage_gate on starter 3-chapter playbook
pytest -q tests/                 # run all 6 gate & broken-fixture self-test suites (incl. PyMuPDF overlap_gate)
```

## Module Map

  - `build/toc.py`: Single-source chapter/track/edition parser and KDP 6x9 trim/bleed/gutter calculator
  - `build/md.py`: Markdown block, `::: directive`, and heading `source:` parser
  - `build/fact_gate.py`: Provenance verifier checking cited paths, locators, digits, and quotes
  - `build/conflict_gate.py`: Banned-claim table scanner against `docs/source-conflicts.md`
  - `build/coverage_gate.py`: Source-to-chapter completeness audit gate against `docs/coverage.tsv`
  - `build/overlap_gate.py`: PyMuPDF (`fitz`) R1–R4 box-breakout, ink-overlap, off-page, and footer-clipping gate
  - `build/pdf_gate.py`: PyMuPDF (`fitz`) finished-PDF word-box footer-collision and off-page preflight gate
  - `build/audit_epub.py`: EPUB3 dark-mode luminance, curly-quote, accessibility metadata, and spine auditor

## Invariants

1. Keep all organization names, credentials, domains, and thresholds in `.env` or external config files. Never hardcode company names, host IPs, or secrets in source files.
2. Deterministic business logic belongs in code and lookup tables, not inside LLM prompts.
3. Update `docs/HLD.md`, `docs/LLD.md`, and `.env.example` in the same commit whenever an interface or environment variable changes.
4. Run the repository smoke check and secret scan before opening a pull request.
