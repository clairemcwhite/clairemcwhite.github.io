# Protein repeat screen: full data dump

Built 2026-12-20 by `scripts/build_full_dump.py`. Repeats were found by Gemini Carbon
reading sequences alone (no tools, code or search); every copy's coordinates were checked against the sequence.
Access to Gemini Carbon was provided through the Antigravity Research Access Program.

| organism | name | input searched | proteins screened | proteins with repeats | repeat arrays |
|---|---|---|---:|---:|---:|
| human | Homo sapiens | full sequence | 20,414 | 6,260 | 7,779 |
| yeast | Saccharomyces cerevisiae | predicted IDRs | 3,957 | 382 | 450 |
| arabidopsis | Arabidopsis thaliana | predicted IDRs | 18,762 | 2,469 | 2,991 |
| drosophila | Drosophila melanogaster | predicted IDRs | 9,514 | 1,686 | 2,191 |
| celegans | Caenorhabditis elegans | predicted IDRs | 10,951 | 1,569 | 1,989 |
| ecoli | Escherichia coli (strain K-12) | predicted IDRs | 546 | 44 | 55 |
| bsubtilis | Bacillus subtilis (strain 168) | predicted IDRs | 612 | 53 | 60 |
| haloferax | Haloferax volcanii (strain DS2) | predicted IDRs | 1,086 | 78 | 84 |
| mjannaschii | Methanocaldococcus jannaschii (strain DSM 2661) | predicted IDRs | 86 | 8 | 9 |
| gemmata | Gemmata obscuriglobus (UP000245802) | predicted IDRs | 2,295 | 231 | 260 |
| mimivirus | Acanthamoeba polyphaga mimivirus | predicted IDRs | 313 | 87 | 111 |
| vaccinia | Vaccinia virus (strain WR) | predicted IDRs | 49 | 5 | 5 |
| hhv1 | Human herpesvirus 1 (HSV-1) | predicted IDRs | 62 | 9 | 9 |
| hhv4_ebv | Human herpesvirus 4 (EBV) | predicted IDRs | 59 | 17 | 22 |
| hhv5_cmv | Human herpesvirus 5 (HCMV) | predicted IDRs | 122 | 4 | 4 |
| hhv8_kshv | Human herpesvirus 8 (KSHV) | predicted IDRs | 43 | 6 | 9 |
| **total** | | | **68,871** | **12,908** | **16,028** |

## Files

- **all_repeat_arrays.tsv**: one row per repeat array (all organisms).
- **all_proteins_screened.tsv**: one row per protein screened, including those with no repeats.
- **all_screen_records.jsonl.gz**: the full verified record for every protein (one JSON object per line), with
  per-copy start/end, verification status and linker lengths.

## all_repeat_arrays.tsv columns

- `array_id`: `SEQ_xxxxx_Fn`, the ID used on the website. `seq_id` is the protein, `array_idx` the array within it.
- `consensus`: x = any residue; [..] = alternatives; φ hydrophobic, ψ aliphatic, o hydroxyl, + positive, Ω aromatic; (x){a,b} = variable gap.
- `coordinates` / `instances`: 1-based inclusive spans and the copy sequences, comma-separated, in order.
- `sequence_context`: structured_like / disordered_like / mixed. `spacing`: tandem / periodic / dispersed.
- `flags`: structural-class flags (coiled_coil_heptad, charged_helical_rod, collagen_gxy).
- `site_group` (human only): the group shown on the highlights page: Known, Known motif, new place, Novel,
  In a functional region, Other. Counts in this file: Known 4,705, Other 1,989, In a functional region 307, Novel 284, not on highlights page 267, Known motif, new place 227.
  "not on highlights page" = arrays in very long proteins that are in this dump but not on the highlights page.
- `in_functional_region` / `functional_region`: whether the array lies in an annotated UniProt functional region, and its name.
- `citation`: a citation for the repeat itself, where the Known call rests on one (with any caveat).
- `other_reason`: why an array is in the Other group.
- `ortholog_decision` / `ortholog_tier` / `ortholog_retention` (human, yeast, Arabidopsis, Drosophila;
  disordered/mixed arrays): PASS or QUARANTINE from the ortholog check, its tier, and how many orthologs per clade
  keep the repeat. "not checked" = not part of the ortholog check (e.g. structured arrays).
- `herpesvirus_conservation` (HHV-1, EBV, HCMV, KSHV): cross-virus conservation class and genus/subfamily counts.
- `eggnog_og_cellular` / `eggnog_og_eukaryota` (human, S. cerevisiae, A. thaliana, D. melanogaster, C. elegans,
  B. subtilis): the protein's eggNOG orthologous group at the cellular-organisms and Eukaryota levels, from
  eggNOG-mapper. `eggnog_seed_is_self`: whether eggNOG-mapper's best hit was the protein itself.
- `cross_species_repeat_present_in` / `_absent_in` / `_no_ortholog_in` (same organisms; disordered/mixed arrays):
  the repeat searched for in the predicted-IDR segments of the protein's eggNOG orthologs in ten species
  (human, D. rerio, D. melanogaster, C. elegans, S. cerevisiae, S. pombe, D. discoideum, A. thaliana,
  C. reinhardtii, B. subtilis). Orthologs are the members of the narrowest eggNOG group the two species share
  (up to 25 tested). Present = at least one ortholog has two or more matches and the copies outnumber shuffled
  sequence (exact pattern: fold >= 2 or z >= 2.5; tolerant pattern: fold >= 2.5 and z >= 3). Against random
  proteins the same test is positive in 0.26% of cases, against orthologs in 10.1%.

## all_proteins_screened.tsv columns

The `eggnog_*` columns are as in all_repeat_arrays.tsv.
`residues_searched` is the number of residues given to the model: the full length for human, the predicted-IDR
residues for every other organism (`idr_segments` gives the spans).
