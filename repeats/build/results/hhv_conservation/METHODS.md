# HHV repeat conservation check

Covers the 44 repeat arrays in results/hhv1, hhv4_ebv, hhv5_cmv, hhv8_kshv.

## Comparator sets (UniProt reference proteomes)
- HHV-1: genus (Simplexvirus) HSV-2 UP000001874, chimp herpesvirus UP000143361, B virus UP000110594, SA8 UP000137988; subfamily (Alphaherpesvirinae) VZV UP000002602, BoHV-1 UP000148956
- EBV: genus (Lymphocryptovirus) rhesus LCV UP000201521, marmoset LCV UP000202809; subfamily KSHV UP000000942
- HCMV: genus (Cytomegalovirus) chimp CMV UP000099188, rhesus CMV UP000161430, owl monkey CMV UP000113968, squirrel monkey CMV UP000097892; subfamily HHV-6B UP000006930, HHV-7 UP000098510
- KSHV: genus (Rhadinovirus) RRV UP000122166; subfamily HVS UP000000587, MHV68 UP000175018, EBV UP000153037

## Pipeline
1. Ortholog call: Smith-Waterman (BLOSUM62, gap 11/1) of each repeat-bearing protein against every protein of each comparator proteome; reciprocal-best-hit against the query's own proteome (>=90% of the reciprocal best score). Repeated with low-complexity masking (12-aa window, Shannon entropy < 2.2 bits) and the ortholog retained only if masked bit score >= 35 (or >= 80 unmasked within the genus) — this stops compositionally biased IDRs from pairing proteins that are not orthologous.
2. Region transfer: SW traceback maps the repeat interval onto the ortholog; when < 20% of the region aligns the flanking aligned anchors are used, otherwise the whole protein.
3. Repeat retention, two independent tests in the mapped window:
   - consensus scan: the Carbon consensus (with its symbol classes) matched allowing 20% mismatches at specified positions; >= 2 non-overlapping copies AND >= expected+2 from 50 shuffles of the same window.
   - unit scan: the ortholog's own residues at the position of each query instance are taken as the unit and rescanned by BLOSUM62 at 50% of self-score; >= 2 copies AND >= expected+2 from 30 shuffles. This catches arrays that drifted away from the human consensus but are still arrays.
   A comparator counts as repeat-positive if the consensus test passes, or the unit test passes for units >= 8 aa (short units are too permissive for the unit test alone).
4. Class: CONSERVED_DEEP (repeat-positive outside the genus), CONSERVED_GENUS (inside the genus only), LINEAGE_SPECIFIC (orthologs exist, no repeat), NO_ORTHOLOG (no ortholog passes step 1).

## Results
hhv1 5/9 CONSERVED_GENUS, 4 LINEAGE_SPECIFIC
ebv 9/22 CONSERVED_GENUS, 9 LINEAGE_SPECIFIC, 4 NO_ORTHOLOG
hcmv 1/4 CONSERVED_GENUS, 3 LINEAGE_SPECIFIC
kshv 0/9 CONSERVED_GENUS, 7 LINEAGE_SPECIFIC, 2 NO_ORTHOLOG

No array is repeat-positive outside its genus. Note the comparator depth is uneven: KSHV has one genus comparator (RRV) and HCMV's old-world/new-world CMVs span a much wider divergence than the HHV-1 simplexviruses, so the classes are not directly comparable across the four viruses.
