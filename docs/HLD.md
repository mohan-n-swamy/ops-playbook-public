# High-Level Design (HLD) — Ops Playbook Compiler — Source-Verified Print, KDP & EPUB3 Preflight Engine

A docs-as-code operations manual compiler and mechanical preflight suite that enforces word-for-word source number provenance, blocks deprecated SOP claims, slices role-specific editions from one TOC, and inspects finished PDFs and EPUBs for ink collisions, bleed errors, and dark-mode contrast defects.

## 1. System Topology

```mermaid
flowchart LR
    SOP["Canonical SOPs (content/sources/)"] --> Ch["Chapters (chNN.md + source: lines)"]
    TOC["toc.csv (Tracks & Editions)"] --> Ch
    Ch --> Fact["fact_gate + conflict_gate + coverage_gate"]
    Fact --> Build["PDF / EPUB3 Renderer"]
    Build --> ArtifactGates["overlap_gate + pdf_gate + audit_epub"]
```

## 2. Architectural Decisions and Rejected Alternatives

| Decision | Why It Holds | Rejected Alternative |
|---|---|---|
| Gate the finished PDF/EPUB, not just Markdown | CSS clipping, font ascender collisions, and dark-mode ink bugs only exist in the rendered artifact. | Trusting HTML/Markdown linters alone |
| Every gate ships a `--selftest` broken fixture | A gate that has never been seen to fail silently rots when layouts change. | Unit-testing only the happy path |
| Derive editions from one `toc.csv` | Shared safety chapters stay identical across `hub`, `field`, and `full` editions with zero copy-paste. | Maintaining separate branches per role handbook |

## 3. Data Flow and Failure Boundaries

1. **Configuration Boundary:** Startup validates `.env` variables and declarative config schemas before accepting traffic or running scheduled jobs.
2. **Adapter Boundary:** External services (databases, chat channels, HRMS, warehouses, or LLM providers) sit behind explicit adapter modules so failures stay isolated and testable with local mocks.
3. **Observability and Audit:** State transitions and job executions emit structured logs and deterministic status records rather than mutating state silently.

## 4. Scaling Notes

- **1x to 10x load:** Single-node Docker Compose or process supervisor handles standard team workloads with indexed database queries and bounded worker concurrency.
- **First bottleneck at 10x+:** High-frequency webhook or batch ingestion queues; mitigate by separating the stateless HTTP receiver from background worker processes sharing Redis or PostgreSQL locks.
