#!/usr/bin/env python3
"""Lab-site styling for the public repeat viewers (checked with Hallmark v2.0.0, app scope).

restyle(html) takes the patched viewer page from build_species_app.py and replaces its
system (colour, type, radius, shadow, motion, controls) with the McWhite Lab site's look,
the one repeats/highlights.html uses: near-white page, grey ink, teal links, system sans.
The layout, the markup and every script stay as they are. (An Almanac-theme version was
tried on 2026-11-23 and dropped at Claire's request.)

How it works
- The template's stylesheet is kept for its layout but rewritten mechanically: the old
  token blocks are replaced by the lab palette under the same names, literal colours are
  lifted into tokens, radii/shadows/transitions/spacing are put on the theme's scale,
  and rules for the removed curator tools are dropped.
- THEME_CSS (below) is appended and has the last word on surfaces, type and controls.
- The six repeat-family colours are defined once (FAMILY_HUES) and written both to the
  CSS tokens and to the hex palettes the 3D viewer uses.
"""

import math
import re

STAMP = """/* Hallmark · shape: app screen · genre: editorial · theme: brand (McWhite Lab site: grey ink, teal links, system sans) · redesign: restyle
 * nav: kept (top bar: title, organism links, model picker) · signature: kept (the sequence with its repeat copies marked) · states: full, UniProt loading and failed, structure loading and failed, no repeat called
 * axes: light/system-sans/chromatic-teal · posture: restrained · contrast: pass · v2.0.0 */
/* Hallmark · pre-emit critique: P4 H4 E3 S4 R4 V3 · weakest: V, the layout is the curation tool's and is kept at this depth */
/* Hallmark · answered F7 · wells, index rows and form fields each share one recipe by role, the same one the highlights page uses */
/* Hallmark · answered F4 · this viewer has no filled primary action, the flagged controls are outlined toggles on the panel */
"""

# Repeat-family colours: (name, hue). One lightness/chroma recipe for all six, kept clear
# of the theme's magenta accent (hue 350).
FAMILY_HUES = [("blue", 255), ("green", 160), ("ochre", 80), ("rust", 35), ("violet", 300), ("teal", 205)]
FAMILY_MAIN = (46, 0.125)     # L%, C: conserved positions, track blocks
FAMILY_PHYS = (70, 0.085)     # physicochemically conserved positions
FAMILY_TINT = (89, 0.030)     # whole-copy wash
FAMILY_EDGE = (72, 0.070)
SHADE_LIGHT = (78, 0.085)     # 3D: first copy
SHADE_DARK = (30, 0.105)      # 3D: last copy


# Side-chain chemistry classes: (token, residues, L%, C, hue)
CHEM = [("hydrophobic", "AVILM", 60, 0.120, 80), ("aromatic", "FYW", 50, 0.130, 300), ("basic", "KR", 50, 0.130, 255),
        ("acidic", "DE", 52, 0.170, 27), ("polar", "STNQ", 52, 0.110, 160), ("proline", "P", 55, 0.130, 10),
        ("glycine", "G", 62, 0.020, 245), ("cysteine", "C", 72, 0.130, 100), ("histidine", "H", 55, 0.090, 205)]
CHEM_OTHER = (78, 0.012, 245)
# old inline legend colour -> chemistry token
CHEM_LEGEND = {"#3b82f6": "basic", "#ef4444": "acidic", "#f59e0b": "hydrophobic", "#a855f7": "aromatic", "#10b981": "polar", "#ec4899": "proline"}


def oklch_hex(L, C, h):
    """OKLCH (L in %, C, hue in degrees) -> sRGB hex, clipped to gamut."""
    L /= 100.0
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_, m_, s_ = L + 0.3963377774 * a + 0.2158037573 * b, L - 0.1055613458 * a - 0.0638541728 * b, L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
           -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)

    def enc(x):
        x = min(1.0, max(0.0, x))
        x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        return round(min(1.0, max(0.0, x)) * 255)
    return "#%02x%02x%02x" % tuple(enc(x) for x in rgb)


SHEET_HEX = "#fcfdfd"


def tokens_css():
    fam = []
    for i, (_, h) in enumerate(FAMILY_HUES):
        fam.append(
            f"  --motif-{i}: oklch({FAMILY_MAIN[0]}% {FAMILY_MAIN[1]} {h}); --motif-{i}-conserved-bg: var(--motif-{i}); --motif-{i}-conserved-fg: var(--color-accent-ink);"
            f" --motif-{i}-phys-bg: oklch({FAMILY_PHYS[0]}% {FAMILY_PHYS[1]} {h}); --motif-{i}-phys-fg: var(--color-ink);"
            f" --motif-{i}-bg: oklch({FAMILY_TINT[0]}% {FAMILY_TINT[1]} {h}); --motif-{i}-border: oklch({FAMILY_EDGE[0]}% {FAMILY_EDGE[1]} {h});")
    return """:root {
  color-scheme: light;
  --space-3xs: 2px; --space-2xs: 4px; --space-xs: 8px; --space-sm: 12px; --space-md: 16px; --space-lg: 24px; --space-xl: 40px; --space-2xl: 64px;
  --text-xs: 0.75rem; --text-sm: 0.875rem; --text-md: 1rem; --text-lg: 1.2rem; --text-xl: 1.44rem; --text-2xl: 1.728rem;
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --dur-micro: 120ms; --dur-short: 220ms;
  --color-error: oklch(52% 0.19 27); --color-success: oklch(50% 0.12 150);
  --z-sticky: 200; --z-modal: 400; --z-toast: 500;
  /* the lab site's palette, as on repeats/highlights.html */
  --color-paper: #fcfdfd; --color-paper-2: #f2f3f3; --color-paper-3: #e9ebec;
  --color-ink: #313538; --color-ink-2: #494e52; --color-muted: #676e74;
  --color-rule: #bdc1c4; --color-rule-2: #bdc1c4;
  --color-link: #52adc8; --color-accent: #36778a; --color-accent-2: #2f6677; --color-accent-ink: #fcfdfd; --color-focus: #36778a;
  --color-sheet: #fcfdfd; --color-sheet-2: #f5f6f6; --color-sheet-rule: #e4e6e8;
  --color-scrim: rgb(49 53 56 / 0.5);
  --font-display: -apple-system, ".SFNSText-Regular", "San Francisco", "Roboto", "Segoe UI", "Helvetica Neue", "Lucida Grande", Arial, sans-serif;
  --font-body: -apple-system, ".SFNSText-Regular", "San Francisco", "Roboto", "Segoe UI", "Helvetica Neue", "Lucida Grande", Arial, sans-serif;
  --font-outlier: Monaco, Consolas, "Lucida Console", Menlo, monospace;
  --radius-card: 3px; --radius-pill: 3px; --rule-hair: 1px; --rule-bar: 1px; --shadow-card: none;
  --tracking-display: 0; --display-weight: 700;

  /* the viewer's own names, pointed at the theme */
  --bg-primary: var(--color-paper); --bg-card: var(--color-sheet); --bg-surface: var(--color-sheet-2); --bg-subtle: var(--color-paper-2);
  --text-primary: var(--color-ink); --text-secondary: var(--color-ink-2); --text-muted: var(--color-muted);
  --border-color: var(--color-rule); --border-subtle: var(--color-sheet-rule);
  --primary: var(--color-accent); --primary-hover: var(--color-accent-2); --primary-light: #eef7fa; --primary-text: var(--color-accent-2);
  --success: var(--color-success); --success-light: oklch(89% 0.040 150); --success-text: oklch(30% 0.085 150);
  --warning: oklch(58% 0.120 75); --warning-light: oklch(89% 0.050 85); --warning-text: oklch(36% 0.080 70);
  --danger: var(--color-error); --danger-light: oklch(89% 0.040 27); --danger-text: oklch(36% 0.140 27);
  --accent-purple: oklch(48% 0.130 295); --accent-purple-light: oklch(89% 0.035 295); --accent-purple-text: oklch(36% 0.120 295);
  --domain: oklch(48% 0.110 275); --znf: oklch(48% 0.090 205); --ann-repeat: oklch(58% 0.120 75); --ann-coil: oklch(50% 0.110 160);
  --disorder-wash: oklch(48% 0.130 295 / 0.25); --disorder-fill: oklch(48% 0.130 295 / 0.38); --disorder-line: oklch(48% 0.130 295 / 0.75); --region-fill: oklch(38% 0.016 245 / 0.25);
""" + "  " + " ".join(f"--chem-{n}: oklch({L}% {C} {h});" for n, _, L, C, h in CHEM) + "\n" + "\n".join(fam) + """
  --font-sans: var(--font-body); --font-mono: var(--font-outlier);
  --shadow-sm: none; --shadow-md: none; --shadow-lg: none;
}
"""


THEME_CSS = r"""
/* ---- lab-site look: surfaces, type and controls ---- */
*, *::before, *::after { box-sizing: border-box; }
html, body { overflow-x: clip; }
html { scrollbar-color: var(--color-muted) var(--color-paper); }
body { background: var(--color-paper); color: var(--color-ink-2); font-family: var(--font-body); font-size: var(--text-sm); line-height: 1.5; -webkit-font-smoothing: antialiased; caret-color: var(--color-accent); font-optical-sizing: auto; }
::selection { background: color-mix(in oklab, var(--color-accent) 22%, transparent); color: var(--color-ink); }
:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
button, input, select, textarea { font: inherit; }
[hidden] { display: none !important; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; scroll-behavior: auto !important; } }

/* removed tools and private ids */
#uploadBtn, #pasteJsonBtn, #exportCuratedBtn, #exportTsvBtn, #hideKnownPill, #noFlagsPill, #themeToggleBtn,
.seq-id-badge, .metric-item:has(#curationProgressBar),
.sidebar-subfilter-row > div:has(#curationFilterSelect),
body.single-run .dataset-picker-wrap { display: none !important; }

/* shell */
header.app-header { background: var(--color-paper); border-bottom: var(--rule-hair) solid var(--color-sheet-rule); padding: var(--space-sm) var(--space-lg); }
.header-brand { gap: var(--space-lg); align-items: baseline; }
.brand-title { font-family: var(--font-display); font-size: var(--text-lg); font-weight: var(--display-weight); letter-spacing: var(--tracking-display); color: var(--color-ink); }
a.brand-title { text-decoration: none; }
a.brand-title:hover { color: var(--color-accent); }
a.brand-title:active { color: var(--color-accent-2); }
.species-nav { display: flex; gap: var(--space-md); }
.species-nav a { font-family: var(--font-display); font-weight: 400; font-size: var(--text-sm); color: var(--color-muted); text-decoration: none; padding: var(--space-2xs) 0; border-bottom: var(--rule-bar) solid transparent; }
.species-nav a:hover { color: var(--color-ink); }
.species-nav a:active { color: var(--color-ink); }
.species-nav a[aria-current="page"] { color: var(--color-ink); font-weight: 700; border-bottom-color: var(--color-link); }
.dataset-picker-wrap { background: transparent; border: 0; padding: 0; }
.dataset-picker-wrap label { font-family: var(--font-body); font-weight: 500; color: var(--color-muted); }

.metrics-bar { background: var(--color-paper); border-bottom: var(--rule-hair) solid var(--color-sheet-rule); padding: var(--space-xs) var(--space-lg); gap: var(--space-lg); }
.metric-label { font-weight: 400; color: var(--color-muted); font-size: var(--text-sm); }
.metric-val, .metric-val.highlight { font-family: var(--font-body); font-weight: 700; font-variant-numeric: tabular-nums; background: transparent; color: var(--color-ink); padding: 0; border: 0; font-size: var(--text-sm); }

/* controls */
.btn, .btn-icon, .filter-pill, .color-mode-btn, .cmp-chip, .af-zoom-btn {
  font-family: var(--font-display); font-weight: 500; border-radius: var(--radius-pill);
  transition: background-color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out);
}
.btn, .btn-icon { background: var(--color-paper); border: var(--rule-hair) solid var(--color-rule); color: var(--color-ink-2); min-height: 32px; font-weight: 400; }
.btn:hover, .btn-icon:hover { background: var(--color-paper); border-color: var(--color-accent); color: var(--color-ink); }
.btn:active, .btn-icon:active, .filter-pill:active, .color-mode-btn:active, .cmp-chip:active, .af-zoom-btn:active { transform: translateY(1px); }
.btn:disabled, .btn-icon:disabled, button:disabled, select:disabled, input:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-primary { background: var(--color-accent); border-color: var(--color-accent); color: var(--color-accent-ink); }
.btn-primary:hover { background: var(--color-accent-2); border-color: var(--color-accent-2); color: var(--color-accent-ink); }
select, .dataset-select, .search-input-wrap input, #cmpSearch { background: var(--color-sheet); color: var(--color-ink); border: var(--rule-hair) solid var(--color-rule); border-radius: var(--radius-pill); font-family: var(--font-body); }
.filter-pill, .cmp-chip { background: var(--color-paper); border: var(--rule-hair) solid var(--color-sheet-rule); color: var(--color-muted); font-weight: 400; font-size: var(--text-xs); padding: var(--space-2xs) var(--space-sm); }
.filter-pill:hover, .cmp-chip:hover { border-color: var(--color-rule); color: var(--color-ink); }
.filter-pill.active, .cmp-chip.active { background: var(--color-paper); border-color: var(--color-ink); color: var(--color-ink); font-weight: 600; }
.color-mode-btn { background: var(--color-paper); color: var(--color-muted); border-color: var(--color-sheet-rule); font-weight: 400; }
.color-mode-btn.active { background: var(--color-paper); border-color: var(--color-ink); color: var(--color-ink); font-weight: 600; }

/* protein list: a ruled index, not boxed cards */
.sidebar { background: var(--color-paper); border-right: var(--rule-hair) solid var(--color-sheet-rule); }
.sidebar-search-box { background: var(--color-paper); border-bottom: var(--rule-hair) solid var(--color-sheet-rule); }
.protein-card-item, .protein-card-item.selected { border: 0; border-bottom: var(--rule-hair) solid var(--color-paper-2); border-radius: 0; margin: 0; background: transparent; color: var(--color-ink-2); padding: var(--space-sm) var(--space-md); transition: background-color var(--dur-micro) var(--ease-out); }
.protein-card-item:hover { background: var(--color-paper-2); }
.protein-card-item:active { background: var(--color-paper-3); }
.protein-card-item.selected { background: var(--primary-light); color: var(--color-ink); }
.gene-title, .hero-gene-name { font-family: var(--font-display); font-weight: var(--display-weight); letter-spacing: var(--tracking-display); color: var(--color-ink); }
.protein-desc, .hero-description { color: var(--color-ink-2); }

/* badges: plain figures and words */
.badge, .attr-badge { background: transparent; border: 0; border-radius: 0; padding: 0; color: var(--color-muted); font-family: var(--font-body); font-weight: 500; font-size: var(--text-xs); }
.badge-length { font-family: var(--font-outlier); font-weight: 400; font-variant-numeric: tabular-nums; }
.badge-repeat-count { color: var(--color-accent); }
.badge-flag { color: var(--warning-text); }
.protein-badges-row, .hero-tags-row, .hero-title-row { column-gap: var(--space-sm); }
.attr-badge { border: var(--rule-hair) solid var(--color-rule); padding: var(--space-3xs) var(--space-xs); color: var(--color-ink-2); }
.hero-accession-link { background: transparent; border: 0; padding: 0; font-family: var(--font-outlier); color: var(--color-accent); text-decoration: none; }
.hero-accession-link:hover { color: var(--color-accent-2); text-decoration: underline; }
.hero-entry-name { font-family: var(--font-outlier); color: var(--color-muted); }

/* panels: white with a faint hairline, as the cards on the highlights page */
.content-view { background: var(--color-paper); }
.detail-card { background: var(--color-sheet); border: var(--rule-hair) solid var(--color-sheet-rule); border-radius: var(--radius-card); box-shadow: none; }
.card-header { background: transparent; border-bottom: var(--rule-hair) solid var(--color-sheet-rule); }
.card-title { font-family: var(--font-display); font-weight: var(--display-weight); letter-spacing: var(--tracking-display); color: var(--color-ink); font-size: var(--text-md); }
.card-header svg { display: none; }

/* wells inside a panel are a grey step, never a second box */
.track-container, .sequence-viewer-box, .rationale-quote-box, .af-sidebar-controls, .negative-call-card, .uniprot-none-alert {
  background: var(--color-sheet-2); border: 0; border-radius: 0; box-shadow: none;
}
.rationale-title, .af-control-label { font-family: var(--font-body); font-weight: 500; color: var(--color-muted); font-size: var(--text-xs); }
.af-canvas-wrap { background: var(--color-sheet); border: var(--rule-hair) solid var(--color-sheet-rule); border-radius: var(--radius-card); }
.af-overlay-status { background: var(--color-sheet); border: var(--rule-hair) solid var(--color-rule); border-radius: 0; color: var(--color-ink-2); }
.af-zoom-btn { background: var(--color-sheet); border-color: var(--color-sheet-rule); color: var(--color-ink-2); }
.af-zoom-btn:hover { background: var(--color-paper); }

/* repeat families */
.repeat-entry-card { border: 0; border-top: var(--rule-hair) solid var(--color-sheet-rule); border-radius: 0; background: transparent; }
.repeat-entry-card:first-child { border-top: 0; }
.instance-table-wrap { border: 0; border-radius: 0; }
.uniprot-repeat-alert { border: 0; border-radius: 0; background: var(--warning-light); color: var(--warning-text); }
.repeat-entry-header[class*="motif-theme-"] { border: 0; background: transparent; }
.motif-name-badge { font-family: var(--font-display); font-weight: var(--display-weight); color: var(--color-ink); background: transparent; padding: 0; display: inline-flex; align-items: center; gap: var(--space-xs); }
.motif-name-badge::before { content: ""; width: 12px; height: 12px; background: var(--color-muted); }
.motif-theme-0 .motif-name-badge::before { background: var(--motif-0); }
.motif-theme-1 .motif-name-badge::before { background: var(--motif-1); }
.motif-theme-2 .motif-name-badge::before { background: var(--motif-2); }
.motif-theme-3 .motif-name-badge::before { background: var(--motif-3); }
.motif-theme-4 .motif-name-badge::before { background: var(--motif-4); }
.motif-theme-5 .motif-name-badge::before { background: var(--motif-5); }
.consensus-chip { background: transparent; border: 0; padding: 0; }

/* tables: a rule under the head, hairlines between rows */
.instance-table, .cmp-table { border: 0; border-radius: 0; border-collapse: collapse; background: transparent; }
.instance-table th, .cmp-table th { background: transparent; font-family: var(--font-body); font-weight: 500; font-size: var(--text-xs); color: var(--color-ink); font-weight: 600; text-align: left; border-bottom: var(--rule-hair) solid var(--color-rule); }
.instance-table td, .cmp-table td { border-top: var(--rule-hair) solid var(--color-sheet-rule); border-bottom: 0; font-variant-numeric: tabular-nums; }
.instance-table tr:first-child td, .cmp-table tbody tr:first-child td { border-top: 0; }
.coord-link { font-family: var(--font-outlier); color: var(--color-accent); }
tr:hover > .coord-link { color: var(--color-accent-2); text-decoration: underline; }
.status-badge-ok, .status-badge-err, .verify-badge-ok, .verify-badge-err { background: transparent; border: 0; padding: 0; font-family: var(--font-body); font-weight: 500; }
.status-badge-ok, .verify-badge-ok { color: var(--success-text); }
.status-badge-err, .verify-badge-err { color: var(--danger-text); }

/* sequence */
.sequence-viewer-box, .inst-seq-cell { font-family: var(--font-outlier); }
.inst-seq-cell { letter-spacing: 0; }

/* dialogs and toast */
.modal-overlay { background: var(--color-scrim); backdrop-filter: none; z-index: var(--z-modal); }
.modal-box { background: var(--color-sheet); border: var(--rule-hair) solid var(--color-rule); border-radius: var(--radius-card); box-shadow: none; }
.modal-header, .modal-footer { background: transparent; border-color: var(--color-sheet-rule); }
h2.modal-title { margin: 0; font-size: var(--text-lg); line-height: 1.2; text-wrap: balance; }
.modal-body h3 { margin: var(--space-xs) 0 0; font-size: var(--text-md); color: var(--color-ink); }
.modal-title { font-family: var(--font-display); font-weight: var(--display-weight); letter-spacing: var(--tracking-display); color: var(--color-ink); }
.modal-body h3 { font-family: var(--font-display); font-weight: var(--display-weight); }
.modal-close-btn:hover { color: var(--color-ink); }
.toast { background: var(--color-ink); color: var(--color-paper); border-radius: var(--radius-pill); box-shadow: none; z-index: var(--z-toast); }
kbd, code { font-family: var(--font-outlier); }

/* model comparison */
#compareModal .modal-box { max-width: 1180px; max-height: 92vh; }
.cmp-dot { display: inline-block; width: 10px; height: 10px; background: var(--cmp, var(--color-muted)); margin-right: var(--space-2xs); vertical-align: baseline; }
.cmp-a { --cmp: var(--motif-0); } .cmp-b { --cmp: var(--motif-2); } .cmp-both { --cmp: var(--color-muted); }
.cmp-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--space-lg); border-bottom: var(--rule-hair) solid var(--color-sheet-rule); padding-bottom: var(--space-md); }
.cmp-stat-label { font-weight: 500; font-size: var(--text-sm); color: var(--color-muted); }
.cmp-stat-vals { display: flex; gap: var(--space-lg); margin-top: var(--space-2xs); font-family: var(--font-body); font-weight: 700; font-size: var(--text-xl); color: var(--color-ink); font-variant-numeric: tabular-nums; }
.cmp-stat-vals small { display: block; font-family: var(--font-body); font-size: var(--text-xs); font-weight: 500; letter-spacing: 0; color: var(--color-muted); }
.cmp-bar { display: flex; height: 24px; gap: var(--space-3xs); }
.cmp-bar > div { background: var(--cmp); display: flex; align-items: center; justify-content: center; color: var(--color-accent-ink); font-family: var(--font-body); font-size: var(--text-xs); font-weight: 500; white-space: nowrap; min-width: 28px; }
.cmp-bar-caption { display: flex; flex-wrap: wrap; gap: var(--space-2xs) var(--space-md); font-size: var(--text-xs); margin-top: var(--space-2xs); color: var(--color-ink-2); }
.cmp-h { font-family: var(--font-display); font-weight: var(--display-weight); font-size: var(--text-sm); color: var(--color-ink); margin-bottom: var(--space-xs); }
.cmp-pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--space-lg); }
.cmp-chips { display: flex; flex-wrap: wrap; gap: var(--space-xs); align-items: center; }
#cmpSearch { margin-left: auto; padding: var(--space-2xs) var(--space-xs); font-size: var(--text-xs); }
.cmp-table { width: 100%; font-size: var(--text-xs); }
.cmp-table th { padding: var(--space-xs); position: sticky; top: 0; background: var(--color-sheet); }
.cmp-table td { padding: var(--space-xs); vertical-align: top; }
.cmp-table tbody tr { cursor: pointer; transition: background-color var(--dur-micro) var(--ease-out); }
.cmp-table tbody tr:hover { background: var(--color-sheet-2); }
.cmp-gene { font-family: var(--font-display); font-weight: var(--display-weight); color: var(--color-ink); display: block; }
.cmp-fam { display: block; font-family: var(--font-outlier); font-size: var(--text-xs); max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--color-muted); }
.cmp-fam.only { color: var(--color-ink); font-weight: 500; }
.cmp-fam i { font-style: normal; font-family: var(--font-body); color: var(--color-muted); font-weight: 400; }
.cmp-scroll { max-height: 46vh; overflow-y: auto; border: var(--rule-hair) solid var(--color-sheet-rule); }
.cmp-note { font-size: var(--text-xs); color: var(--color-muted); }
.cmp-lane-a { fill: var(--motif-0); } .cmp-lane-b { fill: var(--motif-2); } .cmp-lane-base { fill: var(--color-rule); }
"""

DEAD = re.compile(r"curator|badge-review|past-note|dropzone|metric-progress|brand-icon|brand-badge|upload|paste-", re.I)

LITERALS = [
    (r"rgba\(255,\s*255,\s*255,\s*0?\.9\)", "var(--color-sheet)"),
    (r"rgba\(0,\s*0,\s*0,\s*0?\.5\)", "var(--color-scrim)"),
    (r"#ffffff\b|#fff\b|\bwhite\b", "var(--color-accent-ink)"),
    (r"#0f172a\b", "var(--color-ink)"), (r"#cbd5e1\b", "var(--color-rule)"), (r"#64748b\b", "var(--color-muted)"),
    (r"#fef08a\b", "var(--warning-light)"), (r"#854d0e\b", "var(--warning-text)"), (r"#fde047\b|#eab308\b", "var(--warning)"),
    (r"#2563eb\b", "var(--motif-0)"), (r"#059669\b", "var(--motif-1)"), (r"#d97706\b", "var(--motif-2)"),
    (r"#db2777\b", "var(--motif-3)"), (r"#7c3aed\b", "var(--motif-4)"), (r"#0891b2\b", "var(--znf)"),
    (r"#6366f1\b", "var(--domain)"), (r"#8b5cf6\b", "var(--accent-purple)"), (r"#dc2626\b", "var(--danger)"),
]


SPACE = {2: "3xs", 4: "2xs", 8: "xs", 12: "sm", 16: "md", 24: "lg", 40: "xl", 64: "2xl"}


def _snap(m):
    """A px length on the 4px scale, as its --space token where one exists."""
    v = float(m.group(2))
    v = v if v <= 2 else max(4, int(math.floor(v / 4 + 0.5)) * 4)
    if m.group(1) == "-" or v not in SPACE:
        return m.group(1) + ("%g" % v) + "px"
    return f"var(--space-{SPACE[v]})"


def _font_size(m):
    v = float(m.group(1))
    tok = ("--text-xs" if v < 13 else "--text-sm" if v < 15 else "--text-md" if v < 17 else
           "--text-lg" if v < 21 else "--text-xl")
    return f"font-size: var({tok})"


def rewrite_template_css(css):
    """Keep the template's layout rules; put everything else on the theme."""
    # token blocks out (replaced by tokens_css)
    css, n = re.subn(r":root\s*\{[^}]*\}", "", css, count=1)
    if n != 1:
        raise SystemExit("viewer_theme: :root block not found in the template CSS")
    css = re.sub(r"\[data-theme=\"dark\"\][^{]*\{[^}]*\}", "", css)

    # drop rules that only serve the removed curator tools
    def keep_rule(m):
        sels = [s for s in m.group(1).split(",") if not DEAD.search(s)]
        if not sels:
            return ""
        return ",".join(sels) + "{" + m.group(2) + "}"
    css = re.sub(r"([^{}@]+)\{([^{}]*)\}", keep_rule, css)

    for pat, new in LITERALS:
        css = re.sub(pat, new, css)
    css = re.sub(r"box-shadow:[^;]+;", "box-shadow: none;", css)
    css = re.sub(r"backdrop-filter:[^;]+;", "", css)
    css = re.sub(r"border-radius:\s*[^;]+;", "border-radius: var(--radius-pill);", css)
    css = re.sub(r"transition:\s*all\s+([^;]+);",
                 "transition: background-color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out);", css)
    css = re.sub(r"transition:\s*(?:width|height|top|left)[^;]*;", "", css)
    css = re.sub(r"overflow-x:\s*hidden", "overflow-x: clip", css)
    css = re.sub(r"color: var\(--(success|danger)\);(\s*)background: var\(--\1-light\);", r"color: var(--\1-text);\2background: var(--\1-light);", css)
    css = re.sub(r"[^{}]*input:focus\s*\{[^}]*\}", "", css)                       # focus is the outline ring
    css = re.sub(r"border-left:\s*[3-9]px solid ([^;]+);", r"border: 1px solid \1;", css)  # no side stripes
    css = re.sub(r"font-size:\s*([0-9.]+)px", _font_size, css)

    def spacing(m):
        return m.group(1) + re.sub(r"(-?)(\d+(?:\.\d+)?)px", _snap, m.group(2)) + ";"
    css = re.sub(r"((?:padding|margin|gap|row-gap|column-gap)(?:-[a-z]+)?:\s*)([^;]+);", spacing, css)

    left = re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", css)
    if left:
        raise SystemExit(f"viewer_theme: literal colours left in the template CSS: {sorted(set(left))}")
    return css


def restyle(html):
    styles = list(re.finditer(r"<style>(.*?)</style>", html, flags=re.S))
    if not styles:
        raise SystemExit("viewer_theme: no <style> block found")
    template_css = rewrite_template_css(styles[0].group(1))
    new_css = "<style>\n" + STAMP + tokens_css() + template_css + THEME_CSS + "</style>"
    # the template's block becomes the one stylesheet; later blocks (the builder's own) are folded into THEME_CSS
    out, last = [], 0
    for i, m in enumerate(styles):
        out.append(html[last:m.start()])
        out.append(new_css if i == 0 else "")
        last = m.end()
    out.append(html[last:])
    html = "".join(out)

    # fonts
    if not 0 <= html.find("</title>") < html.find("</head>"):
        raise SystemExit("viewer_theme: <title> not found in <head>")
    if '<meta name="description"' not in html:
        html = html.replace("</title>", "</title>\n  <meta name=\"description\" content=\"Browse the repeats a blinded language-model screen found in each protein: positions, consensus, copies and the AlphaFold structure.\">", 1)

    if html.count("backgroundColor: '#ffffff',") != 1:
        raise SystemExit("viewer_theme: 3D canvas background not found")
    html = html.replace("backgroundColor: '#ffffff',", f"backgroundColor: '{SHEET_HEX}',")
    html = re.sub(r'<div class="modal-title"((?: id="[^"]*")?)>([^<]*)</div>', r'<h2 class="modal-title"\1>\2</h2>', html)

    # colours in the scripts and inline styles: chemistry classes, annotation tracks
    pat = r"function getChemHex\(aa\) \{.*?\n    \}"
    if len(re.findall(pat, html, flags=re.S)) != 1:
        raise SystemExit("viewer_theme: getChemHex not found")
    chem_js = "function getChemHex(aa) {\n      aa = (aa || '').toUpperCase();\n" + "".join(
        f"      if ('{res}'.includes(aa) && aa) return '{oklch_hex(L, C, h)}'; // {n}\n" for n, res, L, C, h in CHEM
    ) + f"      return '{oklch_hex(*CHEM_OTHER)}';\n    }}"
    html = re.sub(pat, lambda m: chem_js, html, flags=re.S)
    for old, name in CHEM_LEGEND.items():
        a = f'style="color:{old};font-weight:700;"'
        if html.count(a) != 1:
            raise SystemExit(f"viewer_theme: chemistry key swatch {old} not found")
        html = html.replace(a, f'style="color:var(--chem-{name});font-weight:700;"')
    a = 'style="font-family: var(--font-mono); color: var(--primary); font-weight: 600;">${coords}'
    if html.count(a) != 1:
        raise SystemExit("viewer_theme: coordinate cell not found")
    html = html.replace(a, 'class="coord-link" style="cursor: pointer;">${coords}')
    html, n = re.subn(r'<h4 style="color: var\(--text-primary\); margin-top: \d+px;">(.*?)</h4>', r"<h3>\1</h3>", html)
    if n != 3:
        raise SystemExit(f"viewer_theme: expected 3 help headings, found {n}")
    head, body = html.split("</style>", 1)
    for old, new in [("#f59e0b", "var(--ann-repeat)"), ("#d97706", "var(--warning-text)"), ("#0891b2", "var(--znf)"),
                     ("#6366f1", "var(--domain)"), ("#10b981", "var(--ann-coil)"), ("'#ffffff'", "'var(--color-accent-ink)'"),
                     ('fill="#ffffff"', 'fill="var(--color-accent-ink)"'),
                     ("rgba(139, 92, 246, 0.35)", "var(--disorder-fill)"), ("rgba(139, 92, 246, 0.4)", "var(--disorder-fill)"),
                     ("rgba(139, 92, 246, 0.25)", "var(--disorder-wash)"), ("rgba(139, 92, 246, 0.6)", "var(--disorder-line)"),
                     ("rgba(139, 92, 246, 0.7)", "var(--disorder-line)"), ("rgba(139, 92, 246, 0.9)", "var(--accent-purple-text)"),
                     ("rgba(100, 116, 139, 0.25)", "var(--region-fill)")]:
        body = body.replace(old, new)
    html = head + "</style>" + body

    # decorative icons are hidden from assistive tech
    html = re.sub(r'<svg (?![^>]*aria-)([^>]*viewBox="0 0 24 24")', r'<svg aria-hidden="true" \1', html)

    # repeat-family colours for the 3D viewer, from the same hues as the CSS tokens
    hexes = [oklch_hex(FAMILY_MAIN[0], FAMILY_MAIN[1], h) for _, h in FAMILY_HUES]
    pat = r"const MOTIF_HEX = \[[^\]]*\];"
    if len(re.findall(pat, html)) != 1:
        raise SystemExit("viewer_theme: MOTIF_HEX not found")
    html = re.sub(pat, "const MOTIF_HEX = [" + ", ".join(f"'{h}'" for h in hexes) + "];", html)
    pat = r"const MOTIF_SHADE_RANGES = \[.*?\n    \];"
    if len(re.findall(pat, html, flags=re.S)) != 1:
        raise SystemExit("viewer_theme: MOTIF_SHADE_RANGES not found")
    ranges = ",\n".join(f"      ['{oklch_hex(SHADE_LIGHT[0], SHADE_LIGHT[1], h)}', '{oklch_hex(SHADE_DARK[0], SHADE_DARK[1], h)}'], // {n}"
                        for n, h in FAMILY_HUES)
    html = re.sub(pat, lambda m: "const MOTIF_SHADE_RANGES = [\n" + ranges + "\n    ];", html, flags=re.S)
    return html


if __name__ == "__main__":
    import sys
    src, dst = sys.argv[1], sys.argv[2]
    open(dst, "w", encoding="utf-8").write(restyle(open(src, encoding="utf-8").read()))
    print("wrote", dst)
