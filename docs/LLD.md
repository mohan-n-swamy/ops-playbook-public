# Low-Level Design (LLD) & Operations Runbook — Ops Playbook Compiler — Source-Verified Print, KDP & EPUB3 Preflight Engine

This document defines the module responsibilities, environment contract, and operational procedures for `ops-playbook-public`.

## 1. Module and File Inventory

| Path | Responsibility |
|---|---|
| `build/toc.py` | Single-source chapter/track/edition parser and KDP 6x9 trim/bleed/gutter calculator |
| `build/md.py` | Markdown block, `::: directive`, and heading `source:` parser |
| `build/fact_gate.py` | Provenance verifier checking cited paths, locators, digits, and quotes |
| `build/conflict_gate.py` | Banned-claim table scanner against `docs/source-conflicts.md` |
| `build/coverage_gate.py` | Source-to-chapter completeness audit gate against `docs/coverage.tsv` |
| `build/overlap_gate.py` | PyMuPDF (`fitz`) R1–R4 box-breakout, ink-overlap, off-page, and footer-clipping gate |
| `build/audit_epub.py` | EPUB3 dark-mode luminance, curly-quote, accessibility metadata, and spine auditor |

## 2. Environment Variable Contract

| Variable | Default / Example | Required | Description |
|---|---|---|---|
| `PLAYBOOK_TOC_CSV` | `./content/reference/toc.csv` | Yes | Path to the master CSV defining chapters, role tracks, and numbered sub-topics |
| `EDITION_TARGET` | `full` | Yes | Edition key (`hub`, `field`, or `full`) to build or audit |
| `KDP_TRIM_SIZE` | `6.0x9.0` | No | Trim width x height in inches for Amazon KDP print geometry |
| `KDP_DPI_MIN` | `300` | No | Minimum embedded image resolution enforced during print preflight |
| `FOOTER_BAND_PT` | `34.0` | No | Footer band height in points reserved at the bottom of every PDF page |
| `PLAYBOOK_FOOTER_WORDS` | `ISO,CERTIFIED,OPERATIONS,PLAYBOOK` | No | Comma-separated wordmark tokens permitted inside the reserved PDF footer band |

## 3. Extension Recipe

1. Edit `content/reference/toc.csv` and `PARTS` in `build/toc.py` to define your organization's role tracks and editions.
2. Place canonical SOP markdown files in `content/sources/` and author chapters in `content/book/chNN.md` with `source:` lines under each heading.
3. Wire `python3 build/fact_gate.py`, `conflict_gate.py`, and `overlap_gate.py` into CI so no unverified claim or layout collision can merge.

## 4. Operations Runbook

### 1. Verify starter playbook end-to-end

```bash
python3 bin/playbook-demo.py
```

### 2. Run all broken-fixture gate self-tests

```bash
pytest -q tests/
```

### 3. Print parsed multi-track TOC map

```bash
python3 build/toc.py
```
