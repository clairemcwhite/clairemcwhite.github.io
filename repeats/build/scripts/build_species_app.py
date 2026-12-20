#!/usr/bin/env python3
"""Build the public per-species repeat viewers (human.html, yeast.html, arabidopsis.html).

Reuses the HTML template of scripts/build_review_app.py unchanged (that file and
index.html, the curation tool, are not touched) and turns it into a read-only
viewer: one organism per HTML file, no curator controls, styled to match the lab
site by scripts/viewer_theme.py.

    python3 scripts/build_species_app.py human          # -> human.html
    python3 scripts/build_species_app.py yeast          # -> yeast.html
    python3 scripts/build_species_app.py arabidopsis    # -> arabidopsis.html
    python3 scripts/build_species_app.py --all          # all of the above

Every model run found for the dataset (results/<name> = Carbon,
results/<name>_<model> = other models) becomes an entry in the page's Dataset
selector, Carbon first. With two runs the page also gets a "<A> vs <B>" button
that opens a model-comparison view computed from the two embedded runs.

Reduced datasets only hold the screened (disorder-rich) segments, while repeat
coordinates are full-protein. The embedded sequence is therefore rebuilt at full
length with 'X' at residues that were not screened; the page swaps in the real
sequence from UniProt when a protein is opened (needs internet).
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_review_app import HTML_TEMPLATE  # noqa: E402
from viewer_theme import restyle  # noqa: E402
import viewer_orthologs  # noqa: E402
import viewer_xspecies  # noqa: E402

SPECIES_LABEL = {
    "human": "Human (H. sapiens)",
    "yeast": "Yeast (S. cerevisiae)",
    "arabidopsis": "Arabidopsis (A. thaliana)",
    "drosophila": "Drosophila (D. melanogaster)",
    "vaccinia": "Vaccinia virus (strain WR)",
    "mimivirus": "Mimivirus (Acanthamoeba polyphaga mimivirus)",
    "ecoli": "E. coli (strain K-12)",
    "bsubtilis": "B. subtilis (strain 168)",
    "haloferax": "Haloferax volcanii (strain DS2)",
    "mjannaschii": "Methanocaldococcus jannaschii (strain DSM 2661)",
    "celegans": "C. elegans (Caenorhabditis elegans)",
    "gemmata": "Gemmata obscuriglobus (UP000245802)",
    "monosiga": "Monosiga brevicollis (choanoflagellate, UP000001357)",
    "spombe": "Schizosaccharomyces pombe (strain 972 / ATCC 24843)",
    "dictyostelium": "Dictyostelium discoideum (strain AX4, UP000002195)",
}
SPECIES_SHORT = {"human": "Human", "yeast": "Yeast", "arabidopsis": "Arabidopsis", "drosophila": "Drosophila", "vaccinia": "Vaccinia", "mimivirus": "Mimivirus", "ecoli": "E. coli", "bsubtilis": "B. subtilis", "haloferax": "H. volcanii", "mjannaschii": "M. jannaschii", "celegans": "C. elegans", "gemmata": "G. obscuriglobus", "monosiga": "M. brevicollis", "spombe": "S. pombe", "dictyostelium": "D. discoideum"}
# build/ sits inside the website's repeats/ folder; pages are written one level up.
OUT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUMAN = "human"  # full-length screen: data/blinded_proteome.tsv + results/screen_idr100
MASK = "X"
SPACER_RE = re.compile(r"-\{\d+\}-")
# Reduced datasets were screened as disordered regions plus 25 flanking residues.
# Repeats the model placed in structured sequence come from those flanks and can be
# fragments of a larger structured array (two WD blades of seven), so they are dropped.
DROP_CONTEXT_REDUCED = "structured_like"
SCOPE_NOTE = "Only disordered sequence was scanned for repeats"
SCOPE_NOTE_DETAIL = ("Each protein was cut down to its predicted disordered regions plus 25 residues on either side "
                     "before the screen. Repeats the model placed in structured sequence come from those flanks "
                     "and can be fragments of a larger structured array, so they are not shown.")

# Plain wording for a public reader: (old, new[, expected matches])
WORDING = [
    ("Sequence Overview: LLM Repeats, UniProt Domains/Repeats &amp; TOP-IDP Disorder", "Sequence overview"),
    (">LLM Repeats</text>", ">Repeats found</text>"),
    ("<title>LLM Motif #${rIdx + 1} (Copy ${iIdx + 1})", "<title>Repeat array ${rIdx + 1} (copy ${iIdx + 1})"),
    ("<span>LLM Motif #${idx + 1} (ticks = conserved positions)</span>", "<span>Repeat array ${idx + 1} (ticks = conserved positions)</span>"),
    ("<strong>Motif #${rIdx + 1}</strong>", "<strong>Repeat array ${rIdx + 1}</strong>"),
    ("copies${isIdr ? ' · IDR' : ''})", "copies${isIdr ? ', disordered' : ''})"),
    ("| Motif #${match.motifIndex + 1} (Copy ", "| Repeat array ${match.motifIndex + 1} (copy "),
    ('<span class="motif-name-badge">Motif #${idx + 1}</span>', '<span class="motif-name-badge">Repeat array ${idx + 1}</span>'),
    ("3D AlphaFold Structure &amp; Repeat Conserved Side-Chain Viewer (${up.accession})", "AlphaFold structure (${up.accession})"),
    ("Full Sequence Explorer (${seqLen} aa)", "Sequence (${seqLen} aa)"),
    ("Discovered Repeat Motifs (${repeats.length})", "Repeat arrays (${repeats.length})"),
    ('<span class="card-title">Repeat Motifs</span>', '<span class="card-title">Repeat arrays</span>'),
    ("No repeat motifs reported by model", "No repeat called in this protein"),
    ("Check the UniProt annotations above and Full Sequence Explorer to audit this negative call.", "UniProt's annotations and the full sequence are shown above."),
    ("No repeats identified by LLM", "No repeat called"),
    ("'&check; Exact Matched' : '&times; Mismatch'", "'&check; All copies found verbatim' : '&times; Not all copies found'"),
    ("LLM Analyst Rationale", "Model's description"),
    ("Coordinates (Click to Scroll)", "Position (click to scroll)"),
    ("Subsequence (${numCopies}) — Conserved Positions Highlighted", "Copies (${numCopies}), conserved positions highlighted"),
    ("${rep.sequence_context || 'disordered_like'}</span>", "${(rep.sequence_context || 'disordered_like').replace(/_/g, '-')}</span>"),
    ("&check; ${inst.status || 'verified'}</span>", "&check; ${(inst.status || 'verified').replace(/_/g, ' ')}</span>"),
    (">Repeats Only</button>", ">With repeats</button>"),
    (">No Repeats</button>", ">No repeats</button>"),
    (">IDR</button>", ">Disordered</button>"),
    ("Motif Coloring:", "Color:"),
    (">Conserved Positions (Same Color)</button>", ">Conserved positions</button>"),
    (">Fixed vs Phys</button>", ">Fixed vs. similar</button>"),
    (">Full Span</button>", ">Whole copy</button>"),
    ("'Compact Scroll' : 'Expand All Lines'", "'Collapse' : 'Show all lines'", 2),
    ("'Stop Spin' : 'Spin 3D'", "'Stop' : 'Spin'", 2),
    (">Conserved Side Chains in 3D</div>", ">Side chains</div>"),
    (">Conserved Side Chains (Physicochemical Color)</option>", ">Conserved side chains (physicochemical color)</option>"),
    (">Conserved Side Chains (Same Motif Color)</option>", ">Conserved side chains (same color)</option>"),
    (">All Repeat Side Chains</option>", ">All repeat side chains</option>"),
    (">Backbone Ribbon Only</option>", ">Backbone ribbon only</option>"),
    (">3D Sequence / IDR Labels</div>", ">Labels</div>"),
    (">Hide 3D Labels</option>", ">Labels hidden</option>"),
    (">Non-Repeat Backbone</div>", ">Rest of the protein</div>"),
    (">Focus / Zoom to Repeat</div>", ">Zoom to a repeat</div>"),
    ("Retry UniProt API (${up.accession})", "UniProt annotations did not load. Retry"),
    ("Symbol Notation & Discovery Guidelines", "Reading the consensus"),
    ("Consensus Symbol Key (1 token = 1 residue position)", "Consensus symbols (one token = one residue position)"),
    ("Live UniProt Domain & Repeat Annotations", "UniProt annotations"),
    ("the app automatically queries <code>rest.uniprot.org/uniprotkb/{accession}.json</code> to plot", "the page asks UniProt for the entry and plots its"),
    ("directly onto the Sequence Overview track", "on the sequence overview"),
    ("Keyboard Shortcuts</h4>", "Keyboard shortcuts</h4>"),
    ("<th>Meaning / Residues</th>", "<th>Meaning</th>"),
]

COMPARE_BUTTON = """      <button id="compareBtn" class="btn btn-default" title="Compare the two model runs on the same sequences">Compare models</button>

"""

COMPARE_BLOCK = r"""
  <!-- Model comparison (added by build_species_app.py when a dataset has two model runs) -->
  <div id="compareModal" class="modal-overlay">
    <div class="modal-box">
      <div class="modal-header">
        <div class="modal-title" id="cmpTitle">Model comparison</div>
        <button id="closeCompareModal" class="modal-close-btn">&times;</button>
      </div>
      <div class="modal-body" id="cmpBody"></div>
    </div>
  </div>
  <script>
  (function () {
    const A = EMBEDDED_BUNDLE.datasets[0], B = EMBEDDED_BUNDLE.datasets[1];
    const btn = document.getElementById('compareBtn');
    if (!A || !B) { if (btn) btn.style.display = 'none'; return; }
    const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
    const nameA = cap(A.id.split('_').pop()), nameB = cap(B.id.split('_').pop());
    const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const fmt = n => n.toLocaleString('en-US');
    btn.textContent = nameA + ' vs ' + nameB;

    const famSet = rep => {
      const s = new Set();
      for (const i of (rep.verified_instances || [])) {
        if (i.verified && i.start && i.end) for (let p = i.start; p <= i.end; p++) s.add(p);
      }
      return s;
    };
    const overlap = (x, y) => { let n = 0; for (const v of x) if (y.has(v)) n++; return n; };
    const matched = (s, others) => s.size > 0 && others.some(o => o.size > 0 && overlap(s, o) / Math.min(s.size, o.size) >= 0.5);

    let model = null;
    function compute() {
      const byB = new Map(B.data.map(r => [r.seq_id, r]));
      const T = { paired: 0, both: 0, aOnly: 0, bOnly: 0, neither: 0, famA: 0, famB: 0, famAm: 0, famBm: 0, copA: 0, copB: 0 };
      const rows = [];
      for (const ra of A.data) {
        const rb = byB.get(ra.seq_id);
        if (!rb) continue;
        T.paired++;
        const fa = (ra.repeats || []).map(rep => ({ rep, set: famSet(rep) }));
        const fb = (rb.repeats || []).map(rep => ({ rep, set: famSet(rep) }));
        const ha = !!ra.has_repeat, hb = !!rb.has_repeat;
        fa.forEach(f => { f.m = matched(f.set, fb.map(x => x.set)); T.famA++; T.famAm += f.m; T.copA += (f.rep.instances || []).length; });
        fb.forEach(f => { f.m = matched(f.set, fa.map(x => x.set)); T.famB++; T.famBm += f.m; T.copB += (f.rep.instances || []).length; });
        if (!ha && !hb) { T.neither++; continue; }
        let cls;
        if (ha && hb) { T.both++; cls = (fa.every(f => f.m) && fb.every(f => f.m)) ? 'same' : 'differ'; }
        else if (ha) { T.aOnly++; cls = 'aOnly'; }
        else { T.bOnly++; cls = 'bOnly'; }
        const ua = new Set(), ub = new Set();
        fa.forEach(f => f.set.forEach(v => ua.add(v))); fb.forEach(f => f.set.forEach(v => ub.add(v)));
        const inter = overlap(ua, ub), union = ua.size + ub.size - inter;
        rows.push({
          sid: ra.seq_id, up: ra.uniprot || {}, len: ra.seq_length || 0, cls, fa, fb,
          jac: union ? inter / union : 0,
          copies: Math.max(fa.reduce((n, f) => n + (f.rep.instances || []).length, 0), fb.reduce((n, f) => n + (f.rep.instances || []).length, 0))
        });
      }
      rows.sort((x, y) => y.copies - x.copies);
      model = { T, rows };
    }

    const CLS = [
      ['aOnly', () => nameA + ' only'], ['bOnly', () => nameB + ' only'],
      ['differ', () => 'Both, different repeats'], ['same', () => 'Both, same repeats'], ['all', () => 'All']
    ];
    let filter = 'aOnly', query = '';

    function track(r) {
      const W = 190, x = p => (p - 1) / Math.max(r.len, 1) * W;
      const lane = (fams, y, cls) => `<rect class="cmp-lane-base" x="0" y="${y + 2}" width="${W}" height="2"/>` +
        fams.map(f => (f.rep.verified_instances || []).filter(i => i.start && i.end).map(i =>
          `<rect x="${x(i.start).toFixed(1)}" y="${y}" width="${Math.max(1.5, x(i.end + 1) - x(i.start)).toFixed(1)}" height="6" class="${cls}"/>`).join('')).join('');
      return `<svg width="${W}" height="20" role="img" aria-label="repeat positions, ${nameA} above ${nameB}">${lane(r.fa, 2, 'cmp-lane-a')}${lane(r.fb, 12, 'cmp-lane-b')}</svg>`;
    }
    const famCell = fams => fams.length ? fams.map(f =>
      `<span class="cmp-fam${f.m ? '' : ' only'}" title="${esc(f.rep.consensus)} (${esc(f.rep.spacing)}, ${esc(f.rep.sequence_context)}, ${esc(f.rep.confidence)} confidence)">${esc(f.rep.consensus)} <i>&times;${(f.rep.instances || []).length}</i></span>`).join('')
      : '<span class="cmp-note">no repeat called</span>';

    function renderRows() {
      const q = query.trim().toLowerCase();
      const rows = model.rows.filter(r => (filter === 'all' || r.cls === filter) &&
        (!q || [r.up.gene_name, r.up.accession, r.up.description, r.sid].some(v => v && String(v).toLowerCase().includes(q))));
      document.getElementById('cmpRows').innerHTML = rows.map(r => `
        <tr data-sid="${esc(r.sid)}" data-ds="${r.cls === 'bOnly' ? B.id : A.id}">
          <td><span class="cmp-gene">${esc(r.up.gene_name || r.sid)}</span><span class="cmp-note">${esc(r.up.accession || '')}, ${r.len} aa</span></td>
          <td>${track(r)}</td>
          <td>${famCell(r.fa)}</td>
          <td>${famCell(r.fb)}</td>
          <td>${r.cls === 'same' || r.cls === 'differ' ? Math.round(r.jac * 100) + '%' : '&ndash;'}</td>
        </tr>`).join('') || '<tr><td colspan="5" class="cmp-note">No proteins match.</td></tr>';
      document.getElementById('cmpCount').textContent = fmt(rows.length) + ' proteins';
    }

    function render() {
      if (!model) compute();
      const { T, rows } = model;
      const n = c => rows.filter(r => r.cls === c).length;
      const either = T.both + T.aOnly + T.bOnly;
      document.getElementById('cmpTitle').textContent = `${nameA} vs ${nameB} on the same ${fmt(T.paired)} sequences`;
      const stat = (label, a, b) => `<div class="cmp-stat"><div class="cmp-stat-label">${label}</div><div class="cmp-stat-vals">
        <div class="cmp-a"><span class="cmp-dot"></span>${fmt(a)}<small>${nameA}</small></div>
        <div class="cmp-b"><span class="cmp-dot"></span>${fmt(b)}<small>${nameB}</small></div></div></div>`;
      const bar = (parts) => `<div class="cmp-bar">${parts.map(p => `<div class="${p[1]}" style="flex:${p[0]}" title="${esc(p[2])}">${fmt(p[0])}</div>`).join('')}</div>
        <div class="cmp-bar-caption">${parts.map(p => `<span class="${p[1]}"><span class="cmp-dot"></span>${esc(p[2])}</span>`).join('')}</div>`;
      document.getElementById('cmpBody').innerHTML = `
        <div class="cmp-stats">
          ${stat('Proteins with a repeat', T.both + T.aOnly, T.both + T.bOnly)}
          ${stat('Repeat arrays', T.famA, T.famB)}
          ${stat('Repeat copies', T.copA, T.copB)}
        </div>
        <div>
          <div class="cmp-h">${fmt(either)} proteins where either model called a repeat</div>
          ${bar([[T.both, 'cmp-both', 'Both models'], [T.aOnly, 'cmp-a', nameA + ' only'], [T.bOnly, 'cmp-b', nameB + ' only']])}
        </div>
        <div class="cmp-pair">
          <div><div class="cmp-h">${nameA}'s ${fmt(T.famA)} repeat arrays</div>
            ${bar([[T.famAm, 'cmp-both', 'Also found by ' + nameB], [T.famA - T.famAm, 'cmp-a', 'Missed by ' + nameB]])}</div>
          <div><div class="cmp-h">${nameB}'s ${fmt(T.famB)} repeat arrays</div>
            ${bar([[T.famBm, 'cmp-both', 'Also found by ' + nameA], [T.famB - T.famBm, 'cmp-b', 'Missed by ' + nameA]])}</div>
        </div>
        <div class="cmp-note">A repeat array counts as found by the other model when at least half of its residues (of the smaller of the two) overlap a repeat array the other model called in the same protein. Bold consensus in the table = no counterpart in the other model.</div>
        <div class="cmp-chips">
          ${CLS.map(c => `<button class="cmp-chip${filter === c[0] ? ' active' : ''}" data-cls="${c[0]}">${c[1]()} (${fmt(c[0] === 'all' ? rows.length : n(c[0]))})</button>`).join('')}
          <input id="cmpSearch" type="search" placeholder="Search gene or accession" value="${esc(query)}" aria-label="Search gene or accession">
          <span id="cmpCount" class="cmp-note"></span>
        </div>
        <div class="cmp-scroll"><table class="cmp-table">
          <thead><tr><th>Protein</th><th>Positions (<span class="cmp-a"><span class="cmp-dot"></span></span>${nameA} / <span class="cmp-b"><span class="cmp-dot"></span></span>${nameB})</th><th>${nameA} repeats</th><th>${nameB} repeats</th><th title="Share of repeat residues called by both models">Residue overlap</th></tr></thead>
          <tbody id="cmpRows"></tbody></table></div>
        <div class="cmp-note">Sorted by number of copies. Click a row to open the protein.</div>`;
      renderRows();
    }

    const modal = document.getElementById('compareModal');
    btn.addEventListener('click', () => { render(); modal.classList.add('open'); });
    document.getElementById('closeCompareModal').addEventListener('click', () => modal.classList.remove('open'));
    modal.addEventListener('click', e => {
      if (e.target === modal) { modal.classList.remove('open'); return; }
      const chip = e.target.closest('.cmp-chip');
      if (chip) { filter = chip.dataset.cls; render(); return; }
      const tr = e.target.closest('tr[data-sid]');
      if (tr) {
        const sel = document.getElementById('datasetSelect');
        if (sel.value !== tr.dataset.ds) { sel.value = tr.dataset.ds; sel.dispatchEvent(new Event('change')); }
        state.activeSeqId = tr.dataset.sid;
        renderProteinList();
        renderActiveDetail();
        modal.classList.remove('open');
      }
    });
    modal.addEventListener('input', e => { if (e.target.id === 'cmpSearch') { query = e.target.value; renderRows(); } });
    window.__cmpModel = () => { if (!model) compute(); return model.T; };
  })();
  </script>
</body>"""


def load_key(dataset):
    key = {}
    path = "data/.private_key/uniprot_key.tsv" if dataset == HUMAN else f"data/.private_key/{dataset}_uniprot_key.tsv"
    with open(path, encoding="utf-8") as f:
        header = next(f).rstrip("\n").split("\t")
        for line in f:
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            row["length"] = int(row["length"])
            if row.get("retained_aa"):
                row["retained_aa"] = int(row["retained_aa"])
            key[row.pop("seq_id")] = row
    return key


def load_full_length_sequences(dataset, key):
    """seq_id -> full-length string, 'X' where the residue was not screened."""
    seqs, problems = {}, []
    path = "data/blinded_proteome.tsv" if dataset == HUMAN else f"data/datasets/{dataset}/blinded_proteome.tsv"
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            sid, _, reduced = line.rstrip("\n").split("\t")[:3]
            k = key.get(sid)
            if not k:
                continue
            if not k.get("segs"):  # full-length dataset
                seqs[sid] = reduced
                continue
            residues = SPACER_RE.sub("", reduced)
            segs = [tuple(int(x) for x in s.split("-")) for s in k["segs"].split(",")]
            if sum(e - s + 1 for s, e in segs) != len(residues):
                problems.append(sid)
                continue
            full = [MASK] * k["length"]
            pos = 0
            for s, e in segs:
                n = e - s + 1
                full[s - 1:e] = residues[pos:pos + n]
                pos += n
            seqs[sid] = "".join(full)
    return seqs, problems


def find_runs(dataset):
    """[(model, results_dir)] with Carbon first."""
    runs = []
    base = "screen_idr100" if dataset == HUMAN else dataset
    if os.path.exists(f"results/{base}/verified_unblinded.json"):
        runs.append(("carbon", f"results/{base}"))
    dataset = base
    for d in sorted(os.listdir("results")):
        if d.startswith(dataset + "_") and os.path.exists(f"results/{d}/verified_unblinded.json"):
            model = d[len(dataset) + 1:]
            if model.startswith("set_") or model.endswith("_controls"):
                continue  # internal test / control subsets, not public model runs
            runs.append((model, f"results/{d}"))
    return runs


def cut(html, start, end):
    """Remove everything from the unique marker `start` up to (not including) the unique marker `end`."""
    if html.count(start) != 1 or html.count(end) != 1:
        raise SystemExit(f"Template changed; cut markers not unique:\n{start[:80]}\n{end[:80]}")
    i, j = html.index(start), html.index(end)
    if j < i:
        raise SystemExit("Template changed; cut markers out of order")
    return html[:i] + html[j:]


def patch_template(dataset, label, n_runs=1, siblings=(), reduced=False):
    """Checked edits to the shared template; fails loudly if it drifts."""
    html = HTML_TEMPLATE
    # Labels in sentence case, no letter-spaced capitals.
    html, n = re.subn(r"text-transform: uppercase;(\s*letter-spacing: [^;]+;)?", "", html)
    if n < 5:
        raise SystemExit("Template changed; uppercase label rules not found")
    # Curation keyboard shortcuts (keep j/k navigation, ? and Esc).
    html = cut(html, "        } else if (e.key === 's' || e.key === 'S') {", "        } else if (e.key === '?') {")
    html = cut(html, "          <li><kbd>S</kbd> : Mark currently selected", "          <li><kbd>?</kbd> : Toggle this help dialog</li>")
    nav = "".join(
        '<a href="%s.html"%s>%s</a>' % (d, ' aria-current="page"' if d == dataset else "", SPECIES_SHORT.get(d, d.capitalize()))
        for d in siblings)
    edits = [
        ("<title>Protein Repeat & IDR Motif Reviewer</title>",
         f"<title>Protein repeats: {label}</title>"),
        ("""      <div class="brand-icon">Ω</div>
      <div>
        <div class="brand-title">
          Repeat Reviewer
          <span class="brand-badge">LLM Discovery + UniProt Studio</span>
        </div>
      </div>""",
         f"""      <a class="back-link" href="highlights.html" style="font-size:var(--text-sm);color:var(--color-muted);text-decoration:none;white-space:nowrap;margin-right:var(--space-sm)">&larr; Highlights</a>
      <a class="brand-title" href="highlights.html" title="Back to the repeat screen highlights">Protein repeats</a>
      <nav class="species-nav" aria-label="Organism">{nav}</nav>"""),
        ('<label for="datasetSelect">Dataset:</label>', '<label for="datasetSelect">Model:</label>'),
        ("        Repeats TSV\n", "        Download repeats (TSV)\n"),
        ('<button id="closeHelpModalBtn" class="btn btn-primary">Got it</button>',
         '<button id="closeHelpModalBtn" class="btn btn-default">Close</button>'),
        # read-only: curation is neither loaded, shown nor saved
        ('<div class="curator-decision-box" id="curatorDecisionBox"></div>', ""),
        ("const savedCuration = localStorage.getItem('repeat_reviewer_curation');", "const savedCuration = null;"),
        ("localStorage.setItem('repeat_reviewer_curation', JSON.stringify(state.curation));", ""),
        ("""'repeat_seq', 'flank_n10', 'flank_c10',
        'review_status', 'review_is_slim', 'review_novelty'""", """'repeat_seq', 'flank_n10', 'flank_c10'"""),
        ("""c.seq, fn, fc,
              cur.status || 'pending', Boolean(cur.isSlim || cur.status === 'slim'), cur.novelty || ''""", "c.seq, fn, fc"),
        # 3D defaults: conserved side chains in the motif colour, labels hidden
        ("afSidechainMode: 'conserved_phys',", "afSidechainMode: 'conserved_motif',"),
        ("afLabelMode: 'auto_idr',", "afLabelMode: 'none',"),
        # wording
        ('<span class="metric-label">Proteins:</span>', '<span class="metric-label">Proteins screened</span>'),
        ('<span class="metric-label">Has Repeats:</span>', '<span class="metric-label">With a repeat</span>'),
        ('<span class="metric-label">Motif Families:</span>', '<span class="metric-label">Repeat arrays</span>'),
        ('<span class="metric-label">Total Instances:</span>', '<span class="metric-label">Repeat copies</span>'),
        ('<span class="metric-label">Exact Substring Match:</span>', '<span class="metric-label">Copies found verbatim in the sequence</span>'),
        ("${repeats.length} distinct repeat ${repeats.length === 1 ? 'motif' : 'motifs'}",
         "${repeats.length} repeat ${repeats.length === 1 ? 'array' : 'arrays'}"),
    ] + WORDING + [
        ("'Blinded human protein record'", "''"),
        # explain the X-masked stretches
        ("""<span class="badge badge-length" style="font-size: 12px;">${seqLen} residues</span>""",
         """<span class="badge badge-length" style="font-size: 12px;">${seqLen} residues</span>
                  ${up.segs && up.retained_aa < seqLen ? `<span class="badge badge-length" style="font-size: 12px;" title="Only disorder-rich segments were screened. Residues outside them show as X until the full sequence loads from UniProt.">screened ${up.retained_aa} aa: ${up.segs}</span>` : ''}"""),
        # fill in the unscreened residues from UniProt when a protein is opened
        ("""      if (up.accession) {
        fetchUniProtAnnotations(up.accession);
      }

      // 1. Hero / Header Box""",
         """      if (up.accession) {
        fetchUniProtAnnotations(up.accession);
        ensureFullSequence(rec);
      }

      // 1. Hero / Header Box"""),
        ("""    // Fetch UniProt entry annotations from official REST API
    async function fetchUniProtAnnotations(accession) {""",
         """    // Reduced datasets embed only the screened segments ('X' elsewhere):
    // fetch the full sequence once and swap it in if the screened residues agree.
    const fullSeqState = {};
    async function ensureFullSequence(rec) {
      const sid = rec.seq_id;
      const acc = rec.uniprot && rec.uniprot.accession;
      const cur = state.sequences[sid] || '';
      if (!acc || fullSeqState[sid] || cur.indexOf('X') === -1) return;
      fullSeqState[sid] = 'loading';
      try {
        const resp = await fetch(`https://rest.uniprot.org/uniprotkb/${acc}.fasta`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const full = (await resp.text()).split('\\n').filter(l => l && l[0] !== '>').join('').trim();
        let ok = full.length === cur.length;
        for (let i = 0; ok && i < cur.length; i++) {
          if (cur[i] !== 'X' && cur[i] !== full[i]) ok = false;
        }
        if (!ok) { fullSeqState[sid] = 'mismatch'; return; }
        state.sequences[sid] = full;
        fullSeqState[sid] = 'done';
        if (state.activeSeqId === sid) renderActiveDetail();
      } catch (e) {
        fullSeqState[sid] = null;
      }
    }

    // Fetch UniProt entry annotations from official REST API
    async function fetchUniProtAnnotations(accession) {"""),
    ]
    # opening view: proteins with a repeat, sorted by gene name
    edits += [
        ('<button class="filter-pill active" data-filter="repeat" data-val="all">All</button>',
         '<button class="filter-pill" data-filter="repeat" data-val="all">All</button>'),
        ('<button class="filter-pill" data-filter="repeat" data-val="yes">With repeats</button>',
         '<button class="filter-pill active" data-filter="repeat" data-val="yes">With repeats</button>'),
        ("      filters: {\n        repeat: 'all',", "      filters: {\n        repeat: 'yes',"),
        ('<option value="gene">Gene (A-Z)</option>', '<option value="gene" selected>Gene (A-Z)</option>'),
        ("      sort: 'default',", "      sort: 'gene',"),
    ]
    if reduced:
        edits += [
            # structured-context repeats are not embedded, so the pill would always be empty
            ('          <button class="filter-pill" data-filter="context" data-val="structured_like">Structured</button>\n', ""),
            ("""    <div class="metric-item" style="margin-left: auto;">
      <span class="metric-label">Curation Progress:</span>""",
             f"""    <div class="metric-item scope-note" style="margin-left: auto; cursor: help;" title="{SCOPE_NOTE_DETAIL}">
      <span class="metric-label">{SCOPE_NOTE} <span aria-hidden="true">(?)</span></span>
    </div>

    <div class="metric-item" style="margin-left: auto;">
      <span class="metric-label">Curation Progress:</span>"""),
        ]
    if n_runs < 2:
        edits.append(("<body>", '<body class="single-run">'))
    if n_runs >= 2:
        edits += [
            ('      <button id="themeToggleBtn"', COMPARE_BUTTON + '      <button id="themeToggleBtn"'),
            ("</body>", COMPARE_BLOCK),
        ]
    for edit in edits:
        old, new = edit[0], edit[1]
        want = edit[2] if len(edit) > 2 else 1
        if html.count(old) != want:
            raise SystemExit(f"Template changed; expected {want} match(es), found {html.count(old)}, for:\n{old[:120]}")
        html = html.replace(old, new)
    return html


HASH_SEARCH = ("      const hq=/^#q=/.test(location.hash)?decodeURIComponent(location.hash.slice(3)):'';\n"
               "      if(hq){const si=document.getElementById('searchInput');si.value=hq;si.dispatchEvent(new Event('input'))}\n")


def build(dataset, out_path=None, siblings=()):
    label = SPECIES_LABEL.get(dataset, dataset.capitalize())
    key = load_key(dataset)
    seqs, problems = load_full_length_sequences(dataset, key)
    runs = find_runs(dataset)
    if not runs:
        raise SystemExit(f"No results/{dataset}*/verified_unblinded.json found")

    reduced = any(k.get("segs") for k in key.values())
    datasets, used = [], set()
    n_copies = n_bad = n_dropped = n_emptied = 0
    orth = xs = None
    for model, res_dir in runs:
        with open(f"{res_dir}/verified_unblinded.json", encoding="utf-8") as f:
            data = json.load(f)
        if model == "carbon":  # ortholog check was run on the Carbon calls
            orth = viewer_orthologs.attach(dataset, data, key) or orth
            xs = viewer_xspecies.attach(dataset, data, key) or xs
        n_pos = 0
        for rec in data:
            used.add(rec["seq_id"])
            if reduced and rec.get("repeats"):
                kept = [r for r in rec["repeats"] if r.get("sequence_context") != DROP_CONTEXT_REDUCED]
                n_dropped += len(rec["repeats"]) - len(kept)
                n_emptied += bool(not kept)
                rec["repeats"] = kept
                rec["has_repeat"] = bool(kept)
            n_pos += bool(rec.get("repeats"))
            seq = seqs.get(rec["seq_id"], "")
            for rep in rec.get("repeats") or []:
                for inst in rep.get("verified_instances") or []:
                    if inst.get("start") and inst.get("end"):
                        n_copies += 1
                        if seq[inst["start"] - 1:inst["end"]] != inst["subsequence"]:
                            n_bad += 1
        datasets.append({
            "id": f"{dataset}_{model}",
            "label": model.capitalize(),
            "data": data,
        })

    bundle = {
        "datasets": datasets,
        "sequences": {s: seqs[s] for s in sorted(used) if s in seqs},  # sorted: same bytes on every build
        "uniprot_keys": {s: key[s] for s in sorted(used) if s in key},
    }
    html = wording(restyle(patch_template(dataset, label, len(runs), siblings, reduced)))
    if xs:  # before the ortholog check, which then sits above it
        html = viewer_xspecies.patch(html)
    if orth:
        html = viewer_orthologs.patch(html, dataset)
    # #q=GENE in the URL pre-fills the protein search (highlights links into the catalogs this way)
    boot = "      setupEventListeners();\n      renderMetrics();\n"
    if html.count(boot) == 1:
        html = html.replace(boot, "      setupEventListeners();\n" + HASH_SEARCH + "      renderMetrics();\n")
    html = html.replace("__BUNDLE_JSON__", json.dumps(bundle))
    out_path = out_path or os.path.join(OUT_DIR, f"{dataset}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"{out_path}: {len(html) / 1e6:.1f} MB")
    if len(html.encode("utf-8")) > 20e6:   # Cloudflare Pages refuses files over 25 MiB
        from split_bundle import split
        split(out_path)
    for d in datasets:
        n_pos = sum(bool(r.get("repeats")) for r in d["data"])
        print(f"  {d['label']}: {len(d['data']):,} of {len(key):,} screened, {n_pos:,} with repeats")
    print(f"  coordinate check: {n_copies - n_bad:,} / {n_copies:,} repeat copies match the embedded sequence")
    if reduced:
        print(f"  dropped {n_dropped:,} structured-context repeat families (all runs); "
              f"{n_emptied:,} protein records left with no repeat")
    if xs:
        print(f"  cross-species line attached to {xs[0]:,} / {xs[1]:,} compared arrays")
    if orth:
        print(f"  ortholog check attached to {orth[0]:,} / {orth[1]:,} checked arrays")
    if problems:
        print(f"  WARNING: {len(problems)} sequences did not match their segment map, e.g. {problems[:3]}")
    return n_bad


def wording(html):
    """Site wording rules on the page chrome (not the embedded data): 'repeat array', no 'reviewer'."""
    for a, b in [("Repeat families", "Repeat arrays"), ("repeat families", "repeat arrays"),
                 ("Repeat family", "Repeat array"), ("repeat family", "repeat array"),
                 ("open the protein in the reviewer.", "open the protein.")]:
        html = html.replace(a, b)
    return html


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dataset", nargs="?", help="name under data/datasets/ (yeast, arabidopsis, ...)")
    p.add_argument("--all", action="store_true", help="build every dataset that has results")
    p.add_argument("--out", default=None, help="output path (default <out-dir>/<dataset>.html)")
    p.add_argument("--out-dir", default=None, help="where pages go (default: the site's repeats/ folder, one level above build/)")
    a = p.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    global OUT_DIR
    OUT_DIR = os.path.abspath(a.out_dir) if a.out_dir else OUT_DIR
    # Public organisms only (data/datasets also holds test sets such as yeast_set_a).
    available = [d for d in [HUMAN] + sorted(x for x in os.listdir("data/datasets") if x != HUMAN) if d in SPECIES_SHORT and find_runs(d)]
    if a.all:
        names = available
    elif a.dataset:
        names = [a.dataset]
    else:
        p.error("give a dataset name or --all")
    # herpesviruses.html is built by build_hhv_app.py (four viruses in one page) but shares the nav
    nav = available + (["herpesviruses"] if os.path.exists(os.path.join(OUT_DIR, "herpesviruses.html")) else [])
    SPECIES_SHORT.setdefault("herpesviruses", "Herpesviruses")
    for n in names:
        build(n, a.out if not a.all else None, siblings=nav)


if __name__ == "__main__":
    main()
