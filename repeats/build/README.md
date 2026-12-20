# Rebuilding the repeat pages

Everything needed to rebuild the per-organism repeat viewers (`../human.html`, `../yeast.html`, …,
`../herpesviruses.html`) and the full data dump is in this folder. Python 3 standard library only;
no network access is needed to build (the pages themselves fetch UniProt and AlphaFold in the browser).

```bash
cd repeats/build
python3 scripts/build_species_app.py --all      # every organism viewer -> ../<organism>.html
python3 scripts/build_species_app.py yeast      # one organism
python3 scripts/build_hhv_app.py                # ../herpesviruses.html (four herpesviruses on one page)
python3 scripts/build_full_dump.py              # exports/full_dump/ + ../repeats_full_dump.zip
```

Pass `--out-dir DIR` to `build_species_app.py` (or a directory as the only argument to
`build_hhv_app.py`) to write somewhere other than the live `repeats/` folder, e.g. to compare a
rebuild with the published pages. Viewers over 20 MB (human, Arabidopsis) are split automatically
into `<organism>_data/partN.js`.

## What is here

| Path | What it is |
|---|---|
| `results/<screen>/verified_unblinded.json` | Every screened protein with its verified repeat calls (Gemini Carbon). Human is `screen_idr100`. `yeast_neon` is the Gemini Neon run shown as a second model on the yeast page. |
| `results/<screen>/repeats_catalog_unblinded.tsv`, `disordered_repeats_unblinded.tsv` | The same calls as one row per repeat array (all contexts / disordered and mixed only). |
| `results/<species>/*_idr_ortholog_filtering.tsv` | Ortholog pass/quarantine check (human, yeast, Arabidopsis, Drosophila). |
| `data/orthologs/eggnog/` | eggNOG orthology: `eggnog_per_protein.tsv.gz` (each protein's eggNOG groups, ten species) and `repeat_cross_species_summary.tsv` (for each disordered/mixed array, the species whose orthologs carry the repeat). Made in the `repeats` project by `build_eggnog_tables.py` and `eggnog_cross_species_repeats.py` from the eggNOG-mapper output. |
| `results/hhv_conservation/` | Cross-herpesvirus conservation calls and their method note. |
| `data/blinded_proteome.tsv` (human), `data/datasets/<organism>/blinded_proteome.tsv` | The sequences exactly as screened (other organisms: disordered segments only, joined by spacers). |
| `data/.private_key/*uniprot_key.tsv` | Unblinding table: `SEQ_xxxxx` → UniProt accession, gene, description, screened segments. Kept apart during the screen; the published pages already contain this information. |
| `unpublished_runs/vaccinia_neon/` | Neon run on vaccinia. Kept out of `results/` so the vaccinia page stays Carbon-only, as published; move it into `results/` to add it as a second model. |
| `scripts/` | Builders (below) and the highlights-page patch scripts. |
| `reports/novelty_audit_master.csv` | Literature audit applied to the highlights page by `apply_novelty_audit.py`. |

## Scripts

- `build_species_app.py` – organism viewers. Uses `build_review_app.py` (page template), `viewer_theme.py` (site styling),
  `viewer_orthologs.py` (ortholog badges), `viewer_xspecies.py` (the "Across species" box, from `data/orthologs/eggnog/`) and `split_bundle.py` (splits large pages). To add an organism: put its
  results, blinded proteome and key in the folders above, add it to `SPECIES_LABEL` / `SPECIES_SHORT`, rebuild with `--all`
  so every page's organism menu lists it, and add a link on `highlights.html`.
- `build_hhv_app.py` – the herpesvirus page.
- `build_full_dump.py` – the downloadable dump; reads the site groups from `../highlights.html`, so re-run it after the highlights page changes.
- `crossref_ortholog_site_groups.py ../ results/screen_idr100 OUT_DIR` – table of ortholog class × highlights-page group.

### The highlights page

`../highlights.html` has no build step: its data (`DATA`, `X2`, `ORTH`, …) is embedded in the page and it is edited in
place; `add_xspecies_to_highlights.py` (re-runnable) refreshes its cross-species data `XS` from `data/orthologs/eggnog/`. At view time it needs only files already in `repeats/` (`catalog.json`, the viewers, `models.html`,
`repeats_full_dump.zip`). The scripts `add_ortholog_class_to_highlights.py`, `add_ortholog_reasons_to_highlights.py`,
`apply_novelty_audit.py`, `add_csv_buttons.py` and `polish_highlights.py` record how parts of it were made; they were
written against earlier versions of the page and are not meant to be re-run on the current one (the first stops with an
error if it no longer matches). The page's original data came from the screen's analysis handoffs, which are not in this
folder.
