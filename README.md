# File Systems and Operating Systems in AI-Agent-Assisted Software Development — Reproducibility Package

This repository contains the PRISMA 2020 systematic review archive, benchmark scripts, anonymized raw outputs, and figure generation scripts accompanying the study:

> **File Systems and Operating Systems in AI-Agent-Assisted Software Development: A Systematic Review and Experimental Validation**
> Camilo Agudelo Jaramillo (Institución Universitaria Visión de las Américas, Pereira, Colombia)
> ORCID: https://orcid.org/0009-0005-1238-3699

## Repository Structure

```text
.
├── prisma/                      # PRISMA 2020 queries, raw API responses, screening logs, and verification
│   ├── raw/                     # Raw OpenAlex, arXiv, and Semantic Scholar API outputs (Nov. 23, 2026)
│   ├── scripts/
│   │   ├── queries.json         # Exact 22 free-text queries (OpenAlex/S2) and arXiv Boolean equations (Table 1)
│   │   ├── search2.py           # Published search runner (usage: python prisma/scripts/search2.py openalex|arxiv|s2)
│   │   ├── search.py            # Archived exploratory draft (superseded by search2.py + queries.json)
│   │   ├── prisma_counts.py     # Recomputes identification, deduplication, and automated screening counts from raw/
│   │   ├── cands.txt            # Manual title/abstract screening shortlist (62 records assessed for eligibility)
│   │   ├── final.txt            # Final 41 included studies (22 DOIs, 19 arXiv IDs: 6 conference/workshop papers + 13 preprints)
│   │   └── verify.py            # Crossref / DataCite / arXiv identifier verification script
│   ├── cribado_registros.tsv    # Full screening log (643 screened records)
│   ├── final.json               # 41 included studies with verified metadata
│   ├── prisma_counts.json       # PRISMA 2020 flow counts (767 identified, 643 screened, 62 assessed)
│   ├── verified.json            # Crossref / DataCite / arXiv verification results
│   └── fig1_prisma_en.py        # Generates Figure 1 (PRISMA 2020 flow diagram)
├── benchmarks/
│   ├── scripts/
│   │   ├── bench.py             # Phase 1 benchmark (create-t3-app + 10,000-file micro-benchmark)
│   │   ├── bench2.py            # Phase 2 benchmark (6 real repositories from local bare mirrors)
│   │   ├── analizar.py          # Phase 1 aggregation script
│   │   └── analizar2_en.py      # Phase 2 analysis and English Figures 2–4 generator (300 dpi)
│   └── data/
│       ├── phase1/              # Phase 1 raw JSON and CSV outputs
│       └── phase2/              # Phase 2 anonymized JSON outputs across 8 OS/FS configurations
└── figures/                     # Published English figures (300 dpi PNG)
```

## Reproducing the PRISMA Counts and Figures

Requires Python 3.10+ with `matplotlib` and `numpy`:

```bash
# Recompute PRISMA 2020 counts from the archived Nov. 23, 2026 raw API snapshot
python prisma/scripts/prisma_counts.py

# Regenerate Figure 1 and Figures 2–4 (300 dpi)
python prisma/fig1_prisma_en.py
python benchmarks/scripts/analizar2_en.py
```

To re-execute live API queries against OpenAlex, arXiv, or Semantic Scholar using the exact queries in `prisma/scripts/queries.json`:

```bash
python prisma/scripts/search2.py openalex
python prisma/scripts/search2.py arxiv
python prisma/scripts/search2.py s2
```

*Note:* Because live scholarly API indices evolve over time (and unauthenticated Semantic Scholar requests are subject to HTTP 429 rate limits), exact reproduction of the November 23, 2026 corpus relies on the archived raw responses in `prisma/raw/`.

## Confidentiality & Anonymization

The two open-source benchmark targets (`create-t3-app` and `pingdotgg/t3code`, commit `17bc259`) are publicly available. Private Projects A–D remain confidential under organizational agreements; their repository names and any identifying file paths have been anonymized (`project-a` through `project-d`) in all scripts and JSON outputs without altering any timing or file-count measurements.

## License

- Code and scripts: [MIT License](LICENSE).
- Datasets, screening logs, and figures: CC BY 4.0.
