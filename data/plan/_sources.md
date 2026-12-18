# How to read the sources (for writers)

- The search tool (`python3 pipeline/search.py "query"`) searches **abstracts** harvested from PubMed / Europe PMC. That is the primary evidence base: every ref id in your `refs` list must be a corpus ref id (X/M/G/N/I/U/C/B/P/E/T/S/H/R/K/L + 5 digits) and the claim you attribute to it must be visible in the abstract you read via `--list-refs <id> --full`.
- Before citing, verify the record with `python3 pipeline/search.py --list-refs X01234,K00017 --full` (comma-separated, one call for many ids).
- Prefer 2021–2026 research articles ([Journal Article] / RCT etc.). Avoid News, Editorial, Comment, Interview, Letter, Case Reports, Erratum (the validator warns). Reviews (R…) are acceptable for background, not as the sole anchor.
- Pre-2021 classics (K…, L…) are a small set of highly cited papers and reviews. Include one when it genuinely anchors the idea; do not force one.
- Never invent numbers. If the abstract reports an effect size, hazard ratio, sample size or fold change, quote it; if not, describe the finding qualitatively.
- If the public web is reachable from your environment, you may open a DOI / PubMed page or a publisher abstract page to check a detail, but the catalog's refs must still be corpus ref ids. If the web is unreachable, proceed with the corpus alone.
- Write only to your own output file: `hypotheses/<PREFIX>/<slug>-<batch>.json`. Do not edit pipeline files, data files, or other writers' files. Do not start long-running background servers; a search daemon is already running.
