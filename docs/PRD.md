# Product Requirements Document — Ops Playbook Compiler — Source-Verified Print, KDP & EPUB3 Preflight Engine

A docs-as-code operations manual compiler and mechanical preflight suite that enforces word-for-word source number provenance, blocks deprecated SOP claims, slices role-specific editions from one TOC, and inspects finished PDFs and EPUBs for ink collisions, bleed errors, and dark-mode contrast defects.

## 1. Problem

Operations manuals and technical books rot when numbers drift from underlying SOPs, deprecated policies sneak back into edits, or print/EPUB builds ship with clipped footers, overlapping boxes, and unreadable dark-mode CSS.

## 2. Users and Jobs-to-be-Done

| Persona | Job-to-be-Done |
|---|---|
| Operations Excellence / Training Lead | Publish role-specific print and mobile EPUB handbooks (`hub`, `field`, `full`) guaranteed to match current SOP numbers |
| Technical Author / Indie Publisher | Validate Amazon KDP 6x9 trim/bleed/gutter geometry, PDF ink-overlap rules, and EPUB3 dark-mode legibility in CI |
| AI Documentation Engineer | Use `fact_gate.py` and `conflict_gate.py` as deterministic guardrails around LLM-drafted handbook chapters |

## 3. Core Capabilities

- Single-source multi-edition TOC & Amazon KDP 6x9 trim/bleed/gutter engine (`build/toc.py`).
- Directive-aware Markdown + `source:` provenance parser (`build/md.py`).
- Mechanical number, contact, and verbatim-quote provenance verifier (`build/fact_gate.py`).
- Deprecated-claim firewall (`build/conflict_gate.py`) and source-nuance completeness gate (`build/coverage_gate.py`).
- Finished-PDF PyMuPDF box-breakout & ink-collision gate (`build/overlap_gate.py`, `build/pdf_gate.py`) and EPUB3 dark-mode/accessibility auditor (`build/audit_epub.py`).

## 4. Configurable Inputs

Adopters configure the system for their own organization without editing core application logic:

| Variable | Default / Example | Purpose |
|---|---|---|
| `PLAYBOOK_TOC_CSV` | `./content/reference/toc.csv` | Path to the master CSV defining chapters, role tracks, and numbered sub-topics |
| `EDITION_TARGET` | `full` | Edition key (`hub`, `field`, or `full`) to build or audit |
| `KDP_TRIM_SIZE` | `6.0x9.0` | Trim width x height in inches for Amazon KDP print geometry |
| `KDP_DPI_MIN` | `300` | Minimum embedded image resolution enforced during print preflight |
| `FOOTER_BAND_PT` | `34.0` | Footer band height in points reserved at the bottom of every PDF page |
| `PLAYBOOK_FOOTER_WORDS` | `ISO,CERTIFIED,OPERATIONS,PLAYBOOK` | Comma-separated wordmark tokens permitted inside the reserved PDF footer band |

## 5. Phasing and Stability Exit Criteria

1. **Phase 1 (Local Synthetic Run):** Clone the repository, copy `.env.example` to `.env`, and run the quickstart commands against synthetic seed data. Exit criterion: smoke checks pass with zero external credentials.
2. **Phase 2 (Read-Only Shadow Wiring):** Connect read-only credentials or webhook listeners in shadow/dry-run mode. Exit criterion: 100 consecutive events or queries reconcile cleanly against source records.
3. **Phase 3 (Production Cutover):** Enable live writes, alerts, or routing behind bounded retry and idempotency guards.

## 6. Non-Goals

- Shipping organization-specific business rules hardcoded in application source.
- Storing credentials, personal customer records, or tenant URLs inside version control.
- Replacing deterministic validation or arithmetic with unconstrained model prompts.
