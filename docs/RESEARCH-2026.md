# 2026 Research & Landscape — Operations Playbook & Print/EPUB Preflight Compilers

## 1. The Gap in Docs-as-Code Toolchains (2026)

Tools such as **MdBook**, **Quarto**, **Typst**, **WeasyPrint**, and **Pandoc** turn Markdown into HTML, PDF, or EPUB, but assume two things that fail in regulated field operations manuals:
1. **Unverified Numbers & Stale Policy Drift:** When an LLM or technical writer drafts a 120-page handbook from 40 scattered SOP docs, a single wrong temperature (`24 hours` instead of `6 hours at 8C`) or misquoted policy causes real-world compliance failures.
2. **Silent Print/EPUB Rendering Defects:** DOM linters cannot see a CSS callout box that clips into a running footer on page 71 of a headless-Chrome/Typst PDF, or hardcoded `#1A1917` text that turns invisible in Apple Books / Kindle dark mode.

## 2. How `ops-playbook-public` Solves Both

- **Source-Provenance Grammar (`build/md.py` & `build/fact_gate.py`):** Every `##` / `###` section declares `source: path/to/sop.md "exact locator"`. `fact_gate.py` verifies the file exists, the locator phrase exists, and every number in the section appears in its cited source.
- **Banned-Claim Register (`build/conflict_gate.py`):** Blocks deprecated rules recorded in `docs/source-conflicts.md` from ever reappearing in prose while ignoring reviewer HTML comments.
- **Finished-Artifact Geometry & Theme Gates (`overlap_gate.py`, `pdf_gate.py`, `audit_epub.py`):** Inspects the rendered PDF via PyMuPDF (`fitz`) word-box and vector extraction for ink collisions and box breakouts, and audits EPUB3 packages for WCAG/schema accessibility metadata and dark-theme luminance safety.
