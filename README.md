# New Hypotheses from Everyday Unpadded Research

An open catalog of **2,600 testable scientific hypotheses** across five fields and fifty chapters, each grounded in the 2021–2026 literature of *Nature*, *Science*, *Cell* and the major medical journals (*NEJM*, *The Lancet*, *JAMA* and their specialty titles) and in the pre-2021 classics they stand on.

Live site: https://ww20hust.github.io/new-hypotheses/

## What is in this repository

| Path | Contents |
|---|---|
| `hypotheses/<BIO|MOL|BRN|PLN|MAT>/*.json` | The catalog: 50 chapters × 52 hypotheses. One JSON per chapter batch. |
| `site/` | The built static site (GitHub Pages serves this folder). |
| `pipeline/` | Everything needed to reproduce the catalog: harvesters, indexer, chapter plan, writing briefs, validator, site builder, QA. |
| `data/briefs/` | The 300 writing briefs (one per chapter batch of 8–9 hypotheses). |
| `data/plan/` | Per-chapter seed papers (95 core, 26 cross-field bridges, 8 classics) mined from the corpus. |
| `data/corpus_all.jsonl`, `data/classics*.jsonl` | Harvested literature records (title, authors, journal, year, DOI, PMID, abstract, **ref id**). |
| `.github/workflows/pages.yml` | CI: validate schema + citations, run site QA, deploy `site/` to GitHub Pages. |

## The five fields

| Code | Field | Chapters | Hypotheses |
|---|---|---|---|
| BIO | Biomedicine, Immunity & Clinical Translation | 10 | 520 |
| MOL | Molecular & Cellular Life | 10 | 520 |
| BRN | Brain, Mind & Behaviour | 10 | 520 |
| PLN | Evolution, Ecology & the Living Planet | 10 | 520 |
| MAT | Matter, Energy, Computation & Engineering | 10 | 520 |

## The literature corpus

- **84,752 unique records**, 62 journals, 2021–2026, harvested from NCBI PubMed E-utilities (`pipeline/harvest_pubmed.py`): 83,349 research records plus pre-2021 classics and reviews from Europe PMC (`pipeline/fetch_classics.py`, `pipeline/fetch_classic_reviews.py`).
- Every record has a short **ref id** (`X01234`, `M00456`, `K00012` …) used by hypotheses to cite it. `pipeline/search.py "query"` is a TF-IDF semantic search over title + abstract (optional UNIX-socket daemon `pipeline/searchd.py`).

## How a hypothesis entry is organised

`id`, `title`, `card_short`, `card_text`, **`significance_if_true`**, `conjecture`, `summary`, `evidence` (2–4 strands with numbered `[n]` citations), `limitations`, `followups`, `data_sources`, `approach` (wet / dry / both), `difficulty`, `topics`, `bridge` (cross-field transfer), `related`, `refs` (ordered corpus ref ids).

`pipeline/validate_hyp.py` enforces the schema, checks every ref id exists in the corpus, that citation numbers are in range and that titles and ids are unique catalog-wide.

## Rebuild

```bash
python3 pipeline/validate_hyp.py          # schema + citation checks (needs only the stdlib)
python3 pipeline/build_site.py            # writes site/
python3 pipeline/qa_site.py               # broken-link / anchor / structure QA
python3 -m http.server 8791 --directory site
```

To regenerate the corpus and seeds from scratch:

```bash
python3 pipeline/harvest_pubmed.py        # or  part=k/3  for parallel runs
python3 pipeline/fetch_classics.py
python3 pipeline/fetch_classic_reviews.py
python3 pipeline/build_index.py
python3 pipeline/make_light.py
python3 pipeline/mine_corpus.py
python3 pipeline/write_guide.py
```

## Design & content model

- Visual language after `deepmind.google/research`: white ground, soft blue-grey panels, one sans (DM Sans) for display and interface, pill chips, a single dark catalog plate, dark footer.
- Content organisation after `conjectures.claude.com/genome-gazing`: chapters, a numbered catalog with one page per entry, each anchored by a plain-language *card*, a **Significance if true** block, evidence, pitfalls, follow-ups, data sources and numbered references.
- Fonts: DM Sans and Source Serif 4 (SIL OFL), self-hosted in `site/assets/fonts/`.

## Licence

Code MIT (`LICENSE`). Hypothesis texts and site copy CC BY 4.0 (`LICENSE-CONTENT`). Bibliographic records and abstracts remain subject to their sources' terms. This catalog contains **conjectures**, written by AI research agents and automatically checked, not peer-reviewed findings.
