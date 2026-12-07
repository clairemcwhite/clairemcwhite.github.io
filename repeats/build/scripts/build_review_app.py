#!/usr/bin/env python3
"""Build script for the Protein Repeat Reviewer Web Application.
Generates a standalone, dependency-free HTML application embedding
datasets, protein sequences, unblinded metadata, consensus alignment,
and live UniProt API domain & repeat integration.
"""

import json
import os

def load_data_bundle():
    # Load sequences
    seqs = {}
    with open("data/blinded_proteome.tsv", "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                seqs[parts[0]] = parts[2]

    # Load unblinded key
    key = {}
    with open("data/.private_key/uniprot_key.tsv", "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 6:
                key[parts[0]] = {
                    "accession": parts[1],
                    "entry_name": parts[2],
                    "gene_name": parts[3],
                    "length": int(parts[4]),
                    "description": parts[5],
                }

    file_map = [
        ("screen_idr100", "results/screen_idr100/verified_unblinded.json", "IDR100 Screen — Carbon v2 (Verified + Unblinded)"),
        ("sample_30_verified", "results/sample_30_verified_unblinded.json", "Sample 30 — Early v1 (Verified + Unblinded)"),
    ]

    all_seq_ids = set()
    dataset_list = []

    for key_name, file_path, label in file_map:
        if not os.path.exists(file_path):
            continue
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data:
            all_seq_ids.add(item["seq_id"])
        dataset_list.append({
            "id": key_name,
            "label": label,
            "data": data
        })

    bundle = {
        "datasets": dataset_list,
        "sequences": {sid: seqs[sid] for sid in all_seq_ids if sid in seqs},
        "uniprot_keys": {sid: key[sid] for sid in all_seq_ids if sid in key}
    }
    return bundle


HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Protein Repeat & IDR Motif Reviewer</title>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/3Dmol/2.4.2/3Dmol-min.js"></script>
  <style>
    :root {
      --bg-primary: #f8fafc;
      --bg-card: #ffffff;
      --bg-surface: #f1f5f9;
      --bg-subtle: #e2e8f0;
      --text-primary: #0f172a;
      --text-secondary: #475569;
      --text-muted: #64748b;
      --border-color: #cbd5e1;
      --border-subtle: #e2e8f0;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --primary-light: #dbeafe;
      --primary-text: #1e40af;
      --success: #10b981;
      --success-light: #d1fae5;
      --success-text: #065f46;
      --warning: #f59e0b;
      --warning-light: #fef3c7;
      --warning-text: #92400e;
      --danger: #ef4444;
      --danger-light: #fee2e2;
      --danger-text: #991b1b;
      --accent-purple: #8b5cf6;
      --accent-purple-light: #ede9fe;
      --accent-purple-text: #5b21b6;

      /* Motif palette: solid conserved highlight vs subtle span background */
      --motif-0: #2563eb;
      --motif-0-conserved-bg: #2563eb;
      --motif-0-conserved-fg: #ffffff;
      --motif-0-phys-bg: #60a5fa;
      --motif-0-phys-fg: #ffffff;
      --motif-0-bg: #eff6ff;
      --motif-0-border: #93c5fd;

      --motif-1: #059669;
      --motif-1-conserved-bg: #059669;
      --motif-1-conserved-fg: #ffffff;
      --motif-1-phys-bg: #34d399;
      --motif-1-phys-fg: #064e3b;
      --motif-1-bg: #ecfdf5;
      --motif-1-border: #6ee7b7;

      --motif-2: #d97706;
      --motif-2-conserved-bg: #d97706;
      --motif-2-conserved-fg: #ffffff;
      --motif-2-phys-bg: #fbbf24;
      --motif-2-phys-fg: #451a03;
      --motif-2-bg: #fffbeb;
      --motif-2-border: #fcd34d;

      --motif-3: #db2777;
      --motif-3-conserved-bg: #db2777;
      --motif-3-conserved-fg: #ffffff;
      --motif-3-phys-bg: #f472b6;
      --motif-3-phys-fg: #4a0429;
      --motif-3-bg: #fdf2f8;
      --motif-3-border: #f472b6;

      --motif-4: #7c3aed;
      --motif-4-conserved-bg: #7c3aed;
      --motif-4-conserved-fg: #ffffff;
      --motif-4-phys-bg: #a78bfa;
      --motif-4-phys-fg: #2e1065;
      --motif-4-bg: #f5f3ff;
      --motif-4-border: #c4b5fd;

      --motif-5: #0891b2;
      --motif-5-conserved-bg: #0891b2;
      --motif-5-conserved-fg: #ffffff;
      --motif-5-phys-bg: #22d3ee;
      --motif-5-phys-fg: #083344;
      --motif-5-bg: #ecfeff;
      --motif-5-border: #67e8f9;

      --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      --font-mono: ui-monospace, "SF Mono", Monaco, "Cascadia Code", "Roboto Mono", Consolas, monospace;
      --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
      --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.08), 0 2px 4px -2px rgb(0 0 0 / 0.05);
      --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
    }

    [data-theme="dark"] {
      --bg-primary: #090d16;
      --bg-card: #111827;
      --bg-surface: #1e293b;
      --bg-subtle: #334155;
      --text-primary: #f8fafc;
      --text-secondary: #cbd5e1;
      --text-muted: #94a3b8;
      --border-color: #334155;
      --border-subtle: #1e293b;
      --primary: #3b82f6;
      --primary-hover: #60a5fa;
      --primary-light: #1e293b;
      --primary-text: #93c5fd;
      --success: #10b981;
      --success-light: #064e3b;
      --success-text: #a7f3d0;
      --warning: #f59e0b;
      --warning-light: #78350f;
      --warning-text: #fde68a;
      --danger: #ef4444;
      --danger-light: #7f1d1d;
      --danger-text: #fca5a5;
      --accent-purple: #a855f7;
      --accent-purple-light: #4c1d95;
      --accent-purple-text: #d8b4fe;

      --motif-0: #60a5fa;
      --motif-0-conserved-bg: #2563eb;
      --motif-0-conserved-fg: #ffffff;
      --motif-0-phys-bg: #1d4ed8;
      --motif-0-phys-fg: #dbeafe;
      --motif-0-bg: rgba(37, 99, 235, 0.14);
      --motif-0-border: #3b82f6;

      --motif-1: #34d399;
      --motif-1-conserved-bg: #059669;
      --motif-1-conserved-fg: #ffffff;
      --motif-1-phys-bg: #047857;
      --motif-1-phys-fg: #d1fae5;
      --motif-1-bg: rgba(16, 185, 129, 0.14);
      --motif-1-border: #10b981;

      --motif-2: #fbbf24;
      --motif-2-conserved-bg: #d97706;
      --motif-2-conserved-fg: #ffffff;
      --motif-2-phys-bg: #b45309;
      --motif-2-phys-fg: #fef3c7;
      --motif-2-bg: rgba(245, 158, 11, 0.14);
      --motif-2-border: #f59e0b;

      --motif-3: #f472b6;
      --motif-3-conserved-bg: #db2777;
      --motif-3-conserved-fg: #ffffff;
      --motif-3-phys-bg: #be185d;
      --motif-3-phys-fg: #fce7f3;
      --motif-3-bg: rgba(236, 72, 153, 0.14);
      --motif-3-border: #ec4899;

      --motif-4: #c084fc;
      --motif-4-conserved-bg: #7c3aed;
      --motif-4-conserved-fg: #ffffff;
      --motif-4-phys-bg: #6d28d9;
      --motif-4-phys-fg: #ede9fe;
      --motif-4-bg: rgba(139, 92, 246, 0.14);
      --motif-4-border: #8b5cf6;

      --motif-5: #22d3ee;
      --motif-5-conserved-bg: #0891b2;
      --motif-5-conserved-fg: #ffffff;
      --motif-5-phys-bg: #0e7490;
      --motif-5-phys-fg: #cffafe;
      --motif-5-bg: rgba(6, 182, 212, 0.14);
      --motif-5-border: #06b6d4;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    html, body {
      height: 100%;
      width: 100%;
      overflow: hidden;
    }

    body {
      font-family: var(--font-sans);
      background-color: var(--bg-primary);
      color: var(--text-primary);
      line-height: 1.5;
      display: flex;
      flex-direction: column;
    }

    header.app-header {
      background: var(--bg-card);
      border-bottom: 1px solid var(--border-color);
      padding: 10px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-shrink: 0;
      box-shadow: var(--shadow-sm);
      z-index: 10;
    }

    .header-brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .brand-icon {
      width: 34px;
      height: 34px;
      background: linear-gradient(135deg, #2563eb, #8b5cf6);
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      font-weight: 700;
      font-size: 18px;
      box-shadow: 0 2px 6px rgba(37, 99, 235, 0.3);
    }

    .brand-title {
      font-size: 17px;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .brand-badge {
      font-size: 11px;
      font-weight: 600;
      background: var(--primary-light);
      color: var(--primary-text);
      padding: 2px 7px;
      border-radius: 12px;
      letter-spacing: 0;
    }

    .header-controls {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    .dataset-picker-wrap {
      display: flex;
      align-items: center;
      gap: 6px;
      background: var(--bg-surface);
      padding: 4px 8px;
      border-radius: 8px;
      border: 1px solid var(--border-color);
    }

    .dataset-picker-wrap label {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }

    select.dataset-select {
      background: transparent;
      border: none;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-primary);
      outline: none;
      cursor: pointer;
      max-width: 310px;
    }

    .btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.15s ease;
      border: 1px solid transparent;
      text-decoration: none;
      user-select: none;
    }

    .btn-default {
      background: var(--bg-surface);
      color: var(--text-secondary);
      border-color: var(--border-color);
    }
    .btn-default:hover {
      background: var(--bg-subtle);
      color: var(--text-primary);
    }

    .btn-primary {
      background: var(--primary);
      color: #ffffff;
    }
    .btn-primary:hover {
      background: var(--primary-hover);
    }

    .btn-icon {
      padding: 6px 8px;
      border-radius: 6px;
      background: var(--bg-surface);
      color: var(--text-secondary);
      border: 1px solid var(--border-color);
      cursor: pointer;
    }
    .btn-icon:hover {
      background: var(--bg-subtle);
      color: var(--text-primary);
    }

    .metrics-bar {
      background: var(--bg-card);
      border-bottom: 1px solid var(--border-subtle);
      padding: 8px 20px;
      display: flex;
      align-items: center;
      gap: 20px;
      overflow-x: auto;
      font-size: 12px;
      flex-shrink: 0;
    }

    .metric-item {
      display: flex;
      align-items: center;
      gap: 8px;
      white-space: nowrap;
    }

    .metric-label {
      color: var(--text-muted);
      font-weight: 500;
    }

    .metric-val {
      font-weight: 700;
      color: var(--text-primary);
      background: var(--bg-surface);
      padding: 2px 8px;
      border-radius: 4px;
      font-feature-settings: "tnum";
    }

    .metric-val.highlight {
      background: var(--primary-light);
      color: var(--primary-text);
    }

    .metric-progress {
      width: 80px;
      height: 6px;
      background: var(--bg-surface);
      border-radius: 3px;
      overflow: hidden;
      display: inline-block;
      vertical-align: middle;
      border: 1px solid var(--border-color);
    }

    .metric-progress-fill {
      height: 100%;
      background: var(--success);
      transition: width 0.3s ease;
    }

    /* Main Split Workspace - min-height: 0 is critical for independent scrolling panes */
    .main-workspace {
      display: flex;
      flex: 1 1 auto;
      min-height: 0;
      overflow: hidden;
    }

    aside.sidebar {
      width: 380px;
      flex-shrink: 0;
      background: var(--bg-card);
      border-right: 1px solid var(--border-color);
      display: flex;
      flex-direction: column;
      min-height: 0;
      overflow: hidden;
    }

    .sidebar-search-box {
      padding: 12px 14px;
      border-bottom: 1px solid var(--border-color);
      display: flex;
      flex-direction: column;
      gap: 10px;
      background: var(--bg-surface);
      flex-shrink: 0;
    }

    .search-input-wrap {
      position: relative;
      display: flex;
      align-items: center;
    }

    .search-input-wrap input {
      width: 100%;
      padding: 7px 10px 7px 32px;
      border-radius: 6px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-primary);
      font-size: 13px;
      outline: none;
    }
    .search-input-wrap input:focus {
      border-color: var(--primary);
      box-shadow: 0 0 0 2px var(--primary-light);
    }

    .search-icon {
      position: absolute;
      left: 10px;
      width: 14px;
      height: 14px;
      color: var(--text-muted);
      pointer-events: none;
    }

    .clear-search-btn {
      position: absolute;
      right: 8px;
      background: none;
      border: none;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 14px;
      display: none;
    }

    .filter-pills-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .filter-pill {
      font-size: 11px;
      padding: 3px 8px;
      border-radius: 12px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-secondary);
      cursor: pointer;
      font-weight: 500;
      transition: all 0.15s ease;
      user-select: none;
    }
    .filter-pill:hover {
      border-color: var(--primary);
      color: var(--primary);
    }
    .filter-pill.active {
      background: var(--primary);
      color: white;
      border-color: var(--primary);
    }

    .sidebar-subfilter-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      color: var(--text-muted);
    }

    .sidebar-subfilter-row select {
      font-size: 11px;
      padding: 2px 6px;
      border-radius: 4px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-primary);
      outline: none;
    }

    .protein-list-scroll {
      flex: 1 1 auto;
      min-height: 0;
      overflow-y: auto;
      padding: 8px;
    }

    .protein-card-item {
      padding: 10px 12px;
      border-radius: 8px;
      margin-bottom: 6px;
      border: 1px solid transparent;
      cursor: pointer;
      transition: all 0.15s ease;
      background: var(--bg-card);
      border-left: 3px solid transparent;
      position: relative;
    }

    .protein-card-item:hover {
      background: var(--bg-surface);
      border-color: var(--border-subtle);
    }

    .protein-card-item.selected {
      background: var(--primary-light);
      border-color: var(--primary-text);
      border-left: 4px solid var(--primary);
    }

    .protein-card-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 4px;
    }

    .gene-title {
      font-size: 14px;
      font-weight: 700;
      color: var(--text-primary);
    }

    .seq-id-badge {
      font-size: 11px;
      font-family: var(--font-mono);
      background: var(--bg-surface);
      color: var(--text-muted);
      padding: 1px 6px;
      border-radius: 4px;
      border: 1px solid var(--border-subtle);
    }

    .protein-desc {
      font-size: 12px;
      color: var(--text-secondary);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-bottom: 6px;
    }

    .protein-badges-row {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .badge {
      font-size: 10px;
      font-weight: 600;
      padding: 2px 6px;
      border-radius: 4px;
      text-transform: uppercase;
      letter-spacing: 0.02em;
    }

    .badge-repeat-count {
      background: var(--primary-light);
      color: var(--primary-text);
    }

    .badge-no-repeat {
      background: var(--bg-surface);
      color: var(--text-muted);
    }

    .badge-length {
      background: var(--bg-surface);
      color: var(--text-secondary);
      font-family: var(--font-mono);
    }

    .badge-review-starred {
      background: #fef3c7;
      color: #b45309;
      border: 1px solid #f59e0b;
    }

    .badge-review-slim {
      background: var(--accent-purple-light);
      color: var(--accent-purple-text);
      border: 1px solid var(--accent-purple);
    }

    .badge-review-novel {
      background: #cffafe;
      color: #0e7490;
      border: 1px solid #06b6d4;
    }

    .badge-review-known {
      background: #e0e7ff;
      color: #4338ca;
      border: 1px solid #6366f1;
    }

    .badge-review-extend {
      background: #ccfbf1;
      color: #0f766e;
      border: 1px solid #14b8a6;
    }

    .badge-review-missed {
      background: #ffe4e6;
      color: #be123c;
      border: 1px solid #f43f5e;
    }

    .badge-review-tandem-terminal {
      background: #ffedd5;
      color: #c2410c;
      border: 1px solid #f97316;
    }

    .badge-review-llm-missed {
      background: #fce7f3;
      color: #9d174d;
      border: 1px solid #ec4899;
    }

    .badge-review-internal-tandem-disorder {
      background: #f3e8ff;
      color: #6b21a8;
      border: 1px solid #a855f7;
    }

    .badge-review-approved {
      background: var(--success-light);
      color: var(--success-text);
    }

    .badge-review-flagged {
      background: var(--warning-light);
      color: var(--warning-text);
    }

    .badge-review-rejected {
      background: var(--danger-light);
      color: var(--danger-text);
    }

    .badge-review-note {
      background: var(--bg-surface);
      color: var(--text-secondary);
      border: 1px solid var(--border-color);
    }

    .badge-flag {
      background: #fef08a;
      color: #854d0e;
      border: 1px solid #fde047;
    }

    /* Right panel: block layout with overflow-y: auto so children never shrink or clip */
    main.content-view {
      flex: 1 1 auto;
      min-height: 0;
      height: 100%;
      overflow-y: auto;
      overflow-x: hidden;
      padding: 20px 24px 80px 24px;
      background: var(--bg-primary);
      display: block;
    }

    .detail-card {
      background: var(--bg-card);
      border-radius: 10px;
      border: 1px solid var(--border-color);
      box-shadow: var(--shadow-sm);
      margin-bottom: 18px;
    }

    .card-header {
      padding: 12px 18px;
      background: var(--bg-surface);
      border-bottom: 1px solid var(--border-subtle);
      border-radius: 9px 9px 0 0;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .card-title {
      font-size: 14px;
      font-weight: 700;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .card-body {
      padding: 18px;
    }

    .protein-hero-grid {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 20px;
      align-items: start;
    }

    .hero-meta {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .hero-title-row {
      display: flex;
      align-items: baseline;
      gap: 12px;
      flex-wrap: wrap;
    }

    .hero-gene-name {
      font-size: 24px;
      font-weight: 800;
      letter-spacing: -0.02em;
      color: var(--text-primary);
    }

    .hero-entry-name {
      font-size: 15px;
      font-weight: 600;
      color: var(--text-muted);
    }

    .hero-accession-link {
      font-size: 13px;
      font-family: var(--font-mono);
      color: var(--primary);
      text-decoration: none;
      background: var(--primary-light);
      padding: 2px 8px;
      border-radius: 4px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    .hero-accession-link:hover {
      text-decoration: underline;
    }

    .hero-description {
      font-size: 14px;
      color: var(--text-secondary);
      line-height: 1.4;
    }

    .hero-tags-row {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 4px;
      flex-wrap: wrap;
    }

    .curator-decision-box {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: 8px;
      padding: 12px 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      min-width: 280px;
    }

    .curator-title {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .curator-btn-group {
      display: flex;
      gap: 6px;
    }

    .curator-btn {
      flex: 1;
      padding: 6px 8px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-secondary);
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      transition: all 0.15s ease;
    }

    .curator-btn:hover {
      border-color: var(--text-primary);
    }

    .curator-btn.active-star {
      background: #eab308;
      color: #ffffff;
      border-color: #ca8a04;
    }

    .curator-btn.active-slim {
      background: var(--accent-purple);
      color: #ffffff;
      border-color: var(--accent-purple);
    }

    .curator-btn.active-novel {
      background: #0891b2;
      color: #ffffff;
      border-color: #0e7490;
    }

    .curator-btn.active-known {
      background: #4f46e5;
      color: #ffffff;
      border-color: #4338ca;
    }

    .curator-btn.active-extend {
      background: #0d9488;
      color: #ffffff;
      border-color: #0f766e;
    }

    .curator-btn.active-missed {
      background: #e11d48;
      color: #ffffff;
      border-color: #be123c;
    }

    .curator-btn.active-tandem-terminal {
      background: #ea580c;
      color: #ffffff;
      border-color: #c2410c;
    }

    .curator-btn.active-llm-missed {
      background: #db2777;
      color: #ffffff;
      border-color: #be185d;
    }

    .curator-btn.active-internal-tandem-disorder {
      background: #9333ea;
      color: #ffffff;
      border-color: #7e22ce;
    }

    .curator-btn.active-approve {
      background: var(--success);
      color: white;
      border-color: var(--success);
    }

    .curator-btn.active-flag {
      background: var(--warning);
      color: white;
      border-color: var(--warning);
    }

    .curator-btn.active-reject {
      background: var(--danger);
      color: white;
      border-color: var(--danger);
    }

    .curator-notes-input {
      width: 100%;
      padding: 6px 8px;
      border-radius: 6px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-primary);
      font-size: 12px;
      resize: vertical;
      min-height: 54px;
      outline: none;
      font-family: inherit;
    }
    .curator-notes-input:focus {
      border-color: var(--primary);
      box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
    }

    .curator-notes-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-top: -4px;
    }

    .past-notes-list {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 2px;
      max-height: 160px;
      overflow-y: auto;
    }

    .past-note-item {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-left: 3px solid var(--primary);
      border-radius: 6px;
      padding: 6px 8px;
      font-size: 12px;
      color: var(--text-primary);
      line-height: 1.4;
    }

    .past-note-text {
      flex: 1;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .past-note-meta {
      font-size: 10px;
      color: var(--text-muted);
      margin-top: 2px;
    }

    .past-note-delete-btn {
      background: transparent;
      border: none;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 15px;
      line-height: 1;
      padding: 1px 4px;
      border-radius: 4px;
      flex-shrink: 0;
      transition: all 0.12s ease;
    }

    .past-note-delete-btn:hover {
      background: var(--danger-light);
      color: var(--danger);
    }

    .track-container {
      position: relative;
      background: var(--bg-surface);
      border-radius: 8px;
      border: 1px solid var(--border-subtle);
      padding: 14px 16px;
      overflow-x: auto;
    }

    .track-svg {
      width: 100%;
      min-width: 660px;
      display: block;
    }

    .track-legend {
      display: flex;
      align-items: center;
      gap: 14px;
      margin-top: 10px;
      font-size: 11px;
      color: var(--text-muted);
      flex-wrap: wrap;
    }

    .track-legend-item {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .legend-color-dot {
      width: 12px;
      height: 12px;
      border-radius: 3px;
      flex-shrink: 0;
    }

    /* UniProt Annotations Summary Panel */
    .uniprot-panel {
      margin-top: 14px;
      border-top: 1px solid var(--border-subtle);
      padding-top: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .uniprot-repeat-alert {
      background: var(--warning-light);
      color: var(--warning-text);
      border: 1px solid var(--warning);
      border-radius: 6px;
      padding: 8px 12px;
      font-size: 12px;
      display: flex;
      align-items: flex-start;
      gap: 8px;
    }

    .uniprot-none-alert {
      background: var(--bg-surface);
      color: var(--text-secondary);
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
      padding: 7px 12px;
      font-size: 12px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .uniprot-features-grid {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .uniprot-feat-chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      padding: 4px 9px;
      border-radius: 6px;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      color: var(--text-primary);
      cursor: pointer;
      transition: all 0.12s ease;
    }
    .uniprot-feat-chip:hover {
      border-color: var(--primary);
      box-shadow: var(--shadow-sm);
    }

    .uniprot-feat-chip.is-repeat {
      background: var(--warning-light);
      border-color: var(--warning);
      color: var(--warning-text);
      font-weight: 600;
    }

    .uniprot-feat-chip.is-domain {
      border-left: 3px solid #6366f1;
    }

    .uniprot-feat-chip.is-znf {
      border-left: 3px solid #0891b2;
    }

    .uniprot-feat-chip.is-idr {
      border-left: 3px solid #8b5cf6;
    }

    /* 3D AlphaFold Structure Viewer Card */
    .af-viewer-layout {
      display: grid;
      grid-template-columns: 1fr 270px;
      gap: 14px;
      align-items: stretch;
    }

    .af-canvas-wrap {
      position: relative;
      height: 460px;
      width: 100%;
      border-radius: 8px;
      border: 1px solid var(--border-color);
      background: #ffffff;
      overflow: hidden;
    }

    .af-canvas-inner {
      width: 100%;
      height: 100%;
      position: relative;
    }

    .af-overlay-status {
      position: absolute;
      top: 10px;
      left: 12px;
      z-index: 5;
      background: rgba(255, 255, 255, 0.9);
      color: #0f172a;
      padding: 4px 10px;
      border-radius: 6px;
      font-size: 11px;
      pointer-events: none;
      backdrop-filter: blur(4px);
      border: 1px solid #cbd5e1;
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
    }

    .af-sidebar-controls {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      max-height: 460px;
      overflow-y: auto;
    }

    .af-control-group {
      display: flex;
      flex-direction: column;
      gap: 5px;
    }

    .af-control-label {
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-muted);
    }

    .af-zoom-list {
      display: flex;
      flex-direction: column;
      gap: 5px;
    }

    .af-zoom-btn {
      text-align: left;
      font-size: 11px;
      padding: 5px 8px;
      border-radius: 6px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-primary);
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      transition: all 0.12s ease;
    }
    .af-zoom-btn:hover {
      border-color: var(--primary);
      background: var(--primary-light);
    }

    @media (max-width: 960px) {
      .af-viewer-layout {
        grid-template-columns: 1fr;
      }
    }

    .seq-options {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      color: var(--text-secondary);
      flex-wrap: wrap;
    }

    .color-mode-pills {
      display: inline-flex;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 6px;
      overflow: hidden;
    }

    .color-mode-btn {
      border: none;
      background: transparent;
      color: var(--text-secondary);
      font-size: 11px;
      font-weight: 600;
      padding: 4px 9px;
      cursor: pointer;
      border-right: 1px solid var(--border-subtle);
      transition: all 0.12s ease;
    }
    .color-mode-btn:last-child {
      border-right: none;
    }
    .color-mode-btn:hover {
      background: var(--bg-subtle);
      color: var(--text-primary);
    }
    .color-mode-btn.active {
      background: var(--primary);
      color: #ffffff;
    }

    .sequence-viewer-box {
      font-family: var(--font-mono);
      font-size: 13px;
      line-height: 1.9;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 14px 18px;
      overflow-x: auto;
      max-height: 540px;
      overflow-y: auto;
      user-select: text;
    }

    .sequence-viewer-box.expanded {
      max-height: none;
      overflow-y: visible;
    }

    .seq-line {
      display: flex;
      align-items: baseline;
      white-space: pre;
    }

    .seq-num {
      color: var(--text-muted);
      width: 48px;
      flex-shrink: 0;
      text-align: right;
      padding-right: 14px;
      user-select: none;
      font-size: 11px;
    }

    .seq-chars {
      letter-spacing: 0.14em;
      color: var(--text-primary);
    }

    .seq-block {
      display: inline-block;
      margin-right: 10px;
    }

    /* Motif residue styling on full sequence */
    .res-span-m0 { background: var(--motif-0-bg); border-bottom: 2px solid var(--motif-0-border); }
    .res-span-m1 { background: var(--motif-1-bg); border-bottom: 2px solid var(--motif-1-border); }
    .res-span-m2 { background: var(--motif-2-bg); border-bottom: 2px solid var(--motif-2-border); }
    .res-span-m3 { background: var(--motif-3-bg); border-bottom: 2px solid var(--motif-3-border); }
    .res-span-m4 { background: var(--motif-4-bg); border-bottom: 2px solid var(--motif-4-border); }
    .res-span-m5 { background: var(--motif-5-bg); border-bottom: 2px solid var(--motif-5-border); }

    /* Conserved / Physicochemically conserved position in motif: colored in the same bold color */
    .res-conserved-m0 { background: var(--motif-0-conserved-bg); color: var(--motif-0-conserved-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-0); }
    .res-conserved-m1 { background: var(--motif-1-conserved-bg); color: var(--motif-1-conserved-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-1); }
    .res-conserved-m2 { background: var(--motif-2-conserved-bg); color: var(--motif-2-conserved-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-2); }
    .res-conserved-m3 { background: var(--motif-3-conserved-bg); color: var(--motif-3-conserved-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-3); }
    .res-conserved-m4 { background: var(--motif-4-conserved-bg); color: var(--motif-4-conserved-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-4); }
    .res-conserved-m5 { background: var(--motif-5-conserved-bg); color: var(--motif-5-conserved-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-5); }

    /* Optional split mode: physicochemical vs fixed */
    .res-phys-m0 { background: var(--motif-0-phys-bg); color: var(--motif-0-phys-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-0); }
    .res-phys-m1 { background: var(--motif-1-phys-bg); color: var(--motif-1-phys-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-1); }
    .res-phys-m2 { background: var(--motif-2-phys-bg); color: var(--motif-2-phys-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-2); }
    .res-phys-m3 { background: var(--motif-3-phys-bg); color: var(--motif-3-phys-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-3); }
    .res-phys-m4 { background: var(--motif-4-phys-bg); color: var(--motif-4-phys-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-4); }
    .res-phys-m5 { background: var(--motif-5-phys-bg); color: var(--motif-5-phys-fg) !important; font-weight: 700; border-radius: 2px; border-bottom: 2px solid var(--motif-5); }

    .chem-hydrophobic { color: #d97706; }
    .chem-aromatic { color: #7c3aed; }
    .chem-basic { color: #2563eb; font-weight: 600; }
    .chem-acidic { color: #dc2626; font-weight: 600; }
    .chem-polar { color: #059669; }
    .chem-proline { color: #db2777; font-weight: 700; }
    .chem-glycine { color: #64748b; }
    .chem-cysteine { color: #eab308; font-weight: 600; }
    .chem-histidine { color: #0891b2; }

    .repeat-entry-card {
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 8px;
      margin-bottom: 16px;
      box-shadow: var(--shadow-sm);
    }

    .repeat-entry-card:last-child {
      margin-bottom: 0;
    }

    .repeat-entry-header {
      padding: 10px 16px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      border-bottom: 1px solid var(--border-subtle);
      flex-wrap: wrap;
    }

    .repeat-entry-header.motif-theme-0 { border-left: 5px solid var(--motif-0); background: var(--motif-0-bg); }
    .repeat-entry-header.motif-theme-1 { border-left: 5px solid var(--motif-1); background: var(--motif-1-bg); }
    .repeat-entry-header.motif-theme-2 { border-left: 5px solid var(--motif-2); background: var(--motif-2-bg); }
    .repeat-entry-header.motif-theme-3 { border-left: 5px solid var(--motif-3); background: var(--motif-3-bg); }
    .repeat-entry-header.motif-theme-4 { border-left: 5px solid var(--motif-4); background: var(--motif-4-bg); }
    .repeat-entry-header.motif-theme-5 { border-left: 5px solid var(--motif-5); background: var(--motif-5-bg); }

    .motif-title-wrap {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    .motif-name-badge {
      font-size: 13px;
      font-weight: 700;
      color: var(--text-primary);
    }

    .consensus-chip {
      font-family: var(--font-mono);
      font-size: 13px;
      font-weight: 600;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      padding: 3px 10px;
      border-radius: 6px;
      color: var(--text-primary);
      display: inline-flex;
      align-items: center;
      gap: 6px;
      cursor: pointer;
      word-break: break-all;
    }

    .repeat-attrs-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .attr-badge {
      font-size: 11px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 4px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-secondary);
    }

    .repeat-body-content {
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    .rationale-quote-box {
      background: var(--bg-surface);
      border-left: 3px solid var(--primary);
      padding: 10px 14px;
      border-radius: 0 6px 6px 0;
      font-size: 13px;
      color: var(--text-secondary);
      line-height: 1.5;
    }

    .rationale-title {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--text-muted);
      margin-bottom: 2px;
      letter-spacing: 0.03em;
    }

    .instance-table-wrap {
      overflow-x: auto;
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
    }

    table.instance-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
      text-align: left;
    }

    table.instance-table th {
      background: var(--bg-surface);
      padding: 8px 12px;
      font-weight: 600;
      color: var(--text-muted);
      border-bottom: 1px solid var(--border-subtle);
      white-space: nowrap;
    }

    table.instance-table td {
      padding: 8px 12px;
      border-bottom: 1px solid var(--border-subtle);
      color: var(--text-primary);
      vertical-align: middle;
    }

    table.instance-table tr:last-child td {
      border-bottom: none;
    }

    .inst-seq-cell {
      font-family: var(--font-mono);
      font-size: 13px;
      letter-spacing: 0.12em;
      white-space: nowrap;
    }

    .status-badge-ok {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 11px;
      font-weight: 600;
      color: var(--success);
      background: var(--success-light);
      padding: 1px 6px;
      border-radius: 4px;
    }

    .status-badge-err {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 11px;
      font-weight: 600;
      color: var(--danger);
      background: var(--danger-light);
      padding: 1px 6px;
      border-radius: 4px;
    }

    .negative-call-card {
      background: var(--bg-surface);
      border: 1px dashed var(--border-color);
      border-radius: 8px;
      padding: 24px;
      text-align: center;
      color: var(--text-muted);
      font-size: 14px;
    }

    .modal-overlay {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.5);
      backdrop-filter: blur(2px);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 1000;
      padding: 20px;
    }

    .modal-overlay.open {
      display: flex;
    }

    .modal-box {
      background: var(--bg-card);
      border-radius: 10px;
      border: 1px solid var(--border-color);
      width: 100%;
      max-width: 680px;
      max-height: 85vh;
      overflow-y: auto;
      box-shadow: var(--shadow-lg);
      display: flex;
      flex-direction: column;
    }

    .modal-header {
      padding: 16px 20px;
      border-bottom: 1px solid var(--border-color);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .modal-title {
      font-size: 16px;
      font-weight: 700;
    }

    .modal-close-btn {
      background: none;
      border: none;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 20px;
      line-height: 1;
    }

    .modal-body {
      padding: 20px;
      font-size: 13px;
      line-height: 1.6;
      color: var(--text-secondary);
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    .modal-footer {
      padding: 12px 20px;
      border-top: 1px solid var(--border-color);
      display: flex;
      justify-content: flex-end;
      gap: 10px;
      background: var(--bg-surface);
    }

    .dropzone {
      border: 2px dashed var(--border-color);
      border-radius: 8px;
      padding: 30px;
      text-align: center;
      cursor: pointer;
      background: var(--bg-surface);
      transition: all 0.2s ease;
    }
    .dropzone:hover, .dropzone.dragover {
      border-color: var(--primary);
      background: var(--primary-light);
    }

    .toast {
      position: fixed;
      bottom: 24px;
      right: 24px;
      background: var(--text-primary);
      color: var(--bg-primary);
      padding: 10px 16px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 500;
      box-shadow: var(--shadow-lg);
      transform: translateY(100px);
      opacity: 0;
      transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
      z-index: 2000;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .toast.show {
      transform: translateY(0);
      opacity: 1;
    }

    @media (max-width: 900px) {
      .main-workspace {
        flex-direction: column;
      }
      aside.sidebar {
        width: 100%;
        height: 260px;
      }
      .protein-hero-grid {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>

  <!-- Top Application Header -->
  <header class="app-header">
    <div class="header-brand">
      <div class="brand-icon">Ω</div>
      <div>
        <div class="brand-title">
          Repeat Reviewer
          <span class="brand-badge">LLM Discovery + UniProt Studio</span>
        </div>
      </div>
    </div>

    <div class="header-controls">
      <div class="dataset-picker-wrap">
        <label for="datasetSelect">Dataset:</label>
        <select id="datasetSelect" class="dataset-select"></select>
      </div>

      <button id="uploadBtn" class="btn btn-default" title="Upload custom JSON">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
        Upload JSON
      </button>

      <button id="pasteJsonBtn" class="btn btn-default" title="Paste JSON snippet">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect></svg>
        Paste
      </button>

      <button id="exportCuratedBtn" class="btn btn-primary" title="Export curated review decisions">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
        Export Curated
      </button>

      <button id="exportTsvBtn" class="btn btn-default" title="Export TSV summary spreadsheet">
        TSV
      </button>

      <button id="exportTidyTsvBtn" class="btn btn-default" title="Export one row per repeat copy (tidy TSV with coordinates and sequence)">
        Repeats TSV
      </button>

      <button id="themeToggleBtn" class="btn-icon" title="Toggle Dark/Light Mode">
        <svg id="themeIcon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>
      </button>

      <button id="helpBtn" class="btn-icon" title="Symbol Key & Guidelines (?)">
        ?
      </button>
    </div>
  </header>

  <!-- Global Metrics Strip -->
  <div class="metrics-bar">
    <div class="metric-item">
      <span class="metric-label">Proteins:</span>
      <span id="metricTotalProteins" class="metric-val">0</span>
    </div>

    <div class="metric-item">
      <span class="metric-label">Has Repeats:</span>
      <span id="metricHasRepeats" class="metric-val highlight">0 (0%)</span>
    </div>

    <div class="metric-item">
      <span class="metric-label">Motif Families:</span>
      <span id="metricTotalMotifs" class="metric-val">0</span>
    </div>

    <div class="metric-item">
      <span class="metric-label">Total Instances:</span>
      <span id="metricTotalInstances" class="metric-val">0</span>
    </div>

    <div class="metric-item">
      <span class="metric-label">Exact Substring Match:</span>
      <span id="metricVerifyRate" class="metric-val">100%</span>
    </div>

    <div class="metric-item" style="margin-left: auto;">
      <span class="metric-label">Curation Progress:</span>
      <div class="metric-progress">
        <div id="curationProgressBar" class="metric-progress-fill" style="width: 0%;"></div>
      </div>
      <span id="metricCurationProgress" class="metric-val">0 / 0</span>
    </div>
  </div>

  <!-- Main Split Layout -->
  <div class="main-workspace">
    
    <!-- Left Navigation Sidebar -->
    <aside class="sidebar">
      <div class="sidebar-search-box">
        <div class="search-input-wrap">
          <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="text" id="searchInput" placeholder="Search gene, UniProt, consensus, text...">
          <button id="clearSearchBtn" class="clear-search-btn">&times;</button>
        </div>

        <div class="filter-pills-row">
          <button class="filter-pill active" data-filter="repeat" data-val="all">All</button>
          <button class="filter-pill" data-filter="repeat" data-val="yes">Repeats Only</button>
          <button class="filter-pill" data-filter="repeat" data-val="no">No Repeats</button>
          <button class="filter-pill" data-filter="context" data-val="disordered_like">IDR</button>
          <button class="filter-pill" data-filter="context" data-val="structured_like">Structured</button>
          <button id="hideKnownPill" class="filter-pill" title="Filter out proteins flagged as Known to focus on potential novelty">Hide Known</button>
          <button id="noFlagsPill" class="filter-pill" title="Show only proteins with no reviewer flags or verdicts yet">No Flags</button>
        </div>

        <div class="sidebar-subfilter-row">
          <div>
            <label>Review: </label>
            <select id="curationFilterSelect">
              <option value="all">All Reviews</option>
              <option value="no_flags">No Flags (Unreviewed)</option>
              <option value="not_known">&#10022; Exclude Known</option>
              <option value="pending">Pending</option>
              <option value="starred">&#9733; Starred</option>
              <option value="slim">&#9670; SLiM</option>
              <option value="novel">&#10022; Novel</option>
              <option value="known">&#9679; Known</option>
              <option value="extend_known">&#8596; Extend Known Repeat</option>
              <option value="missed_structural">&#9888; Missed Structural Repeat</option>
              <option value="tandem_terminal">&#8677; Tandem Terminal Repeat</option>
              <option value="internal_tandem_disorder">&#8767; Internal Tandem Disorder</option>
              <option value="llm_missed_repeat">&#9888; LLM Missed Repeat</option>
              <option value="approved">Approved</option>
              <option value="flagged">Flagged</option>
              <option value="rejected">Rejected</option>
            </select>
          </div>

          <div>
            <label>Sort: </label>
            <select id="sortSelect">
              <option value="default">Default</option>
              <option value="gene">Gene (A-Z)</option>
              <option value="repeats_desc">Repeats (High-Low)</option>
              <option value="length_desc">Length (Long-Short)</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Protein list scrollable area -->
      <div id="proteinList" class="protein-list-scroll">
        <!-- Rendered dynamically -->
      </div>
    </aside>

    <!-- Right Main Details Panel -->
    <main id="mainContentView" class="content-view">
      <!-- Rendered dynamically -->
    </main>
  </div>

  <!-- Help & Symbol Reference Modal -->
  <div id="helpModal" class="modal-overlay">
    <div class="modal-box">
      <div class="modal-header">
        <div class="modal-title">Symbol Notation & Discovery Guidelines</div>
        <button id="closeHelpModal" class="modal-close-btn">&times;</button>
      </div>
      <div class="modal-body">
        <h4 style="color: var(--text-primary); margin-top: 4px;">Consensus Symbol Key (1 token = 1 residue position)</h4>
        <table class="instance-table" style="margin-top: 6px;">
          <thead>
            <tr><th>Symbol</th><th>Meaning / Residues</th></tr>
          </thead>
          <tbody>
            <tr><td><code>A..Y</code></td><td>Fixed standard amino acid (Conserved position)</td></tr>
            <tr><td><code>[XY]</code></td><td>Constrained choice of 2-3 specific residues (Conserved position)</td></tr>
            <tr><td><code>φ</code> (phi)</td><td>Hydrophobic, excluding proline (<code>A, V, I, L, M, F, W, Y</code>)</td></tr>
            <tr><td><code>ψ</code> (psi)</td><td>Large aliphatic (<code>V, I, L, M</code>)</td></tr>
            <tr><td><code>Ω</code> (omega)</td><td>Aromatic (<code>F, W, Y</code>)</td></tr>
            <tr><td><code>+</code></td><td>Basic / positively charged (<code>K, R</code>)</td></tr>
            <tr><td><code>-</code></td><td>Acidic / negatively charged (<code>D, E</code>)</td></tr>
            <tr><td><code>o</code></td><td>Polar uncharged (<code>S, T, N, Q</code>)</td></tr>
            <tr><td><code>x</code></td><td>Unconstrained single residue position (Not highlighted as conserved)</td></tr>
            <tr><td><code>(x){n,m}</code></td><td>Variable loop length between conserved anchors (repeats &ge; 20 aa)</td></tr>
          </tbody>
        </table>

        <h4 style="color: var(--text-primary); margin-top: 10px;">Live UniProt Domain & Repeat Annotations</h4>
        <p>When viewing any protein with a UniProt accession, the app automatically queries <code>rest.uniprot.org/uniprotkb/{accession}.json</code> to plot UniProt annotated <strong>Repeats</strong>, <strong>Domains</strong>, <strong>Zinc fingers</strong>, <strong>Coiled coils</strong>, and <strong>Disordered regions</strong> directly onto the Sequence Overview track.</p>

        <h4 style="color: var(--text-primary); margin-top: 10px;">Keyboard Shortcuts</h4>
        <ul style="padding-left: 20px;">
          <li><kbd>J</kbd> or <kbd>&darr;</kbd> : Next protein</li>
          <li><kbd>K</kbd> or <kbd>&uarr;</kbd> : Previous protein</li>
          <li><kbd>S</kbd> : Mark currently selected protein as <strong>Starred</strong></li>
          <li><kbd>M</kbd> : Toggle <strong>SLiM</strong> flag on currently selected protein</li>
          <li><kbd>N</kbd> : Toggle <strong>Novel</strong> flag on currently selected protein</li>
          <li><kbd>E</kbd> : Toggle <strong>Extend Known Repeat</strong> flag</li>
          <li><kbd>X</kbd> : Toggle <strong>Missed Structural Repeat</strong> flag</li>
          <li><kbd>T</kbd> : Toggle <strong>Tandem Terminal Repeat</strong> flag</li>
          <li><kbd>I</kbd> : Toggle <strong>Internal Tandem Disorder</strong> flag</li>
          <li><kbd>L</kbd> : Toggle <strong>LLM Missed Repeat</strong> flag</li>
          <li><kbd>A</kbd> : Mark currently selected protein as <strong>Approved</strong></li>
          <li><kbd>F</kbd> : Mark currently selected protein as <strong>Flagged</strong></li>
          <li><kbd>R</kbd> : Mark currently selected protein as <strong>Rejected</strong></li>
          <li><kbd>?</kbd> : Toggle this help dialog</li>
          <li><kbd>Esc</kbd> : Close dialogs</li>
        </ul>
      </div>
      <div class="modal-footer">
        <button id="closeHelpModalBtn" class="btn btn-primary">Got it</button>
      </div>
    </div>
  </div>

  <!-- Upload JSON Modal -->
  <div id="uploadModal" class="modal-overlay">
    <div class="modal-box">
      <div class="modal-header">
        <div class="modal-title">Upload Repeat Analysis Output</div>
        <button id="closeUploadModal" class="modal-close-btn">&times;</button>
      </div>
      <div class="modal-body">
        <p>Drag and drop a JSON / JSONL output file from the LLM repeat analyst or verify script, or browse your files.</p>
        <div id="dropzoneBox" class="dropzone">
          <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="margin: 0 auto 10px auto; color: var(--primary);"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
          <div style="font-weight: 600; color: var(--text-primary);">Choose a JSON file or drag it here</div>
          <div style="font-size: 11px; color: var(--text-muted); margin-top: 4px;">Supports raw LLM output or verified JSON format</div>
          <input type="file" id="fileInput" accept=".json,.jsonl" style="display: none;">
        </div>
      </div>
      <div class="modal-footer">
        <button id="cancelUploadBtn" class="btn btn-default">Cancel</button>
      </div>
    </div>
  </div>

  <!-- Paste JSON Modal -->
  <div id="pasteModal" class="modal-overlay">
    <div class="modal-box">
      <div class="modal-header">
        <div class="modal-title">Paste JSON Output</div>
        <button id="closePasteModal" class="modal-close-btn">&times;</button>
      </div>
      <div class="modal-body">
        <p>Paste a JSON object or array of repeat records below:</p>
        <textarea id="pasteTextarea" rows="12" style="width: 100%; font-family: var(--font-mono); font-size: 12px; padding: 10px; border-radius: 6px; border: 1px solid var(--border-color); background: var(--bg-surface); color: var(--text-primary); outline: none;" placeholder='[ { "seq_id": "SEQ_00007", ... } ]'></textarea>
      </div>
      <div class="modal-footer">
        <button id="cancelPasteBtn" class="btn btn-default">Cancel</button>
        <button id="confirmPasteBtn" class="btn btn-primary">Load Pasted JSON</button>
      </div>
    </div>
  </div>

  <!-- Toast Notification Container -->
  <div id="appToast" class="toast">
    <span id="toastMsg">Notification</span>
  </div>

  <!-- Embedded Data & Application Logic -->
  <script>
    const EMBEDDED_BUNDLE = __BUNDLE_JSON__;

    const TOP_IDP_SCALE = {
      "W": -0.884, "F": -0.697, "Y": -0.510, "I": -0.486, "M": -0.397,
      "L": -0.326, "V": -0.121, "N": 0.007,  "C": 0.020,  "T": 0.059,
      "A": 0.060,  "G": 0.166,  "R": 0.180,  "D": 0.192,  "H": 0.303,
      "Q": 0.318,  "K": 0.586,  "S": 0.341,  "E": 0.736,  "P": 0.987
    };

    const PHYS_SETS = {
      '+': new Set(['K', 'R']),
      '-': new Set(['D', 'E']),
      'φ': new Set(['A', 'V', 'I', 'L', 'M', 'F', 'W', 'Y']),
      'ψ': new Set(['V', 'I', 'L', 'M']),
      'Ω': new Set(['F', 'W', 'Y']),
      'o': new Set(['S', 'T', 'N', 'Q'])
    };

    const MOTIF_HEX = ['#3b82f6', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6', '#06b6d4'];

    // Light-to-dark shade endpoints per motif family (Copy 1 = lightest -> Copy N = darkest)
    const MOTIF_SHADE_RANGES = [
      ['#7dd3fc', '#1e3a8a'], // Motif 1 (Blue): light sky blue -> deep navy blue
      ['#6ee7b7', '#064e3b'], // Motif 2 (Green): light mint green -> deep forest green
      ['#fcd34d', '#78350f'], // Motif 3 (Amber): light gold amber -> deep burnt amber
      ['#f9a8d4', '#831843'], // Motif 4 (Pink): light rose pink -> deep burgundy rose
      ['#c4b5fd', '#3b0764'], // Motif 5 (Purple): light lavender -> deep royal violet
      ['#67e8f9', '#164e63'], // Motif 6 (Cyan): light aqua cyan -> deep dark teal
    ];

    function getMotifCopyShadeHex(rIdx, copyIdx, totalCopies) {
      const [lightHex, darkHex] = MOTIF_SHADE_RANGES[rIdx % MOTIF_SHADE_RANGES.length];
      const t = totalCopies <= 1 ? 0.45 : Math.max(0, Math.min(1, copyIdx / (totalCopies - 1)));
      const parseRgb = (h) => [
        parseInt(h.slice(1, 3), 16),
        parseInt(h.slice(3, 5), 16),
        parseInt(h.slice(5, 7), 16)
      ];
      const [r1, g1, b1] = parseRgb(lightHex);
      const [r2, g2, b2] = parseRgb(darkHex);
      const r = Math.round(r1 + (r2 - r1) * t);
      const g = Math.round(g1 + (g2 - g1) * t);
      const b = Math.round(b1 + (b2 - b1) * t);
      return '#' + [r, g, b].map(x => x.toString(16).padStart(2, '0')).join('');
    }

    function getChemHex(aa) {
      aa = (aa || '').toUpperCase();
      if ('AVILM'.includes(aa)) return '#f59e0b'; // hydrophobic amber
      if ('FYW'.includes(aa)) return '#a855f7';   // aromatic purple
      if ('KR'.includes(aa)) return '#3b82f6';    // basic blue
      if ('DE'.includes(aa)) return '#ef4444';    // acidic red
      if ('STNQ'.includes(aa)) return '#10b981';  // polar green
      if (aa === 'P') return '#ec4899';           // proline pink
      if (aa === 'G') return '#94a3b8';           // glycine slate
      if (aa === 'C') return '#eab308';           // cysteine gold
      if (aa === 'H') return '#06b6d4';           // histidine cyan
      return '#cbd5e1';
    }

    const state = {
      datasets: [...EMBEDDED_BUNDLE.datasets],
      currentDatasetId: EMBEDDED_BUNDLE.datasets[0].id,
      sequences: { ...EMBEDDED_BUNDLE.sequences },
      uniprotKeys: { ...EMBEDDED_BUNDLE.uniprot_keys },
      uniprotApiCache: {}, // accession -> { status: 'loading'|'loaded'|'error', features: [], repeats: [], domains: [], regions: [], comments: [] }
      alphafoldCache: {},  // accession -> { status: 'loading'|'loaded'|'error', pdbText: '', pdbUrl: '' }
      afViewer: null,
      afSpinning: false,
      afSidechainMode: 'conserved_phys', // 'conserved_phys' | 'conserved_motif' | 'all_repeat' | 'none'
      afLabelMode: 'auto_idr',           // 'auto_idr' | 'all_conserved' | 'copy_starts' | 'none'
      afBgMode: 'muted',                 // 'muted' | 'plddt'
      curation: {},
      activeSeqId: null,
      searchQuery: '',
      filters: {
        repeat: 'all',
        context: 'all',
        curation: 'all',
        spacing: 'all',
        hideKnown: false,
        noFlags: false
      },
      sort: 'default',
      seqWrapWidth: 60,
      seqColorMode: 'conserved_same', // 'conserved_same' | 'conserved_split' | 'full_span' | 'chemistry'
      seqExpanded: false
    };

    try {
      const savedCuration = localStorage.getItem('repeat_reviewer_curation');
      if (savedCuration) {
        state.curation = JSON.parse(savedCuration);
      }
      const savedUniprotCache = sessionStorage.getItem('repeat_reviewer_uniprot_api_v2');
      if (savedUniprotCache) {
        state.uniprotApiCache = JSON.parse(savedUniprotCache);
      }
    } catch (e) {}

    function saveCuration() {
      try {
        localStorage.setItem('repeat_reviewer_curation', JSON.stringify(state.curation));
      } catch (e) {}
    }

    function saveUniprotCache() {
      try {
        sessionStorage.setItem('repeat_reviewer_uniprot_api_v2', JSON.stringify(state.uniprotApiCache));
      } catch (e) {}
    }

    // Tokenize consensus string into structured tokens
    function parseConsensusTokens(consensus) {
      if (!consensus) return [];
      const tokens = [];
      let i = 0;
      while (i < consensus.length) {
        const rest = consensus.slice(i);
        const mVar = rest.match(/^\(?x\)?\{(\d+),(\d+)\}/);
        if (mVar) {
          tokens.push({
            type: 'var_x',
            raw: mVar[0],
            min: parseInt(mVar[1], 10),
            max: parseInt(mVar[2], 10),
            conserved: false
          });
          i += mVar[0].length;
          continue;
        }
        const mBr = rest.match(/^\[([^\]]+)\]/);
        if (mBr) {
          const chars = new Set();
          for (const c of mBr[1]) {
            if (PHYS_SETS[c]) {
              PHYS_SETS[c].forEach(x => chars.add(x));
            } else {
              chars.add(c.toUpperCase());
            }
          }
          tokens.push({
            type: 'choice',
            raw: mBr[0],
            chars,
            min: 1,
            max: 1,
            conserved: true
          });
          i += mBr[0].length;
          continue;
        }
        const ch = consensus[i];
        if (ch === 'x') {
          tokens.push({ type: 'x', raw: 'x', min: 1, max: 1, conserved: false });
        } else if (PHYS_SETS[ch]) {
          tokens.push({ type: 'phys', raw: ch, chars: PHYS_SETS[ch], min: 1, max: 1, conserved: true });
        } else {
          tokens.push({ type: 'fixed', raw: ch, chars: new Set([ch.toUpperCase()]), min: 1, max: 1, conserved: true });
        }
        i += 1;
      }
      return tokens;
    }

    // Align an instance subsequence to consensus tokens via DP so every conserved/physicochemically conserved position is identified
    function alignInstanceToConsensus(subseq, tokens) {
      const n = subseq.length;
      const m = tokens.length;
      if (m === 0 || n === 0) {
        return Array.from({ length: n }, () => ({ conserved: true, type: 'fixed', raw: '?' }));
      }
      const NEG_INF = -1e9;
      const dp = Array.from({ length: m + 1 }, () => Array.from({ length: n + 1 }, () => ({ score: NEG_INF, prev: null })));
      dp[0][0] = { score: 0, prev: null };

      for (let tIdx = 0; tIdx <= m; tIdx++) {
        for (let pos = 0; pos <= n; pos++) {
          const curScore = dp[tIdx][pos].score;
          if (curScore <= NEG_INF / 2) continue;

          if (tIdx < m) {
            const tok = tokens[tIdx];
            if (tok.type === 'var_x') {
              for (let step = 0; step <= n - pos; step++) {
                const npos = pos + step;
                const pen = (step >= tok.min && step <= tok.max)
                  ? 0
                  : -2 * Math.min(Math.abs(step - tok.min), Math.abs(step - tok.max));
                if (curScore + pen > dp[tIdx + 1][npos].score) {
                  dp[tIdx + 1][npos] = { score: curScore + pen, prev: { pt: tIdx, pp: pos, action: 'match_var' } };
                }
              }
            } else {
              if (pos < n) {
                const aa = subseq[pos].toUpperCase();
                let add = 0;
                if (!tok.conserved) {
                  add = 1;
                } else if (tok.chars && tok.chars.has(aa)) {
                  add = tok.type === 'fixed' ? 12 : (tok.type === 'choice' ? 10 : 8);
                } else {
                  add = -3;
                }
                if (curScore + add > dp[tIdx + 1][pos + 1].score) {
                  dp[tIdx + 1][pos + 1] = { score: curScore + add, prev: { pt: tIdx, pp: pos, action: 'match_1' } };
                }
              }
              const skipPen = tok.conserved ? -6 : -1;
              if (curScore + skipPen > dp[tIdx + 1][pos].score) {
                dp[tIdx + 1][pos] = { score: curScore + skipPen, prev: { pt: tIdx, pp: pos, action: 'skip_tok' } };
              }
            }
          }
          if (pos < n) {
            const insPen = -4;
            if (curScore + insPen > dp[tIdx][pos + 1].score) {
              dp[tIdx][pos + 1] = { score: curScore + insPen, prev: { pt: tIdx, pp: pos, action: 'ins_res' } };
            }
          }
        }
      }

      const res = Array.from({ length: n }, () => ({
        conserved: false,
        posConserved: false,
        matchesConsensus: false,
        raw: 'x',
        type: 'x',
        tokIdx: -1
      }));

      let ct = m;
      let cp = n;
      while (ct > 0 || cp > 0) {
        const step = dp[ct][cp].prev;
        if (!step) break;
        if (step.action === 'match_1') {
          const tok = tokens[step.pt];
          const aa = subseq[step.pp].toUpperCase();
          const matches = !tok.conserved || (tok.chars && tok.chars.has(aa));
          res[step.pp] = {
            conserved: tok.conserved && matches,
            posConserved: tok.conserved,
            matchesConsensus: matches,
            raw: tok.raw,
            type: tok.type,
            tokIdx: step.pt
          };
        }
        ct = step.pt;
        cp = step.pp;
      }
      return res;
    }

    // Fetch UniProt entry annotations from official REST API
    async function fetchUniProtAnnotations(accession) {
      if (!accession) return null;
      if (state.uniprotApiCache[accession] && state.uniprotApiCache[accession].status === 'loaded') {
        return state.uniprotApiCache[accession];
      }
      if (state.uniprotApiCache[accession] && state.uniprotApiCache[accession].status === 'loading') {
        return null;
      }

      state.uniprotApiCache[accession] = { status: 'loading' };
      try {
        const resp = await fetch(`https://rest.uniprot.org/uniprotkb/${accession}.json`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();

        const rawFeatures = data.features || [];
        const parsedFeatures = [];
        for (const f of rawFeatures) {
          const start = f.location?.start?.value;
          const end = f.location?.end?.value;
          if (!start || !end) continue;
          parsedFeatures.push({
            type: f.type,
            description: f.description || f.type,
            start: parseInt(start, 10),
            end: parseInt(end, 10),
            length: parseInt(end, 10) - parseInt(start, 10) + 1
          });
        }

        // Identify explicit Repeat features AND multi-copy Domains / Zinc fingers
        const typeCounts = {};
        for (const pf of parsedFeatures) {
          if (pf.type === 'Zinc finger' || pf.type === 'Domain') {
            const baseName = pf.description.replace(/\s+\d+.*$/, '').replace(/;.*$/, '').trim() || pf.type;
            const k = `${pf.type}:${baseName}`;
            typeCounts[k] = (typeCounts[k] || 0) + 1;
            pf._familyKey = k;
          }
        }

        const repeats = [];
        const domains = [];
        const regions = [];
        const repeatDescRegex = /\brepeats?\b|\btandem\b|\d+\s*[xX×]\s*\d+\s*AA/i;

        for (const pf of parsedFeatures) {
          const descHasRepeat = repeatDescRegex.test(pf.description || '');
          if (pf.type === 'Repeat') {
            pf.repeatKind = 'UniProt Repeat';
            repeats.push(pf);
          } else if (pf.type === 'Zinc finger') {
            if (typeCounts[pf._familyKey] >= 2 || descHasRepeat) {
              pf.repeatKind = 'Repeated Zinc Finger';
              repeats.push(pf);
            }
            domains.push(pf);
          } else if (pf.type === 'Domain') {
            if (typeCounts[pf._familyKey] >= 2 || descHasRepeat) {
              pf.repeatKind = 'Repeated Domain';
              repeats.push(pf);
            }
            domains.push(pf);
          } else if (['Motif', 'Coiled coil', 'DNA binding', 'Transmembrane', 'Intramembrane'].includes(pf.type)) {
            if (descHasRepeat) {
              pf.repeatKind = `UniProt ${pf.type} Repeat`;
              repeats.push(pf);
            }
            domains.push(pf);
          } else if (['Region', 'Compositional bias'].includes(pf.type)) {
            if (descHasRepeat) {
              pf.repeatKind = 'UniProt Repeat Region';
              repeats.push(pf);
            } else {
              regions.push(pf);
            }
          }
        }

        // Extract DOMAIN / SIMILARITY comments that mention repeats or architecture
        const comments = [];
        for (const c of (data.comments || [])) {
          if (['DOMAIN', 'SIMILARITY'].includes(c.commentType)) {
            const texts = (c.texts || []).map(t => t.value).filter(Boolean);
            if (texts.length > 0) {
              comments.push({ type: c.commentType, text: texts.join(' ') });
            }
          }
        }

        const entryObj = {
          status: 'loaded',
          accession,
          repeats,
          domains,
          regions,
          comments,
          fetchedAt: new Date().toISOString()
        };

        state.uniprotApiCache[accession] = entryObj;
        saveUniprotCache();

        // Re-render if the user is still viewing a protein with this accession
        const activeRec = getCurrentDataset().data.find(r => r.seq_id === state.activeSeqId);
        if (activeRec && activeRec.uniprot?.accession === accession) {
          renderTopologyAndUniprotSection(activeRec);
        }
        return entryObj;
      } catch (err) {
        state.uniprotApiCache[accession] = {
          status: 'error',
          error: err.message
        };
        const activeRec = getCurrentDataset().data.find(r => r.seq_id === state.activeSeqId);
        if (activeRec && activeRec.uniprot?.accession === accession) {
          renderTopologyAndUniprotSection(activeRec);
        }
        return null;
      }
    }

    // In-memory verification for raw datasets without coordinates
    function verifyRawRecords(records) {
      for (const rec of records) {
        const seqId = rec.seq_id;
        const seq = state.sequences[seqId] || '';
        rec.seq_length = seq.length || rec.seq_length || 0;
        
        if (!rec.uniprot && state.uniprotKeys[seqId]) {
          rec.uniprot = state.uniprotKeys[seqId];
        }

        for (const rep of (rec.repeats || [])) {
          if (!rep.verified_instances && rep.instances) {
            const mapped = [];
            let cursor = 0;
            for (const subRaw of rep.instances) {
              const sub = subRaw.trim().toUpperCase();
              let pos = seq.indexOf(sub, cursor);
              let orderNote = "in_order";
              if (pos === -1) {
                pos = seq.indexOf(sub);
                orderNote = pos !== -1 ? "out_of_order_or_duplicate" : "NOT_FOUND";
              }

              if (pos === -1) {
                mapped.push({
                  subsequence: sub,
                  verified: false,
                  start: null,
                  end: null,
                  status: "HALLUCINATED_OR_TYPO"
                });
              } else {
                mapped.push({
                  subsequence: sub,
                  verified: true,
                  start: pos + 1,
                  end: pos + sub.length,
                  length: sub.length,
                  status: orderNote
                });
                if (orderNote === "in_order") {
                  cursor = pos + sub.length;
                }
              }
            }

            const vSorted = mapped.filter(m => m.verified);
            for (let i = 1; i < vSorted.length; i++) {
              vSorted[i].linker_from_prev = vSorted[i].start - vSorted[i - 1].end - 1;
            }

            rep.verified_instances = mapped;
            rep.all_verified = mapped.length > 0 && mapped.every(m => m.verified);
          }

          // Pre-compute token alignment for every verified instance
          const tokens = parseConsensusTokens(rep.consensus);
          rep._tokens = tokens;
          for (const inst of (rep.verified_instances || [])) {
            if (inst.subsequence) {
              inst._alignment = alignInstanceToConsensus(inst.subsequence, tokens);
            }
          }
        }
      }
      return records;
    }

    for (const ds of state.datasets) {
      verifyRawRecords(ds.data);
    }

    function computeDisorderProfile(seq, win = 21) {
      if (!seq || seq.length === 0) return [];
      const scores = new Array(seq.length);
      const vals = [];
      for (let i = 0; i < seq.length; i++) {
        const aa = seq[i].toUpperCase();
        vals.push(TOP_IDP_SCALE[aa] !== undefined ? TOP_IDP_SCALE[aa] : 0.0);
      }

      const half = Math.floor(win / 2);
      for (let i = 0; i < seq.length; i++) {
        const start = Math.max(0, i - half);
        const end = Math.min(seq.length - 1, i + half);
        let s = 0;
        for (let j = start; j <= end; j++) {
          s += vals[j];
        }
        scores[i] = s / (end - start + 1);
      }
      return scores;
    }

    function showToast(msg) {
      const t = document.getElementById('appToast');
      document.getElementById('toastMsg').textContent = msg;
      t.classList.add('show');
      setTimeout(() => t.classList.remove('show'), 3000);
    }

    function getCurrentDataset() {
      return state.datasets.find(d => d.id === state.currentDatasetId) || state.datasets[0];
    }

    function getCurationKey(seqId) {
      return `${state.currentDatasetId}_${seqId}`;
    }

    function getProteinCuration(seqId) {
      const key = getCurationKey(seqId);
      const raw = state.curation[key] || { status: 'pending', notes: '', draftNote: '', noteHistory: [], tags: [] };
      // Migrate legacy single `notes` string into `noteHistory` if not yet migrated
      if (!Array.isArray(raw.noteHistory)) {
        raw.noteHistory = [];
        if (raw.notes && typeof raw.notes === 'string' && raw.notes.trim().length > 0) {
          raw.noteHistory.push({
            id: 'legacy_' + Date.now(),
            text: raw.notes.trim(),
            createdAt: raw.updatedAt || new Date().toISOString()
          });
          raw.draftNote = '';
          raw.notes = '';
          state.curation[key] = raw;
          saveCuration();
        }
      }
      if (raw.draftNote === undefined) {
        raw.draftNote = '';
      }
      return raw;
    }

    function getCombinedProteinNotes(cur) {
      const parts = (cur.noteHistory || []).map(n => n.text).filter(Boolean);
      if (cur.draftNote && cur.draftNote.trim()) {
        parts.push(cur.draftNote.trim());
      }
      return parts.join(' | ');
    }

    function setProteinCuration(seqId, updates, options = {}) {
      const key = getCurationKey(seqId);
      state.curation[key] = { ...getProteinCuration(seqId), ...updates, updatedAt: new Date().toISOString() };
      saveCuration();
      if (!options.skipListRender) {
        renderProteinList();
      }
      renderMetrics();
      if (!options.skipHeroRender) {
        renderDetailHeroCurator();
      }
    }

    function getChemClass(aa) {
      aa = aa.toUpperCase();
      if ('AVILM'.includes(aa)) return 'chem-hydrophobic';
      if ('FYW'.includes(aa)) return 'chem-aromatic';
      if ('KR'.includes(aa)) return 'chem-basic';
      if ('DE'.includes(aa)) return 'chem-acidic';
      if ('STNQ'.includes(aa)) return 'chem-polar';
      if (aa === 'P') return 'chem-proline';
      if (aa === 'G') return 'chem-glycine';
      if (aa === 'C') return 'chem-cysteine';
      if (aa === 'H') return 'chem-histidine';
      return '';
    }

    function hasAnyReviewerFlag(cur) {
      return Boolean(
        (cur.status && cur.status !== 'pending') ||
        cur.isSlim ||
        cur.novelty ||
        cur.extendKnown ||
        cur.missedStructural ||
        cur.tandemTerminal ||
        cur.internalTandemDisorder ||
        cur.llmMissedRepeat
      );
    }

    function renderMetrics() {
      const ds = getCurrentDataset();
      const records = ds.data;
      const total = records.length;
      let withRepeats = 0;
      let totalMotifs = 0;
      let totalInstances = 0;
      let verifiedInstances = 0;
      let curatedCount = 0;

      for (const r of records) {
        if (r.has_repeat) withRepeats++;
        const cur = getProteinCuration(r.seq_id);
        if (hasAnyReviewerFlag(cur)) curatedCount++;
        for (const rep of (r.repeats || [])) {
          totalMotifs++;
          for (const inst of (rep.verified_instances || [])) {
            totalInstances++;
            if (inst.verified) verifiedInstances++;
          }
        }
      }

      const pct = total > 0 ? Math.round((withRepeats / total) * 100) : 0;
      const verifyPct = totalInstances > 0 ? Math.round((verifiedInstances / totalInstances) * 100) : 100;
      const curPct = total > 0 ? Math.round((curatedCount / total) * 100) : 0;

      document.getElementById('metricTotalProteins').textContent = total;
      document.getElementById('metricHasRepeats').textContent = `${withRepeats} (${pct}%)`;
      document.getElementById('metricTotalMotifs').textContent = totalMotifs;
      document.getElementById('metricTotalInstances').textContent = totalInstances;
      document.getElementById('metricVerifyRate').textContent = `${verifyPct}% (${verifiedInstances}/${totalInstances})`;
      document.getElementById('metricCurationProgress').textContent = `${curatedCount} / ${total} (${curPct}%)`;
      document.getElementById('curationProgressBar').style.width = `${curPct}%`;
    }

    function getFilteredRecords(options = {}) {
      const ds = getCurrentDataset();
      let records = [...ds.data];
      const q = state.searchQuery.trim().toLowerCase();

      records = records.filter(rec => {
        if (options.keepActive && state.activeSeqId && rec.seq_id === state.activeSeqId) {
          return true;
        }
        const cur = getProteinCuration(rec.seq_id);
        if (q) {
          const up = rec.uniprot || {};
          const matchesGene = (up.gene_name || '').toLowerCase().includes(q);
          const matchesAcc = (up.accession || '').toLowerCase().includes(q);
          const matchesEntry = (up.entry_name || '').toLowerCase().includes(q);
          const matchesDesc = (up.description || '').toLowerCase().includes(q);
          const matchesId = (rec.seq_id || '').toLowerCase().includes(q);
          const matchesNotes = getCombinedProteinNotes(cur).toLowerCase().includes(q);
          const matchesRepeat = (rec.repeats || []).some(r => 
            (r.consensus || '').toLowerCase().includes(q) ||
            (r.rationale || '').toLowerCase().includes(q) ||
            (r.instances || []).some(i => i.toLowerCase().includes(q))
          );
          if (!matchesGene && !matchesAcc && !matchesEntry && !matchesDesc && !matchesId && !matchesNotes && !matchesRepeat) {
            return false;
          }
        }

        if (state.filters.repeat === 'yes' && !rec.has_repeat) return false;
        if (state.filters.repeat === 'no' && rec.has_repeat) return false;

        if (state.filters.context !== 'all') {
          const hasContext = (rec.repeats || []).some(r => r.sequence_context === state.filters.context);
          if (!hasContext) return false;
        }

        if (state.filters.hideKnown && cur.novelty === 'known') {
          return false;
        }

        if (state.filters.noFlags && hasAnyReviewerFlag(cur)) {
          return false;
        }

        if (state.filters.curation !== 'all') {
          if (state.filters.curation === 'no_flags' || state.filters.curation === 'pending') {
            if (hasAnyReviewerFlag(cur)) return false;
          } else if (state.filters.curation === 'not_known') {
            if (cur.novelty === 'known') return false;
          } else if (state.filters.curation === 'slim') {
            if (!cur.isSlim && cur.status !== 'slim') return false;
          } else if (state.filters.curation === 'novel') {
            if (cur.novelty !== 'novel') return false;
          } else if (state.filters.curation === 'known') {
            if (cur.novelty !== 'known') return false;
          } else if (state.filters.curation === 'extend_known') {
            if (!cur.extendKnown) return false;
          } else if (state.filters.curation === 'missed_structural') {
            if (!cur.missedStructural) return false;
          } else if (state.filters.curation === 'tandem_terminal') {
            if (!cur.tandemTerminal) return false;
          } else if (state.filters.curation === 'internal_tandem_disorder') {
            if (!cur.internalTandemDisorder) return false;
          } else if (state.filters.curation === 'llm_missed_repeat') {
            if (!cur.llmMissedRepeat) return false;
          } else if (cur.status !== state.filters.curation) {
            return false;
          }
        }

        return true;
      });

      if (state.sort === 'gene') {
        records.sort((a, b) => {
          const ga = (a.uniprot?.gene_name || a.seq_id).toLowerCase();
          const gb = (b.uniprot?.gene_name || b.seq_id).toLowerCase();
          return ga.localeCompare(gb);
        });
      } else if (state.sort === 'repeats_desc') {
        records.sort((a, b) => (b.repeats?.length || 0) - (a.repeats?.length || 0));
      } else if (state.sort === 'length_desc') {
        records.sort((a, b) => (b.seq_length || 0) - (a.seq_length || 0));
      }

      return records;
    }

    function renderProteinList(options = {}) {
      const container = document.getElementById('proteinList');
      const strictFiltered = getFilteredRecords({ keepActive: false });
      const prevActive = state.activeSeqId;

      if (!state.activeSeqId || (options.allowSwitchActive && !strictFiltered.some(r => r.seq_id === state.activeSeqId))) {
        state.activeSeqId = strictFiltered.length > 0 ? strictFiltered[0].seq_id : null;
      }

      const filtered = getFilteredRecords({ keepActive: !options.allowSwitchActive });

      if (filtered.length === 0) {
        container.innerHTML = '<div style="padding: 24px; text-align: center; color: var(--text-muted); font-size: 13px;">No proteins match your filters.</div>';
        if (prevActive !== state.activeSeqId) {
          renderActiveDetail();
        }
        return;
      }

      let html = '';
      for (const rec of filtered) {
        const isSelected = rec.seq_id === state.activeSeqId;
        const up = rec.uniprot || {};
        const gene = up.gene_name || rec.seq_id;
        const entry = up.entry_name ? ` (${up.entry_name})` : '';
        const desc = up.description || 'Blinded protein sequence';
        const numRepeats = rec.repeats ? rec.repeats.length : 0;
        const cur = getProteinCuration(rec.seq_id);

        let curBadge = '';
        if (cur.status === 'starred') {
          curBadge = '<span class="badge badge-review-starred">&#9733; Starred</span>';
        } else if (cur.status === 'approved') {
          curBadge = '<span class="badge badge-review-approved">&check; Approved</span>';
        } else if (cur.status === 'flagged') {
          curBadge = '<span class="badge badge-review-flagged">&quest; Flagged</span>';
        } else if (cur.status === 'rejected') {
          curBadge = '<span class="badge badge-review-rejected">&times; Rejected</span>';
        }

        let slimBadge = (cur.isSlim || cur.status === 'slim')
          ? '<span class="badge badge-review-slim">&#9670; SLiM</span>'
          : '';

        let noveltyBadge = '';
        if (cur.novelty === 'novel') {
          noveltyBadge = '<span class="badge badge-review-novel">&#10022; Novel</span>';
        } else if (cur.novelty === 'known') {
          noveltyBadge = '<span class="badge badge-review-known">&#9679; Known</span>';
        }

        let extendBadge = cur.extendKnown
          ? '<span class="badge badge-review-extend">&#8596; Extend Known</span>'
          : '';

        let missedBadge = cur.missedStructural
          ? '<span class="badge badge-review-missed">&#9888; Missed Structural</span>'
          : '';

        let tandemTerminalBadge = cur.tandemTerminal
          ? '<span class="badge badge-review-tandem-terminal">&#8677; Tandem Terminal</span>'
          : '';

        let internalTandemDisorderBadge = cur.internalTandemDisorder
          ? '<span class="badge badge-review-internal-tandem-disorder">&#8767; Internal Tandem Disorder</span>'
          : '';

        let llmMissedBadge = cur.llmMissedRepeat
          ? '<span class="badge badge-review-llm-missed">&#9888; LLM Missed Repeat</span>'
          : '';

        const savedCount = (cur.noteHistory || []).length + (cur.draftNote && cur.draftNote.trim() ? 1 : 0);
        const combinedNotes = getCombinedProteinNotes(cur);
        let noteBadge = savedCount > 0
          ? `<span class="badge badge-review-note" title="${combinedNotes.replace(/"/g, '&quot;')}">&#9998; ${savedCount > 1 ? savedCount + ' Notes' : 'Note'}</span>`
          : '';

        let repBadge = numRepeats > 0
          ? `<span class="badge badge-repeat-count">${numRepeats} ${numRepeats === 1 ? 'repeat' : 'repeats'}</span>`
          : `<span class="badge badge-no-repeat">No repeats</span>`;

        let flagBadges = (rec.flags || []).map(f => `<span class="badge badge-flag">${f}</span>`).join(' ');

        html += `
          <div class="protein-card-item ${isSelected ? 'selected' : ''}" data-seqid="${rec.seq_id}">
            <div class="protein-card-top">
              <div class="gene-title">${gene}<span style="font-size: 12px; font-weight: normal; color: var(--text-muted);">${entry}</span></div>
              <span class="seq-id-badge">${rec.seq_id}</span>
            </div>
            <div class="protein-desc" title="${desc}">${desc}</div>
            <div class="protein-badges-row">
              <span class="badge badge-length">${rec.seq_length || '?'} aa</span>
              ${repBadge}
              ${flagBadges}
              ${curBadge}
              ${slimBadge}
              ${noveltyBadge}
              ${extendBadge}
              ${missedBadge}
              ${tandemTerminalBadge}
              ${internalTandemDisorderBadge}
              ${llmMissedBadge}
              ${noteBadge}
            </div>
          </div>
        `;
      }

      container.innerHTML = html;

      container.querySelectorAll('.protein-card-item').forEach(el => {
        el.addEventListener('click', () => {
          const sid = el.getAttribute('data-seqid');
          state.activeSeqId = sid;
          renderProteinList();
          renderActiveDetail();
        });
      });

      if (options.allowSwitchActive && prevActive !== state.activeSeqId) {
        renderActiveDetail();
      }
    }

    function scrollSequenceToRange(startPos, endPos) {
      const target = document.getElementById(`res-${startPos}`);
      if (target) {
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
        for (let p = startPos; p <= (endPos || startPos); p++) {
          const el = document.getElementById(`res-${p}`);
          if (el) {
            el.style.outline = '2px solid var(--danger)';
            setTimeout(() => { el.style.outline = ''; }, 2200);
          }
        }
      }
    }

    function renderActiveDetail() {
      const main = document.getElementById('mainContentView');
      const ds = getCurrentDataset();
      const rec = ds.data.find(r => r.seq_id === state.activeSeqId);

      if (!rec) {
        main.innerHTML = '<div style="padding: 40px; text-align: center; color: var(--text-muted);">Select a protein on the left to inspect details.</div>';
        return;
      }

      const up = rec.uniprot || {};
      const seq = state.sequences[rec.seq_id] || '';
      const seqLen = rec.seq_length || seq.length;
      const repeats = rec.repeats || [];

      // Trigger UniProt API fetch if accession is available
      if (up.accession) {
        fetchUniProtAnnotations(up.accession);
      }

      // 1. Hero / Header Box
      let heroHtml = `
        <div class="detail-card">
          <div class="card-body">
            <div class="protein-hero-grid">
              <div class="hero-meta">
                <div class="hero-title-row">
                  <span class="hero-gene-name">${up.gene_name || rec.seq_id}</span>
                  ${up.entry_name ? `<span class="hero-entry-name">${up.entry_name}</span>` : ''}
                  ${up.accession ? `
                    <a href="https://www.uniprot.org/uniprotkb/${up.accession}/entry" target="_blank" rel="noopener" class="hero-accession-link">
                      ${up.accession}
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>
                    </a>` : ''}
                  <span class="seq-id-badge" style="font-size: 12px;">Blinded: ${rec.seq_id}</span>
                  <span class="badge badge-length" style="font-size: 12px;">${seqLen} residues</span>
                </div>
                <div class="hero-description">${up.description || 'Blinded human protein record'}</div>
                <div class="hero-tags-row">
                  ${(rec.flags || []).map(f => `<span class="badge badge-flag">${f}</span>`).join('')}
                  ${repeats.length > 0 
                    ? `<span class="badge badge-repeat-count">${repeats.length} distinct repeat ${repeats.length === 1 ? 'motif' : 'motifs'}</span>` 
                    : '<span class="badge badge-no-repeat">No repeats identified by LLM</span>'}
                </div>
              </div>

              <div class="curator-decision-box" id="curatorDecisionBox"></div>
            </div>
          </div>
        </div>
      `;

      // 2. Sequence Overview: LLM Repeats + UniProt Domains/Repeats + TOP-IDP Disorder
      let topologyHtml = '';
      if (seqLen > 0) {
        topologyHtml = `
          <div class="detail-card" id="topologyOverviewCard">
            <!-- Populated by renderTopologyAndUniprotSection -->
          </div>
        `;
      }

      // 2.5 AlphaFold 3D Structure Viewer (ONLY for proteins with repeats)
      let alphafoldHtml = '';
      if (rec.has_repeat && repeats.length > 0 && up.accession) {
        alphafoldHtml = `
          <div class="detail-card" id="alphafoldStructureCard">
            <!-- Populated by renderAlphaFoldSection -->
          </div>
        `;
      }

      // 3. Complete Sequence Explorer
      let seqExplorerHtml = '';
      if (seq && seq.length > 0) {
        seqExplorerHtml = `
          <div class="detail-card">
            <div class="card-header">
              <span class="card-title">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="4" y1="9" x2="20" y2="9"></line><line x1="4" y1="15" x2="20" y2="15"></line><line x1="10" y1="3" x2="8" y2="21"></line><line x1="16" y1="3" x2="14" y2="21"></line></svg>
                Full Sequence Explorer (${seqLen} aa)
              </span>
              <div class="seq-options">
                <span style="font-size: 11px; color: var(--text-muted); font-weight: 600;">Motif Coloring:</span>
                <div class="color-mode-pills">
                  <button class="color-mode-btn ${state.seqColorMode === 'conserved_same' ? 'active' : ''}" data-mode="conserved_same" title="Color each conserved or physicochemically conserved motif position in the same motif color">Conserved Positions (Same Color)</button>
                  <button class="color-mode-btn ${state.seqColorMode === 'conserved_split' ? 'active' : ''}" data-mode="conserved_split" title="Distinguish fixed vs physicochemically conserved positions">Fixed vs Phys</button>
                  <button class="color-mode-btn ${state.seqColorMode === 'full_span' ? 'active' : ''}" data-mode="full_span" title="Color full repeat window">Full Span</button>
                  <button class="color-mode-btn ${state.seqColorMode === 'chemistry' ? 'active' : ''}" data-mode="chemistry" title="Color all amino acids by residue chemistry">Chemistry</button>
                </div>
                <button id="toggleExpandSeqBtn" class="btn btn-default" style="padding: 3px 8px; font-size: 11px;">${state.seqExpanded ? 'Compact Scroll' : 'Expand All Lines'}</button>
                <button id="copyFastaBtn" class="btn btn-default" style="padding: 3px 8px; font-size: 11px;">Copy FASTA</button>
              </div>
            </div>
            <div class="card-body" style="padding: 12px 18px;">
              <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 8px; display: flex; align-items: center; gap: 14px; flex-wrap: wrap;">
                <span><strong>Solid badge</strong> = Conserved or physicochemically conserved motif position (same color per motif)</span>
                <span><strong>Underlined light span</strong> = Unconstrained spacer (<code>x</code>) inside motif</span>
                <span>Hover any residue for exact position &amp; consensus token</span>
              </div>
              <div id="seqViewer" class="sequence-viewer-box ${state.seqExpanded ? 'expanded' : ''}">
                ${renderFormattedSequence(seq, repeats)}
              </div>
            </div>
          </div>
        `;
      }

      // 4. Repeat Motifs Section
      let motifsHtml = '';
      if (rec.has_repeat && repeats.length > 0) {
        motifsHtml = `
          <div class="detail-card">
            <div class="card-header">
              <span class="card-title">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
                Discovered Repeat Motifs (${repeats.length})
              </span>
            </div>
            <div class="card-body">
              ${repeats.map((rep, idx) => renderRepeatMotifCard(rep, idx, rec)).join('')}
            </div>
          </div>
        `;
      } else {
        motifsHtml = `
          <div class="detail-card">
            <div class="card-header">
              <span class="card-title">Repeat Motifs</span>
            </div>
            <div class="card-body">
              <div class="negative-call-card">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="margin: 0 auto 8px auto; color: var(--text-muted);"><circle cx="12" cy="12" r="10"></circle><line x1="8" y1="12" x2="16" y2="12"></line></svg>
                <div style="font-weight: 600; color: var(--text-primary);">No repeat motifs reported by model</div>
                <div style="font-size: 12px; margin-top: 4px;">Check the UniProt annotations above and Full Sequence Explorer to audit this negative call.</div>
              </div>
            </div>
          </div>
        `;
      }

      main.innerHTML = heroHtml + topologyHtml + alphafoldHtml + seqExplorerHtml + motifsHtml;

      renderDetailHeroCurator();
      if (seqLen > 0) {
        renderTopologyAndUniprotSection(rec);
      }
      if (rec.has_repeat && repeats.length > 0 && up.accession) {
        renderAlphaFoldSection(rec);
        fetchAlphaFoldPdb(up.accession);
      }

      // Color mode buttons
      main.querySelectorAll('.color-mode-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          state.seqColorMode = btn.getAttribute('data-mode');
          main.querySelectorAll('.color-mode-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const box = document.getElementById('seqViewer');
          if (box) box.innerHTML = renderFormattedSequence(seq, repeats);
        });
      });

      const expandBtn = document.getElementById('toggleExpandSeqBtn');
      if (expandBtn) {
        expandBtn.addEventListener('click', () => {
          state.seqExpanded = !state.seqExpanded;
          const box = document.getElementById('seqViewer');
          if (box) box.classList.toggle('expanded', state.seqExpanded);
          expandBtn.textContent = state.seqExpanded ? 'Compact Scroll' : 'Expand All Lines';
        });
      }

      const copyFastaBtn = document.getElementById('copyFastaBtn');
      if (copyFastaBtn) {
        copyFastaBtn.addEventListener('click', () => {
          const header = `>${up.entry_name || rec.seq_id} | ${up.gene_name || ''} ${up.description || ''}`;
          const fasta = `${header}\n${seq}\n`;
          navigator.clipboard.writeText(fasta).then(() => showToast('FASTA copied to clipboard!'));
        });
      }
    }

    function escapeHtml(str) {
      return String(str || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function renderPastNotesList(seqId) {
      const container = document.getElementById('pastNotesContainer');
      if (!container) return;
      const cur = getProteinCuration(seqId);
      const history = cur.noteHistory || [];
      if (history.length === 0) {
        container.innerHTML = '';
        return;
      }

      const itemsHtml = [...history].reverse().map(item => {
        const timeStr = item.createdAt ? new Date(item.createdAt).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '';
        return `
          <div class="past-note-item" data-note-id="${escapeHtml(item.id)}">
            <div style="flex: 1; min-width: 0;">
              <div class="past-note-text">${escapeHtml(item.text)}</div>
              ${timeStr ? `<div class="past-note-meta">${escapeHtml(timeStr)}</div>` : ''}
            </div>
            <button type="button" class="past-note-delete-btn" data-delete-note="${escapeHtml(item.id)}" title="Remove this note">&times;</button>
          </div>
        `;
      }).join('');

      container.innerHTML = `
        <div style="font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted); margin-top: 2px;">
          Saved Notes (${history.length})
        </div>
        <div class="past-notes-list">
          ${itemsHtml}
        </div>
      `;

      container.querySelectorAll('.past-note-delete-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          const noteId = btn.getAttribute('data-delete-note');
          const latestCur = getProteinCuration(seqId);
          const nextHistory = (latestCur.noteHistory || []).filter(n => n.id !== noteId);
          setProteinCuration(seqId, { noteHistory: nextHistory, notes: getCombinedProteinNotes({ ...latestCur, noteHistory: nextHistory }) }, { skipHeroRender: true });
          renderPastNotesList(seqId);
          showToast('Note removed');
        });
      });
    }

    function addSavedNoteForProtein(seqId) {
      const notesInput = document.getElementById('curatorNotesText');
      if (!notesInput) return;
      const text = notesInput.value.trim();
      if (!text) return;

      const latestCur = getProteinCuration(seqId);
      const newNote = {
        id: 'note_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6),
        text,
        createdAt: new Date().toISOString()
      };
      const nextHistory = [...(latestCur.noteHistory || []), newNote];
      notesInput.value = '';
      setProteinCuration(
        seqId,
        {
          noteHistory: nextHistory,
          draftNote: '',
          notes: getCombinedProteinNotes({ ...latestCur, noteHistory: nextHistory, draftNote: '' })
        },
        { skipHeroRender: true }
      );
      renderPastNotesList(seqId);
      const tsEl = document.getElementById('curatorTimestamp');
      if (tsEl) tsEl.textContent = 'Saved ' + new Date().toLocaleTimeString();
      const stEl = document.getElementById('curatorNoteStatus');
      if (stEl) {
        stEl.textContent = 'Note added ✓';
        stEl.style.color = 'var(--success)';
      }
      showToast('Note saved!');
    }

    function renderDetailHeroCurator() {
      const box = document.getElementById('curatorDecisionBox');
      if (!box) return;
      const rec = getCurrentDataset().data.find(r => r.seq_id === state.activeSeqId);
      if (!rec) return;

      const cur = getProteinCuration(rec.seq_id);

      box.innerHTML = `
        <div class="curator-title">
          <span>Reviewer Verdict</span>
          <span id="curatorTimestamp" style="font-weight: 500; font-size: 10px;">${cur.updatedAt ? 'Saved ' + new Date(cur.updatedAt).toLocaleTimeString() : 'Unreviewed'}</span>
        </div>
        <div class="curator-btn-group">
          <button type="button" class="curator-btn ${cur.status === 'starred' ? 'active-star' : ''}" data-action="starred" title="Star this protein (Shortcut: S)">
            &#9733; Star
          </button>
          <button type="button" class="curator-btn ${cur.status === 'approved' ? 'active-approve' : ''}" data-action="approved" title="Approve repeat call (Shortcut: A)">
            &check; Approve
          </button>
          <button type="button" class="curator-btn ${cur.status === 'flagged' ? 'active-flag' : ''}" data-action="flagged" title="Flag for follow-up (Shortcut: F)">
            &quest; Flag
          </button>
          <button type="button" class="curator-btn ${cur.status === 'rejected' ? 'active-reject' : ''}" data-action="rejected" title="Reject repeat call (Shortcut: R)">
            &times; Reject
          </button>
        </div>
        <div class="curator-btn-group">
          <button type="button" class="curator-btn ${(cur.isSlim || cur.status === 'slim') ? 'active-slim' : ''}" data-action="slim" title="Flag as Short Linear Motif / SLiM (Shortcut: M)">
            &#9670; SLiM
          </button>
          <button type="button" class="curator-btn ${cur.novelty === 'novel' ? 'active-novel' : ''}" data-action="novel" title="Mark repeat as Novel (Shortcut: N)">
            &#10022; Novel
          </button>
          <button type="button" class="curator-btn ${cur.novelty === 'known' ? 'active-known' : ''}" data-action="known" title="Mark repeat as Known">
            &#9679; Known
          </button>
        </div>
        <div class="curator-btn-group">
          <button type="button" class="curator-btn ${cur.extendKnown ? 'active-extend' : ''}" data-action="extend_known" title="Flag as Extend Known Repeat (Shortcut: E)">
            &#8596; Extend Known Repeat
          </button>
          <button type="button" class="curator-btn ${cur.missedStructural ? 'active-missed' : ''}" data-action="missed_structural" title="Flag as Missed Structural Repeat (Shortcut: X)">
            &#9888; Missed Structural Repeat
          </button>
        </div>
        <div class="curator-btn-group">
          <button type="button" class="curator-btn ${cur.tandemTerminal ? 'active-tandem-terminal' : ''}" data-action="tandem_terminal" title="Flag as Tandem Terminal Repeat (Shortcut: T)">
            &#8677; Tandem Terminal Repeat
          </button>
          <button type="button" class="curator-btn ${cur.internalTandemDisorder ? 'active-internal-tandem-disorder' : ''}" data-action="internal_tandem_disorder" title="Flag as Internal Tandem Disorder (Shortcut: I)">
            &#8767; Internal Tandem Disorder
          </button>
        </div>
        <div class="curator-btn-group">
          <button type="button" class="curator-btn ${cur.llmMissedRepeat ? 'active-llm-missed' : ''}" data-action="llm_missed_repeat" title="Flag as LLM Missed Repeat (Shortcut: L)">
            &#9888; LLM Missed Repeat
          </button>
        </div>
        <textarea id="curatorNotesText" class="curator-notes-input" placeholder="Write a note and click Save Note (or Cmd/Ctrl+Enter)..."></textarea>
        <div class="curator-notes-footer">
          <span id="curatorNoteStatus" style="font-size: 10.5px; color: var(--text-muted);">${cur.draftNote ? 'Draft saved' : 'Type a note below'}</span>
          <button type="button" id="saveCuratorNoteBtn" class="btn btn-primary" style="padding: 3px 10px; font-size: 11px;">Save Note</button>
        </div>
        <div id="pastNotesContainer"></div>
      `;

      const notesInput = document.getElementById('curatorNotesText');
      if (notesInput) {
        notesInput.value = cur.draftNote || '';

        // Prevent global keyboard shortcuts from firing while typing in the note box
        notesInput.addEventListener('keydown', (e) => {
          e.stopPropagation();
          if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
            e.preventDefault();
            addSavedNoteForProtein(rec.seq_id);
          }
        });

        // Auto-save draft without re-rendering #curatorDecisionBox so focus and cursor never jump
        notesInput.addEventListener('input', (e) => {
          const val = e.target.value;
          const latestCur = getProteinCuration(rec.seq_id);
          setProteinCuration(
            rec.seq_id,
            {
              draftNote: val,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: val })
            },
            { skipHeroRender: true, skipListRender: true }
          );
          const stEl = document.getElementById('curatorNoteStatus');
          if (stEl) {
            stEl.textContent = val.trim() ? 'Draft saved · Click Save Note to add to list' : 'Type a note below';
            stEl.style.color = 'var(--text-muted)';
          }
        });

        notesInput.addEventListener('blur', () => {
          renderProteinList();
        });
      }

      const saveNoteBtn = document.getElementById('saveCuratorNoteBtn');
      if (saveNoteBtn) {
        saveNoteBtn.addEventListener('click', () => {
          addSavedNoteForProtein(rec.seq_id);
        });
      }

      renderPastNotesList(rec.seq_id);

      box.querySelectorAll('.curator-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          const action = btn.getAttribute('data-action');
          const latestCur = getProteinCuration(rec.seq_id);
          const currentDraft = document.getElementById('curatorNotesText')?.value ?? latestCur.draftNote ?? '';
          if (action === 'slim') {
            const nextSlim = !(latestCur.isSlim || latestCur.status === 'slim');
            const nextStatus = latestCur.status === 'slim' ? 'pending' : (latestCur.status || 'pending');
            setProteinCuration(rec.seq_id, {
              status: nextStatus,
              isSlim: nextSlim,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextSlim ? 'Flagged as SLiM ◆' : 'Removed SLiM flag');
          } else if (action === 'novel' || action === 'known') {
            const nextNovelty = latestCur.novelty === action ? null : action;
            setProteinCuration(rec.seq_id, {
              novelty: nextNovelty,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextNovelty ? `Marked as ${nextNovelty.toUpperCase()}` : `Cleared ${action} flag`);
          } else if (action === 'extend_known') {
            const nextExtend = !latestCur.extendKnown;
            setProteinCuration(rec.seq_id, {
              extendKnown: nextExtend,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextExtend ? 'Flagged: Extend Known Repeat ↔' : 'Cleared Extend Known Repeat flag');
          } else if (action === 'missed_structural') {
            const nextMissed = !latestCur.missedStructural;
            setProteinCuration(rec.seq_id, {
              missedStructural: nextMissed,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextMissed ? 'Flagged: Missed Structural Repeat ⚠' : 'Cleared Missed Structural Repeat flag');
          } else if (action === 'tandem_terminal') {
            const nextTandemTerminal = !latestCur.tandemTerminal;
            setProteinCuration(rec.seq_id, {
              tandemTerminal: nextTandemTerminal,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextTandemTerminal ? 'Flagged: Tandem Terminal Repeat ⇥' : 'Cleared Tandem Terminal Repeat flag');
          } else if (action === 'internal_tandem_disorder') {
            const nextInternalTandemDisorder = !latestCur.internalTandemDisorder;
            setProteinCuration(rec.seq_id, {
              internalTandemDisorder: nextInternalTandemDisorder,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextInternalTandemDisorder ? 'Flagged: Internal Tandem Disorder ∿' : 'Cleared Internal Tandem Disorder flag');
          } else if (action === 'llm_missed_repeat') {
            const nextLlmMissed = !latestCur.llmMissedRepeat;
            setProteinCuration(rec.seq_id, {
              llmMissedRepeat: nextLlmMissed,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(nextLlmMissed ? 'Flagged: LLM Missed Repeat ⚠' : 'Cleared LLM Missed Repeat flag');
          } else {
            const newStatus = latestCur.status === action ? 'pending' : action;
            setProteinCuration(rec.seq_id, {
              status: newStatus,
              draftNote: currentDraft,
              notes: getCombinedProteinNotes({ ...latestCur, draftNote: currentDraft })
            });
            showToast(`Marked as ${newStatus.toUpperCase()}`);
          }
        });
      });
    }

    // Render Sequence Overview Card with LLM Repeats + Live UniProt Domains/Repeats + TOP-IDP Curve
    function renderTopologyAndUniprotSection(rec) {
      const card = document.getElementById('topologyOverviewCard');
      if (!card) return;

      const seq = state.sequences[rec.seq_id] || '';
      const seqLen = rec.seq_length || seq.length || 1;
      const repeats = rec.repeats || [];
      const up = rec.uniprot || {};
      const upData = up.accession ? state.uniprotApiCache[up.accession] : null;

      let uniprotStatusBadge = '';
      if (!up.accession) {
        uniprotStatusBadge = `<span style="font-size: 11px; color: var(--text-muted);">No UniProt accession</span>`;
      } else if (!upData || upData.status === 'loading') {
        uniprotStatusBadge = `<span style="font-size: 11px; color: var(--primary); font-weight: 600;">&#8635; Fetching UniProt (${up.accession})...</span>`;
      } else if (upData.status === 'error') {
        uniprotStatusBadge = `<button id="retryUniprotBtn" class="btn btn-default" style="padding: 2px 8px; font-size: 11px; color: var(--danger);">Retry UniProt API (${up.accession})</button>`;
      } else {
        const repCnt = upData.repeats.length;
        const domCnt = upData.domains.length;
        uniprotStatusBadge = `<span style="font-size: 11px; color: var(--success); font-weight: 600;">&check; UniProt (${up.accession}): ${repCnt} repeat features, ${domCnt} domains/motifs</span>`;
      }

      // Build SVG with tracks:
      // Track 1 (Y=24): LLM Discovered Repeats
      // Track 2 (Y=52): UniProt Noted Repeats (Repeat features & repeated domains/ZnF)
      // Track 3 (Y=80): UniProt Domains, Zinc Fingers, Coiled Coils, Disordered Regions
      // Track 4 (Y=110..165): TOP-IDP Disorder Propensity Profile
      const width = 840;
      const height = 195;
      const margin = { top: 16, right: 20, bottom: 28, left: 115 };
      const plotW = width - margin.left - margin.right;
      const llmTrackY = 24;
      const upRepTrackY = 52;
      const upDomTrackY = 80;
      const disorderY = 108;
      const plotH = 56;

      function xScale(pos) {
        return margin.left + ((Math.max(1, Math.min(seqLen, pos)) - 1) / (seqLen - 1 || 1)) * plotW;
      }

      const scores = computeDisorderProfile(seq, 21);
      const minS = -0.8;
      const maxS = 1.0;
      function yScale(score) {
        const norm = (score - minS) / (maxS - minS);
        return disorderY + plotH - (norm * plotH);
      }

      const zeroY = yScale(0.0);
      const thresholdY = yScale(0.22);

      let pathD = `M ${xScale(1)} ${zeroY}`;
      for (let i = 0; i < scores.length; i++) {
        const x = xScale(i + 1);
        const y = yScale(scores[i]);
        pathD += ` L ${x.toFixed(1)} ${y.toFixed(1)}`;
      }
      pathD += ` L ${xScale(seqLen)} ${zeroY} Z`;

      const tickStep = seqLen > 800 ? 200 : seqLen > 400 ? 100 : 50;
      let ticksHtml = '';
      for (let p = 1; p <= seqLen; p += tickStep) {
        const x = xScale(p);
        ticksHtml += `
          <line x1="${x}" y1="${disorderY + plotH}" x2="${x}" y2="${disorderY + plotH + 5}" stroke="var(--border-color)" stroke-width="1"></line>
          <text x="${x}" y="${disorderY + plotH + 16}" font-size="10" fill="var(--text-muted)" text-anchor="middle">${p}</text>
        `;
      }

      // 1. LLM Repeat blocks (with conserved position ticks!)
      let llmBlocksHtml = '';
      repeats.forEach((rep, rIdx) => {
        const colorVar = `var(--motif-${rIdx % 6})`;
        const bgVar = `var(--motif-${rIdx % 6}-bg)`;
        const vInstances = rep.verified_instances || [];
        vInstances.forEach((inst, iIdx) => {
          if (!inst.verified) return;
          const x1 = xScale(inst.start);
          const x2 = xScale(inst.end);
          const bw = Math.max(x2 - x1, 4);

          let conservedTicks = '';
          const al = inst._alignment || [];
          for (let k = 0; k < al.length; k++) {
            if (al[k].conserved) {
              const rx = xScale(inst.start + k);
              conservedTicks += `<line x1="${rx.toFixed(1)}" y1="${llmTrackY - 7}" x2="${rx.toFixed(1)}" y2="${llmTrackY + 7}" stroke="${colorVar}" stroke-width="${Math.max(1.5, plotW / seqLen)}"></line>`;
            }
          }

          llmBlocksHtml += `
            <g class="track-block-group" cursor="pointer" data-start="${inst.start}" data-end="${inst.end}">
              <rect x="${x1}" y="${llmTrackY - 7}" width="${bw}" height="14" rx="3" fill="${bgVar}" stroke="${colorVar}" stroke-width="1.5">
                <title>LLM Motif #${rIdx + 1} (Copy ${iIdx + 1}): ${inst.start}–${inst.end} (${inst.length} aa)\nConsensus: ${rep.consensus}\nSubsequence: ${inst.subsequence}</title>
              </rect>
              ${conservedTicks}
            </g>
          `;
        });
      });

      // 2. UniProt Repeats Track
      let upRepeatBlocksHtml = '';
      if (upData && upData.status === 'loaded') {
        if (upData.repeats.length === 0) {
          upRepeatBlocksHtml = `<text x="${margin.left + 8}" y="${upRepTrackY + 3}" font-size="10" fill="var(--text-muted)" font-style="italic">No repeats annotated in UniProtKB</text>`;
        } else {
          upData.repeats.forEach((uf) => {
            const x1 = xScale(uf.start);
            const x2 = xScale(uf.end);
            const bw = Math.max(x2 - x1, 5);
            const isExplicitRepeat = uf.type === 'Repeat' || uf.repeatKind === 'UniProt Repeat Region';
            const fillCol = isExplicitRepeat ? '#f59e0b' : '#0891b2';
            const shortLabel = uf.description.replace(/;.*$/, '');
            upRepeatBlocksHtml += `
              <g class="track-block-group" cursor="pointer" data-start="${uf.start}" data-end="${uf.end}">
                <rect x="${x1}" y="${upRepTrackY - 7}" width="${bw}" height="14" rx="3" fill="${fillCol}" opacity="0.88" stroke="var(--bg-card)" stroke-width="1">
                  <title>[${uf.repeatKind}] ${uf.description}: ${uf.start}–${uf.end} (${uf.length} aa)</title>
                </rect>
                ${bw > 26 ? `<text x="${x1 + bw / 2}" y="${upRepTrackY + 3}" font-size="8.5" fill="#ffffff" font-weight="700" text-anchor="middle" pointer-events="none">${shortLabel.slice(0, Math.floor(bw / 5.5))}</text>` : ''}
              </g>
            `;
          });
        }
      }

      // 3. UniProt Domains & Disordered Regions Track
      let upDomainBlocksHtml = '';
      if (upData && upData.status === 'loaded') {
        // Draw disordered/bias regions first as subtle backdrop bars
        upData.regions.forEach((reg) => {
          const x1 = xScale(reg.start);
          const x2 = xScale(reg.end);
          const bw = Math.max(x2 - x1, 4);
          const isDisordered = reg.description.toLowerCase().includes('disordered');
          const col = isDisordered ? 'rgba(139, 92, 246, 0.35)' : 'rgba(100, 116, 139, 0.25)';
          upDomainBlocksHtml += `
            <g class="track-block-group" cursor="pointer" data-start="${reg.start}" data-end="${reg.end}">
              <rect x="${x1}" y="${upDomTrackY - 5}" width="${bw}" height="10" rx="2" fill="${col}" stroke="rgba(139, 92, 246, 0.6)" stroke-width="1">
                <title>[UniProt ${reg.type}] ${reg.description}: ${reg.start}–${reg.end} (${reg.length} aa)</title>
              </rect>
            </g>
          `;
        });

        // Draw Domains / Motifs / Coiled coils
        upData.domains.forEach((dom) => {
          const x1 = xScale(dom.start);
          const x2 = xScale(dom.end);
          const bw = Math.max(x2 - x1, 5);
          const col = dom.type === 'Zinc finger' ? '#0891b2' : (dom.type === 'Coiled coil' ? '#10b981' : '#6366f1');
          const shortLabel = dom.description.replace(/;.*$/, '');
          upDomainBlocksHtml += `
            <g class="track-block-group" cursor="pointer" data-start="${dom.start}" data-end="${dom.end}">
              <rect x="${x1}" y="${upDomTrackY - 7}" width="${bw}" height="14" rx="3" fill="${col}" opacity="0.88" stroke="var(--bg-card)" stroke-width="1">
                <title>[UniProt ${dom.type}] ${dom.description}: ${dom.start}–${dom.end} (${dom.length} aa)</title>
              </rect>
              ${bw > 28 ? `<text x="${x1 + bw / 2}" y="${upDomTrackY + 3}" font-size="8.5" fill="#ffffff" font-weight="600" text-anchor="middle" pointer-events="none">${shortLabel.slice(0, Math.floor(bw / 5.5))}</text>` : ''}
            </g>
          `;
        });
      }

      // Build UniProt Summary & Feature Chips below the SVG
      let uniprotSummaryHtml = '';
      if (upData && upData.status === 'loaded') {
        const hasUpRepeats = upData.repeats.length > 0;
        const repeatComments = upData.comments.filter(c => /repeat|finger|copies|tandem|ankyrin|wd|lrr|tpr/i.test(c.text));

        let repeatAlertHtml = '';
        if (hasUpRepeats || repeatComments.length > 0) {
          const explicitCnt = upData.repeats.filter(r => r.type === 'Repeat').length;
          const regionRepList = upData.repeats.filter(r => r.repeatKind === 'UniProt Repeat Region');
          const repDomCnt = upData.repeats.filter(r => r.type !== 'Repeat' && r.repeatKind !== 'UniProt Repeat Region').length;
          const summaryParts = [];
          if (explicitCnt > 0) summaryParts.push(`<strong>${explicitCnt} explicit UniProt Repeat${explicitCnt > 1 ? 's' : ''}</strong>`);
          if (regionRepList.length > 0) {
            summaryParts.push(`<strong>${regionRepList.length} Repeat Region${regionRepList.length > 1 ? 's' : ''}</strong> (${regionRepList.map(r => `${r.start}–${r.end}: "${escapeHtml(r.description)}"`).join('; ')})`);
          }
          if (repDomCnt > 0) summaryParts.push(`<strong>${repDomCnt} repeated Domain/Zinc-finger entries</strong>`);

          repeatAlertHtml = `
            <div class="uniprot-repeat-alert">
              <span style="font-size: 15px; line-height: 1;">&#9733;</span>
              <div style="flex: 1;">
                <div><strong>Repeats Noted in UniProt (${up.accession}):</strong> ${summaryParts.join(' + ') || 'Noted in entry comments'}</div>
                ${repeatComments.map(c => `<div style="margin-top: 3px; font-size: 11.5px; opacity: 0.92;"><em>[${c.type}]</em> ${c.text}</div>`).join('')}
              </div>
            </div>
          `;
        } else {
          repeatAlertHtml = `
            <div class="uniprot-none-alert">
              <span><strong>UniProt Repeat Status (${up.accession}):</strong> No explicit <code>Repeat</code> features or multi-copy domains annotated in UniProtKB.</span>
            </div>
          `;
        }

        // All interactive feature chips
        const allChips = [
          ...upData.repeats.map(f => ({ ...f, chipClass: 'is-repeat', badge: f.type === 'Repeat' ? 'REPEAT' : (f.repeatKind === 'UniProt Repeat Region' ? 'REPEAT REGION' : f.type.toUpperCase()) })),
          ...upData.domains.filter(d => !upData.repeats.includes(d)).map(f => ({ ...f, chipClass: f.type === 'Zinc finger' ? 'is-znf' : 'is-domain', badge: f.type.toUpperCase() })),
          ...upData.regions.map(f => ({ ...f, chipClass: 'is-idr', badge: f.type === 'Compositional bias' ? 'BIAS' : 'REGION' }))
        ].sort((a, b) => a.start - b.start);

        let chipsHtml = '';
        if (allChips.length > 0) {
          chipsHtml = `
            <div style="font-size: 11px; color: var(--text-muted); font-weight: 600;">Click any UniProt annotation to highlight on the Full Sequence:</div>
            <div class="uniprot-features-grid">
              ${allChips.map(f => `
                <div class="uniprot-feat-chip ${f.chipClass}" data-start="${f.start}" data-end="${f.end}" title="Click to jump to ${f.start}–${f.end} in Full Sequence">
                  <span style="font-size: 9px; font-weight: 700; opacity: 0.75;">${f.badge}</span>
                  <span>${f.description.replace(/;.*$/, '')}</span>
                  <span style="font-family: var(--font-mono); font-size: 10px; opacity: 0.8;">${f.start}–${f.end}</span>
                </div>
              `).join('')}
            </div>
          `;
        }

        uniprotSummaryHtml = `
          <div class="uniprot-panel">
            ${repeatAlertHtml}
            ${chipsHtml}
          </div>
        `;
      }

      card.innerHTML = `
        <div class="card-header">
          <span class="card-title">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18"></path><path d="M7 16l4-8 4 6 5-10"></path></svg>
            Sequence Overview: LLM Repeats, UniProt Domains/Repeats &amp; TOP-IDP Disorder
          </span>
          <div>${uniprotStatusBadge}</div>
        </div>
        <div class="card-body">
          <div class="track-container">
            <svg viewBox="0 0 ${width} ${height}" class="track-svg">
              <!-- Track Labels on Left -->
              <text x="${margin.left - 10}" y="${llmTrackY + 4}" font-size="10.5" font-weight="700" fill="var(--text-primary)" text-anchor="end">LLM Repeats</text>
              <text x="${margin.left - 10}" y="${upRepTrackY + 4}" font-size="10.5" font-weight="700" fill="#d97706" text-anchor="end">UniProt Repeats</text>
              <text x="${margin.left - 10}" y="${upDomTrackY + 4}" font-size="10.5" font-weight="600" fill="#6366f1" text-anchor="end">UniProt Domains</text>
              <text x="${margin.left - 10}" y="${disorderY + 12}" font-size="9.5" fill="var(--text-muted)" text-anchor="end">TOP-IDP +1.0</text>
              <text x="${margin.left - 10}" y="${zeroY + 3}" font-size="9.5" fill="var(--text-muted)" text-anchor="end">0.0</text>
              <text x="${margin.left - 10}" y="${disorderY + plotH - 2}" font-size="9.5" fill="var(--text-muted)" text-anchor="end">-0.8</text>

              <!-- Track Backbones -->
              <line x1="${margin.left}" y1="${llmTrackY}" x2="${margin.left + plotW}" y2="${llmTrackY}" stroke="var(--border-color)" stroke-width="5" stroke-linecap="round"></line>
              <line x1="${margin.left}" y1="${upRepTrackY}" x2="${margin.left + plotW}" y2="${upRepTrackY}" stroke="var(--border-subtle)" stroke-width="4" stroke-linecap="round"></line>
              <line x1="${margin.left}" y1="${upDomTrackY}" x2="${margin.left + plotW}" y2="${upDomTrackY}" stroke="var(--border-subtle)" stroke-width="4" stroke-linecap="round"></line>

              <!-- Track Blocks -->
              ${llmBlocksHtml}
              ${upRepeatBlocksHtml}
              ${upDomainBlocksHtml}

              <!-- Disorder Plot Area -->
              <rect x="${margin.left}" y="${disorderY}" width="${plotW}" height="${plotH}" fill="var(--bg-card)" stroke="var(--border-subtle)" stroke-width="1"></rect>
              <line x1="${margin.left}" y1="${thresholdY}" x2="${margin.left + plotW}" y2="${thresholdY}" stroke="rgba(139, 92, 246, 0.7)" stroke-dasharray="3,3" stroke-width="1.5"></line>
              <text x="${margin.left + 5}" y="${thresholdY - 3}" font-size="9" fill="rgba(139, 92, 246, 0.9)" font-weight="600">IDR Cutoff (+0.22)</text>
              <line x1="${margin.left}" y1="${zeroY}" x2="${margin.left + plotW}" y2="${zeroY}" stroke="var(--border-color)" stroke-width="1"></line>
              <path d="${pathD}" fill="rgba(139, 92, 246, 0.25)" stroke="var(--accent-purple)" stroke-width="1.5"></path>
              ${ticksHtml}
            </svg>

            <div class="track-legend">
              ${repeats.map((r, idx) => `
                <div class="track-legend-item">
                  <span class="legend-color-dot" style="background: var(--motif-${idx % 6});"></span>
                  <span>LLM Motif #${idx + 1} (ticks = conserved positions)</span>
                </div>
              `).join('')}
              <div class="track-legend-item">
                <span class="legend-color-dot" style="background: #f59e0b;"></span>
                <span>UniProt Repeat</span>
              </div>
              <div class="track-legend-item">
                <span class="legend-color-dot" style="background: #6366f1;"></span>
                <span>UniProt Domain</span>
              </div>
              <div class="track-legend-item">
                <span class="legend-color-dot" style="background: #0891b2;"></span>
                <span>UniProt Zinc Finger</span>
              </div>
              <div class="track-legend-item">
                <span class="legend-color-dot" style="background: rgba(139, 92, 246, 0.4);"></span>
                <span>UniProt Disordered / TOP-IDP &gt; 0.22</span>
              </div>
            </div>
          </div>
          ${uniprotSummaryHtml}
        </div>
      `;

      card.querySelectorAll('.track-block-group, .uniprot-feat-chip').forEach(el => {
        el.addEventListener('click', () => {
          const s = parseInt(el.getAttribute('data-start'), 10);
          const e = parseInt(el.getAttribute('data-end'), 10);
          if (s) scrollSequenceToRange(s, e);
        });
      });

      const retryBtn = document.getElementById('retryUniprotBtn');
      if (retryBtn && up.accession) {
        retryBtn.addEventListener('click', () => {
          delete state.uniprotApiCache[up.accession];
          fetchUniProtAnnotations(up.accession);
          renderTopologyAndUniprotSection(rec);
        });
      }
    }

    // Fetch AlphaFold structure PDB from EBI AlphaFold DB API
    async function fetchAlphaFoldPdb(accession) {
      if (!accession) return null;
      if (state.alphafoldCache[accession] && state.alphafoldCache[accession].status === 'loaded') {
        const activeRec = getCurrentDataset().data.find(r => r.seq_id === state.activeSeqId);
        if (activeRec && activeRec.uniprot?.accession === accession) {
          initAndStyleAlphaFoldViewer(activeRec);
        }
        return state.alphafoldCache[accession];
      }
      if (state.alphafoldCache[accession] && state.alphafoldCache[accession].status === 'loading') {
        return null;
      }

      state.alphafoldCache[accession] = { status: 'loading' };
      try {
        let pdbUrl = `https://alphafold.ebi.ac.uk/files/AF-${accession}-F1-model_v4.pdb`;
        try {
          const apiResp = await fetch(`https://alphafold.ebi.ac.uk/api/prediction/${accession}`);
          if (apiResp.ok) {
            const preds = await apiResp.json();
            if (Array.isArray(preds) && preds.length > 0 && preds[0].pdbUrl) {
              pdbUrl = preds[0].pdbUrl;
            }
          }
        } catch (_) {}

        const pdbResp = await fetch(pdbUrl);
        if (!pdbResp.ok) throw new Error(`AlphaFold PDB HTTP ${pdbResp.status}`);
        const pdbText = await pdbResp.text();

        state.alphafoldCache[accession] = {
          status: 'loaded',
          accession,
          pdbUrl,
          pdbText
        };

        const activeRec = getCurrentDataset().data.find(r => r.seq_id === state.activeSeqId);
        if (activeRec && activeRec.uniprot?.accession === accession) {
          initAndStyleAlphaFoldViewer(activeRec);
        }
        return state.alphafoldCache[accession];
      } catch (err) {
        state.alphafoldCache[accession] = {
          status: 'error',
          error: err.message
        };
        const statusEl = document.getElementById('afOverlayStatus');
        if (statusEl) {
          statusEl.textContent = `AlphaFold structure unavailable for ${accession} (${err.message})`;
        }
        return null;
      }
    }

    function renderAlphaFoldSection(rec) {
      const card = document.getElementById('alphafoldStructureCard');
      if (!card) return;
      const up = rec.uniprot || {};
      const repeats = rec.repeats || [];

      let zoomButtonsHtml = `
        <button class="af-zoom-btn" data-zoom="all">
          <span><strong>Full Protein</strong> (Reset View)</span>
          <span style="font-size: 10px; color: var(--text-muted);">1–${rec.seq_length || ''}</span>
        </button>
      `;

      repeats.forEach((rep, rIdx) => {
        const hex = MOTIF_HEX[rIdx % 6];
        const vInsts = (rep.verified_instances || []).filter(i => i.verified);
        const isIdr = rep.sequence_context === 'disordered_like' || rep.sequence_context === 'mixed';
        zoomButtonsHtml += `
          <button class="af-zoom-btn" data-zoom="motif" data-ridx="${rIdx}" style="border-left: 4px solid ${hex};">
            <span><strong>Motif #${rIdx + 1}</strong> (${vInsts.length} copies${isIdr ? ' · IDR' : ''})</span>
            <span style="font-size: 10px; font-family: var(--font-mono);">L=${rep.unit_length}</span>
          </button>
        `;
        vInsts.forEach((inst, iIdx) => {
          const copyHex = getMotifCopyShadeHex(rIdx, iIdx, vInsts.length);
          zoomButtonsHtml += `
            <button class="af-zoom-btn" data-zoom="copy" data-start="${inst.start}" data-end="${inst.end}" style="padding-left: 12px; font-size: 10.5px; border-left: 4px solid ${copyHex};">
              <span style="display: inline-flex; align-items: center; gap: 5px;">
                <span style="width: 9px; height: 9px; border-radius: 2px; background: ${copyHex}; display: inline-block; flex-shrink: 0;"></span>
                Copy ${iIdx + 1}: <code style="font-size: 10px;">${inst.subsequence.slice(0, 12)}${inst.subsequence.length > 12 ? '…' : ''}</code>
              </span>
              <span style="font-family: var(--font-mono); color: var(--text-muted);">${inst.start}–${inst.end}</span>
            </button>
          `;
        });
      });

      card.innerHTML = `
        <div class="card-header">
          <span class="card-title">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2L2 7l10 5 10-5-10-5z"></path><path d="M2 17l10 5 10-5"></path><path d="M2 12l10 5 10-5"></path></svg>
            3D AlphaFold Structure &amp; Repeat Conserved Side-Chain Viewer (${up.accession})
          </span>
          <div style="display: flex; align-items: center; gap: 8px;">
            <button id="afSpinBtn" class="btn btn-default" style="padding: 3px 9px; font-size: 11px;">${state.afSpinning ? 'Stop Spin' : 'Spin 3D'}</button>
            <a href="https://alphafold.ebi.ac.uk/entry/${up.accession}" target="_blank" rel="noopener" class="btn btn-default" style="padding: 3px 9px; font-size: 11px;">AlphaFold DB &#8599;</a>
          </div>
        </div>
        <div class="card-body">
          <div class="af-viewer-layout">
            <div class="af-canvas-wrap">
              <div id="afOverlayStatus" class="af-overlay-status">Loading AlphaFold 3D structure (${up.accession})... Drag to rotate · Scroll to zoom · Click residue to jump to sequence</div>
              <div id="afCanvasInner" class="af-canvas-inner"></div>
            </div>

            <div class="af-sidebar-controls">
              <div class="af-control-group">
                <div class="af-control-label">Conserved Side Chains in 3D</div>
                <select id="afSidechainSelect" style="font-size: 11.5px; padding: 5px 7px; border-radius: 6px; border: 1px solid var(--border-color); background: var(--bg-card); color: var(--text-primary);">
                  <option value="conserved_phys" ${state.afSidechainMode === 'conserved_phys' ? 'selected' : ''}>Conserved Side Chains (Physicochemical Color)</option>
                  <option value="conserved_motif" ${state.afSidechainMode === 'conserved_motif' ? 'selected' : ''}>Conserved Side Chains (Same Motif Color)</option>
                  <option value="all_repeat" ${state.afSidechainMode === 'all_repeat' ? 'selected' : ''}>All Repeat Side Chains</option>
                  <option value="none" ${state.afSidechainMode === 'none' ? 'selected' : ''}>Backbone Ribbon Only</option>
                </select>
              </div>

              <div class="af-control-group">
                <div class="af-control-label">3D Sequence / IDR Labels</div>
                <select id="afLabelSelect" style="font-size: 11.5px; padding: 5px 7px; border-radius: 6px; border: 1px solid var(--border-color); background: var(--bg-card); color: var(--text-primary);">
                  <option value="auto_idr" ${state.afLabelMode === 'auto_idr' ? 'selected' : ''}>Auto (Sequence on IDR Repeats + Copy Starts)</option>
                  <option value="all_conserved" ${state.afLabelMode === 'all_conserved' ? 'selected' : ''}>All Conserved Motif Residues</option>
                  <option value="copy_starts" ${state.afLabelMode === 'copy_starts' ? 'selected' : ''}>Repeat Copy Start/End Only</option>
                  <option value="none" ${state.afLabelMode === 'none' ? 'selected' : ''}>Hide 3D Labels</option>
                </select>
              </div>

              <div class="af-control-group">
                <div class="af-control-label">Non-Repeat Backbone</div>
                <select id="afBgSelect" style="font-size: 11.5px; padding: 5px 7px; border-radius: 6px; border: 1px solid var(--border-color); background: var(--bg-card); color: var(--text-primary);">
                  <option value="muted" ${state.afBgMode === 'muted' ? 'selected' : ''}>Translucent Slate (Highlight Repeats)</option>
                  <option value="plddt" ${state.afBgMode === 'plddt' ? 'selected' : ''}>AlphaFold pLDDT Confidence</option>
                </select>
              </div>

              <div class="af-control-group" style="margin-top: 2px;">
                <div class="af-control-label">Focus / Zoom to Repeat</div>
                <div class="af-zoom-list">
                  ${zoomButtonsHtml}
                </div>
              </div>

              <div style="font-size: 10.5px; color: var(--text-muted); line-height: 1.4; border-top: 1px solid var(--border-subtle); padding-top: 8px;">
                <strong>Side-Chain Chemistry Key:</strong><br>
                <span style="color:#3b82f6;font-weight:700;">&#9632;</span> Basic (+: K,R) &nbsp;
                <span style="color:#ef4444;font-weight:700;">&#9632;</span> Acidic (-: D,E)<br>
                <span style="color:#f59e0b;font-weight:700;">&#9632;</span> Hydrophobic (φ/ψ) &nbsp;
                <span style="color:#a855f7;font-weight:700;">&#9632;</span> Aromatic (Ω)<br>
                <span style="color:#10b981;font-weight:700;">&#9632;</span> Polar (o: S,T,N,Q) &nbsp;
                <span style="color:#ec4899;font-weight:700;">&#9632;</span> Proline (P)
              </div>
            </div>
          </div>
        </div>
      `;

      document.getElementById('afSidechainSelect')?.addEventListener('change', (e) => {
        state.afSidechainMode = e.target.value;
        applyAlphaFoldStyles(rec);
      });

      document.getElementById('afLabelSelect')?.addEventListener('change', (e) => {
        state.afLabelMode = e.target.value;
        applyAlphaFoldStyles(rec);
      });

      document.getElementById('afBgSelect')?.addEventListener('change', (e) => {
        state.afBgMode = e.target.value;
        applyAlphaFoldStyles(rec);
      });

      document.getElementById('afSpinBtn')?.addEventListener('click', (e) => {
        state.afSpinning = !state.afSpinning;
        e.target.textContent = state.afSpinning ? 'Stop Spin' : 'Spin 3D';
        if (state.afViewer) {
          state.afViewer.spin(state.afSpinning ? 'y' : false);
        }
      });

      card.querySelectorAll('.af-zoom-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          if (!state.afViewer) return;
          const zType = btn.getAttribute('data-zoom');
          if (zType === 'all') {
            state.afViewer.zoomTo();
          } else if (zType === 'motif') {
            const rIdx = parseInt(btn.getAttribute('data-ridx'), 10);
            const rep = repeats[rIdx];
            const resis = [];
            (rep?.verified_instances || []).forEach(inst => {
              if (inst.verified) {
                for (let p = inst.start; p <= inst.end; p++) resis.push(p);
              }
            });
            if (resis.length > 0) state.afViewer.zoomTo({ resi: resis });
          } else if (zType === 'copy') {
            const s = parseInt(btn.getAttribute('data-start'), 10);
            const e = parseInt(btn.getAttribute('data-end'), 10);
            const resis = [];
            for (let p = s; p <= e; p++) resis.push(p);
            if (resis.length > 0) state.afViewer.zoomTo({ resi: resis });
            scrollSequenceToRange(s, e);
          }
          state.afViewer.render();
        });
      });
    }

    function initAndStyleAlphaFoldViewer(rec) {
      const container = document.getElementById('afCanvasInner');
      const statusEl = document.getElementById('afOverlayStatus');
      if (!container) return;

      const up = rec.uniprot || {};
      const afEntry = state.alphafoldCache[up.accession];
      if (!afEntry || afEntry.status !== 'loaded') return;

      if (typeof $3Dmol === 'undefined') {
        if (statusEl) statusEl.textContent = '3Dmol.js library not loaded (check internet connection).';
        return;
      }

      container.innerHTML = '';
      const viewer = $3Dmol.createViewer(container, {
        backgroundColor: '#ffffff',
        antialias: true
      });
      state.afViewer = viewer;

      viewer.addModel(afEntry.pdbText, 'pdb');

      // Click on any 3D residue to jump to Full Sequence Explorer
      viewer.setClickable({}, true, (atom) => {
        if (atom && atom.resi) {
          scrollSequenceToRange(atom.resi, atom.resi);
          showToast(`Selected 3D Residue: ${atom.resn} ${atom.resi}`);
        }
      });

      applyAlphaFoldStyles(rec);
      viewer.zoomTo();
      viewer.render();
      if (state.afSpinning) {
        viewer.spin('y');
      }

      if (statusEl) {
        statusEl.textContent = `AlphaFold ${up.accession} · Drag to rotate · Scroll to zoom · Click residue to locate in sequence`;
      }
    }

    function applyAlphaFoldStyles(rec) {
      const viewer = state.afViewer;
      if (!viewer) return;

      const seq = state.sequences[rec.seq_id] || '';
      const repeats = rec.repeats || [];

      viewer.removeAllLabels();

      // 1. Base non-repeat protein backbone style
      if (state.afBgMode === 'plddt') {
        viewer.setStyle({}, {
          cartoon: {
            opacity: 0.45,
            colorfunc: (atom) => {
              const b = atom.b || 0;
              if (b >= 90) return '#1d4ed8';
              if (b >= 70) return '#38bdf8';
              if (b >= 50) return '#facc15';
              return '#f97316';
            }
          }
        });
      } else {
        viewer.setStyle({}, {
          cartoon: { color: '#cbd5e1', opacity: 0.55 }
        });
      }

      // 2. Color each repeat motif & conserved/physicochemically conserved side chains
      repeats.forEach((rep, rIdx) => {
        const tokens = rep._tokens || parseConsensusTokens(rep.consensus);
        const isIdrMotif = rep.sequence_context === 'disordered_like' || rep.sequence_context === 'mixed';
        const vInstances = (rep.verified_instances || []).filter(i => i.verified);

        vInstances.forEach((inst, iIdx) => {
          const copyHex = getMotifCopyShadeHex(rIdx, iIdx, vInstances.length);
          const spanResis = [];
          for (let p = inst.start; p <= inst.end; p++) spanResis.push(p);

          // Highlight repeat backbone ribbon/tube with progressive light->dark shade per copy
          viewer.setStyle({ resi: spanResis }, {
            cartoon: {
              color: copyHex,
              opacity: 1.0,
              thickness: isIdrMotif ? 0.45 : 0.32
            }
          });

          const sub = inst.subsequence || seq.slice(inst.start - 1, inst.end);
          const al = inst._alignment || alignInstanceToConsensus(sub, tokens);

          // Render side chains & labels per residue
          for (let k = 0; k < sub.length; k++) {
            const resPos = inst.start + k;
            const aa = sub[k];
            const aInfo = al[k] || { conserved: false, raw: 'x', type: 'x' };
            const isConserved = Boolean(aInfo.conserved);

            // Side-chain rendering
            let showSidechain = false;
            let scColor = copyHex;

            if (state.afSidechainMode === 'conserved_phys' && isConserved) {
              showSidechain = true;
              scColor = getChemHex(aa);
            } else if (state.afSidechainMode === 'conserved_motif' && isConserved) {
              showSidechain = true;
              scColor = copyHex;
            } else if (state.afSidechainMode === 'all_repeat') {
              showSidechain = true;
              scColor = isConserved ? getChemHex(aa) : copyHex;
            }

            if (showSidechain) {
              viewer.addStyle({ resi: resPos }, {
                stick: { radius: isConserved ? 0.24 : 0.14, color: scColor },
                sphere: { scale: isConserved ? 0.28 : 0.16, color: scColor }
              });
            }

            // 3D sequence / residue labels (especially helpful in disordered stretches)
            if (state.afLabelMode === 'all_conserved' && isConserved) {
              viewer.addLabel(`${aa}${resPos}`, {
                fontSize: 10,
                fontColor: '#ffffff',
                backgroundColor: scColor,
                backgroundOpacity: 0.88,
                borderThickness: 1,
                borderColor: '#ffffff',
                inFront: true
              }, { resi: resPos, atom: 'CA' });
            } else if (state.afLabelMode === 'auto_idr') {
              if (isIdrMotif && isConserved) {
                // In disordered stretches, show each conserved residue's sequence letter + position
                viewer.addLabel(`${aa}${resPos}`, {
                  fontSize: 10.5,
                  fontColor: '#ffffff',
                  backgroundColor: scColor,
                  backgroundOpacity: 0.9,
                  inFront: true
                }, { resi: resPos, atom: 'CA' });
              } else if (!isIdrMotif && k === 0) {
                // For structured repeats, label the start of each copy with copy number & coordinates
                viewer.addLabel(`M${rIdx + 1}.${iIdx + 1} (${inst.start}-${inst.end})`, {
                  fontSize: 10.5,
                  fontColor: '#ffffff',
                  backgroundColor: copyHex,
                  backgroundOpacity: 0.9,
                  inFront: true
                }, { resi: resPos, atom: 'CA' });
              }
            } else if (state.afLabelMode === 'copy_starts' && k === 0) {
              viewer.addLabel(`M${rIdx + 1}.${iIdx + 1}: ${inst.subsequence.slice(0, 8)}${inst.subsequence.length > 8 ? '…' : ''} (${inst.start}-${inst.end})`, {
                fontSize: 10.5,
                fontColor: '#ffffff',
                backgroundColor: copyHex,
                backgroundOpacity: 0.9,
                inFront: true
              }, { resi: resPos, atom: 'CA' });
            }
          }
        });
      });

      viewer.render();
    }

    // Render Formatted Multi-line Sequence with Conserved & Physicochemically Conserved Position Coloring
    function renderFormattedSequence(seq, repeats) {
      const width = state.seqWrapWidth || 60;
      const resMap = new Array(seq.length + 1).fill(null);

      repeats.forEach((rep, rIdx) => {
        const tokens = rep._tokens || parseConsensusTokens(rep.consensus);
        const vInstances = rep.verified_instances || [];
        vInstances.forEach((inst, iIdx) => {
          if (inst.verified && inst.start && inst.end) {
            const al = inst._alignment || alignInstanceToConsensus(inst.subsequence || '', tokens);
            for (let p = inst.start; p <= inst.end; p++) {
              const offset = p - inst.start;
              const alignInfo = al[offset] || { conserved: false, type: 'x', raw: 'x' };
              resMap[p] = {
                motifIndex: rIdx,
                instanceIndex: iIdx,
                consensus: rep.consensus,
                start: inst.start,
                end: inst.end,
                conserved: alignInfo.conserved,
                posConserved: alignInfo.posConserved,
                tokenType: alignInfo.type,
                tokenRaw: alignInfo.raw
              };
            }
          }
        });
      });

      let html = '';
      for (let i = 0; i < seq.length; i += width) {
        const lineNum = i + 1;
        const lineSeq = seq.slice(i, i + width);
        let lineChars = '';

        for (let j = 0; j < lineSeq.length; j += 10) {
          const block = lineSeq.slice(j, j + 10);
          let blockHtml = '';

          for (let k = 0; k < block.length; k++) {
            const pos = i + j + k + 1;
            const aa = block[k];
            const match = resMap[pos];

            let classes = [];
            let title = `Pos ${pos}: ${aa}`;

            if (match) {
              const mIdx = match.motifIndex % 6;
              const statusDesc = match.conserved
                ? `Conserved/Physicochemically Conserved (${match.tokenRaw})`
                : `Spacer position (${match.tokenRaw})`;
              title += ` | Motif #${match.motifIndex + 1} (Copy ${match.instanceIndex + 1}, ${match.start}–${match.end}) | Token: ${statusDesc}`;

              if (state.seqColorMode === 'conserved_same') {
                // Default: color each amino acid of the motif that's a conserved or physicochemically conserved position in the same motif color
                if (match.conserved) {
                  classes.push(`res-conserved-m${mIdx}`);
                } else {
                  classes.push(`res-span-m${mIdx}`);
                }
              } else if (state.seqColorMode === 'conserved_split') {
                if (match.conserved) {
                  if (match.tokenType === 'phys') {
                    classes.push(`res-phys-m${mIdx}`);
                  } else {
                    classes.push(`res-conserved-m${mIdx}`);
                  }
                } else {
                  classes.push(`res-span-m${mIdx}`);
                }
              } else if (state.seqColorMode === 'full_span') {
                classes.push(`res-conserved-m${mIdx}`);
              } else if (state.seqColorMode === 'chemistry') {
                classes.push(`res-span-m${mIdx}`);
                classes.push(getChemClass(aa));
              }
            } else if (state.seqColorMode === 'chemistry') {
              classes.push(getChemClass(aa));
            }

            const classStr = classes.length > 0 ? `class="${classes.join(' ')}"` : '';
            blockHtml += `<span id="res-${pos}" ${classStr} title="${title}">${aa}</span>`;
          }

          lineChars += `<span class="seq-block">${blockHtml}</span>`;
        }

        html += `
          <div class="seq-line">
            <span class="seq-num">${lineNum}</span>
            <span class="seq-chars">${lineChars}</span>
          </div>
        `;
      }
      return html;
    }

    function renderRepeatMotifCard(rep, idx, rec) {
      const mIdx = idx % 6;
      const themeClass = `motif-theme-${mIdx}`;
      const tokens = rep._tokens || parseConsensusTokens(rep.consensus);
      const instances = rep.verified_instances || [];
      const numCopies = instances.length || (rep.instances || []).length;
      const allVerified = rep.all_verified !== false;

      // Render consensus with conserved tokens highlighted in the motif color
      let styledConsensus = '';
      for (const tok of tokens) {
        if (tok.conserved) {
          styledConsensus += `<span class="res-conserved-m${mIdx}" style="padding: 0 2px; margin: 0 0.5px;">${tok.raw}</span>`;
        } else {
          styledConsensus += `<span style="color: var(--text-muted);">${tok.raw}</span>`;
        }
      }

      let tableRows = '';
      instances.forEach((inst, iIdx) => {
        const isOk = inst.verified;
        const statusBadge = isOk 
          ? `<span class="status-badge-ok">&check; ${inst.status || 'verified'}</span>`
          : `<span class="status-badge-err">&times; ${inst.status || 'FAILED'}</span>`;
        
        const coords = inst.start ? `${inst.start} &ndash; ${inst.end}` : 'N/A';
        const len = inst.length || inst.subsequence?.length || '?';
        const linker = inst.linker_from_prev !== undefined ? `${inst.linker_from_prev} aa gap` : '&mdash;';

        const sub = inst.subsequence || '';
        const al = inst._alignment || alignInstanceToConsensus(sub, tokens);
        let coloredSub = '';
        for (let k = 0; k < sub.length; k++) {
          const c = sub[k];
          const aInfo = al[k];
          if (aInfo && aInfo.conserved) {
            coloredSub += `<span class="res-conserved-m${mIdx}" title="Token: ${aInfo.raw} (Conserved)">${c}</span>`;
          } else {
            coloredSub += `<span style="color: var(--text-muted);" title="Spacer (${aInfo ? aInfo.raw : 'x'})">${c}</span>`;
          }
        }

        tableRows += `
          <tr style="cursor: pointer;" onclick="scrollSequenceToRange(${inst.start || 0}, ${inst.end || 0})">
            <td style="font-weight: 600; color: var(--text-muted);">${iIdx + 1}</td>
            <td style="font-family: var(--font-mono); color: var(--primary); font-weight: 600;">${coords}</td>
            <td>${len} aa</td>
            <td style="color: var(--text-muted); font-size: 11px;">${linker}</td>
            <td>${statusBadge}</td>
            <td class="inst-seq-cell">${coloredSub}</td>
          </tr>
        `;
      });

      return `
        <div class="repeat-entry-card">
          <div class="repeat-entry-header ${themeClass}">
            <div class="motif-title-wrap">
              <span class="motif-name-badge">Motif #${idx + 1}</span>
              <span class="consensus-chip" title="Click to copy consensus" onclick="navigator.clipboard.writeText('${rep.consensus}'); showToast('Consensus copied!');">
                <code>${styledConsensus}</code>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
              </span>
            </div>

            <div class="repeat-attrs-row">
              <span class="attr-badge">Unit: ${rep.unit_length} aa</span>
              <span class="attr-badge" style="text-transform: capitalize;">${rep.spacing || 'tandem'}</span>
              <span class="attr-badge" style="text-transform: capitalize;">${rep.sequence_context || 'disordered_like'}</span>
              <span class="attr-badge">Confidence: ${rep.confidence || 'high'}</span>
              <span class="attr-badge">${numCopies} copies</span>
              <span class="attr-badge" style="color: ${allVerified ? 'var(--success)' : 'var(--danger)'};">
                ${allVerified ? '&check; Exact Matched' : '&times; Mismatch'}
              </span>
            </div>
          </div>

          <div class="repeat-body-content">
            ${rep.rationale ? `
              <div class="rationale-quote-box">
                <div class="rationale-title">LLM Analyst Rationale</div>
                ${rep.rationale}
              </div>
            ` : ''}

            <div class="instance-table-wrap">
              <table class="instance-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Coordinates (Click to Scroll)</th>
                    <th>Length</th>
                    <th>Linker</th>
                    <th>Status</th>
                    <th>Subsequence (${numCopies}) — Conserved Positions Highlighted</th>
                  </tr>
                </thead>
                <tbody>
                  ${tableRows}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    }

    function exportCuratedJson() {
      const ds = getCurrentDataset();
      const enriched = ds.data.map(rec => {
        const cur = getProteinCuration(rec.seq_id);
        return {
          ...rec,
          curation: {
            status: cur.status || 'pending',
            is_slim: Boolean(cur.isSlim || cur.status === 'slim'),
            novelty: cur.novelty || null,
            extend_known: Boolean(cur.extendKnown),
            missed_structural: Boolean(cur.missedStructural),
            tandem_terminal_repeat: Boolean(cur.tandemTerminal),
            internal_tandem_disorder: Boolean(cur.internalTandemDisorder),
            llm_missed_repeat: Boolean(cur.llmMissedRepeat),
            notes: getCombinedProteinNotes(cur),
            note_history: cur.noteHistory || [],
            reviewed_at: cur.updatedAt || null
          }
        };
      });

      const jsonStr = JSON.stringify(enriched, null, 2);
      const blob = new Blob([jsonStr], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${ds.id}_curated_repeats.json`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Curated JSON exported!');
    }

    function exportRepeatsTidyTsv() {
      // One row per repeat copy (tidy format), for downstream parsing / clustering.
      const ds = getCurrentDataset();
      const clean = v => String(v === undefined || v === null ? '' : v).replace(/[\t\n\r]+/g, ' ');
      const header = [
        'dataset_id', 'seq_id', 'accession', 'gene_name', 'entry_name', 'description', 'protein_length',
        'family_idx', 'family_id', 'consensus', 'unit_length', 'unit_length_min', 'unit_length_max',
        'spacing', 'sequence_context', 'confidence', 'family_n_copies', 'family_n_located',
        'copy_idx', 'start', 'end', 'copy_length', 'linker_from_prev', 'located', 'locate_status',
        'repeat_seq', 'flank_n10', 'flank_c10',
        'review_status', 'review_is_slim', 'review_novelty'
      ];
      const rows = [header];
      const keys = (typeof EMBEDDED_BUNDLE !== 'undefined' && EMBEDDED_BUNDLE.uniprot_keys) || {};
      let nRows = 0;

      for (const rec of ds.data) {
        const repeats = rec.repeats || [];
        if (!repeats.length) continue;
        const up = rec.uniprot || keys[rec.seq_id] || {};
        const seq = (state.sequences && state.sequences[rec.seq_id]) || '';
        const cur = getProteinCuration(rec.seq_id);
        const plen = rec.seq_length || up.length || seq.length || '';

        repeats.forEach((rep, rIdx) => {
          const nums = String(rep.unit_length === undefined || rep.unit_length === null ? '' : rep.unit_length).match(/\d+/g) || [];
          const uMin = nums.length ? Math.min(...nums.map(Number)) : '';
          const uMax = nums.length ? Math.max(...nums.map(Number)) : '';
          let copies;
          if (Array.isArray(rep.verified_instances) && rep.verified_instances.length) {
            copies = rep.verified_instances.map(v => ({
              seq: v.subsequence || '', start: v.start, end: v.end, length: v.length,
              linker: v.linker_from_prev, located: v.verified === true ? 'true' : (v.verified === false ? 'false' : ''),
              status: v.status || ''
            }));
          } else {
            copies = (rep.instances || []).map(s => ({ seq: typeof s === 'string' ? s : (s.subsequence || ''), located: '', status: 'not_checked' }));
          }
          const nLocated = copies.filter(c => c.located === 'true').length;

          copies.forEach((c, cIdx) => {
            const hasPos = Number.isFinite(c.start) && Number.isFinite(c.end);
            const fn = hasPos && seq ? seq.slice(Math.max(0, c.start - 11), c.start - 1) : '';
            const fc = hasPos && seq ? seq.slice(c.end, c.end + 10) : '';
            rows.push([
              ds.id, rec.seq_id, up.accession, up.gene_name, up.entry_name, up.description, plen,
              rIdx + 1, `${rec.seq_id}_F${rIdx + 1}`, rep.consensus, rep.unit_length, uMin, uMax,
              rep.spacing, rep.sequence_context, rep.confidence, copies.length, nLocated,
              cIdx + 1, hasPos ? c.start : '', hasPos ? c.end : '',
              c.length || (hasPos ? c.end - c.start + 1 : c.seq.length),
              c.linker === undefined ? '' : c.linker, c.located, c.status,
              c.seq, fn, fc,
              cur.status || 'pending', Boolean(cur.isSlim || cur.status === 'slim'), cur.novelty || ''
            ].map(clean));
            nRows++;
          });
        });
      }

      const tsvContent = rows.map(r => r.join('\t')).join('\n') + '\n';
      const blob = new Blob([tsvContent], { type: 'text/tab-separated-values' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${ds.id}_repeats_tidy.tsv`;
      a.click();
      URL.revokeObjectURL(url);
      showToast(`Exported ${nRows} repeat copies (tidy TSV)`);
    }

    function exportTsvSummary() {
      const ds = getCurrentDataset();
      const rows = [
        ['seq_id', 'gene_name', 'accession', 'length', 'has_repeat', 'repeat_idx', 'consensus', 'unit_length', 'spacing', 'context', 'confidence', 'num_instances', 'all_verified', 'review_status', 'review_notes']
      ];

      for (const rec of ds.data) {
        const up = rec.uniprot || {};
        const cur = getProteinCuration(rec.seq_id);
        const repeats = rec.repeats || [];

        if (repeats.length === 0) {
          rows.push([
            rec.seq_id,
            up.gene_name || '',
            up.accession || '',
            rec.seq_length || '',
            'false',
            '',
            '',
            '',
            '',
            '',
            '',
            '0',
            '',
            cur.status || 'pending',
            getCombinedProteinNotes(cur).replace(/[\t\n\r]/g, ' ')
          ]);
        } else {
          repeats.forEach((rep, rIdx) => {
            rows.push([
              rec.seq_id,
              up.gene_name || '',
              up.accession || '',
              rec.seq_length || '',
              'true',
              rIdx + 1,
              rep.consensus || '',
              rep.unit_length || '',
              rep.spacing || '',
              rep.sequence_context || '',
              rep.confidence || '',
              (rep.verified_instances || rep.instances || []).length,
              rep.all_verified !== false ? 'true' : 'false',
              cur.status || 'pending',
              getCombinedProteinNotes(cur).replace(/[\t\n\r]/g, ' ')
            ]);
          });
        }
      }

      const tsvContent = rows.map(r => r.join('\t')).join('\n');
      const blob = new Blob([tsvContent], { type: 'text/tab-separated-values' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${ds.id}_summary.tsv`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('TSV Summary exported!');
    }

    function setupEventListeners() {
      const dsSelect = document.getElementById('datasetSelect');
      dsSelect.innerHTML = state.datasets.map(d => `<option value="${d.id}">${d.label}</option>`).join('');
      dsSelect.value = state.currentDatasetId;

      dsSelect.addEventListener('change', (e) => {
        state.currentDatasetId = e.target.value;
        state.activeSeqId = null;
        renderMetrics();
        renderProteinList();
        renderActiveDetail();
      });

      const searchInput = document.getElementById('searchInput');
      const clearSearchBtn = document.getElementById('clearSearchBtn');

      searchInput.addEventListener('input', (e) => {
        state.searchQuery = e.target.value;
        clearSearchBtn.style.display = state.searchQuery ? 'block' : 'none';
        renderProteinList({ allowSwitchActive: true });
      });

      clearSearchBtn.addEventListener('click', () => {
        searchInput.value = '';
        state.searchQuery = '';
        clearSearchBtn.style.display = 'none';
        renderProteinList({ allowSwitchActive: true });
      });

      document.querySelectorAll('.filter-pill[data-filter]').forEach(pill => {
        pill.addEventListener('click', () => {
          const filterType = pill.getAttribute('data-filter');
          const val = pill.getAttribute('data-val');

          if (filterType === 'context' && state.filters.context === val) {
            pill.classList.remove('active');
            state.filters.context = 'all';
          } else {
            document.querySelectorAll(`.filter-pill[data-filter="${filterType}"]`).forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            state.filters[filterType] = val;
          }
          renderProteinList({ allowSwitchActive: true });
        });
      });

      const hideKnownPill = document.getElementById('hideKnownPill');
      if (hideKnownPill) {
        hideKnownPill.addEventListener('click', () => {
          state.filters.hideKnown = !state.filters.hideKnown;
          hideKnownPill.classList.toggle('active', state.filters.hideKnown);
          renderProteinList({ allowSwitchActive: true });
        });
      }

      const noFlagsPill = document.getElementById('noFlagsPill');
      if (noFlagsPill) {
        noFlagsPill.addEventListener('click', () => {
          state.filters.noFlags = !state.filters.noFlags;
          noFlagsPill.classList.toggle('active', state.filters.noFlags);
          renderProteinList({ allowSwitchActive: true });
        });
      }

      document.getElementById('curationFilterSelect').addEventListener('change', (e) => {
        state.filters.curation = e.target.value;
        renderProteinList({ allowSwitchActive: true });
      });

      document.getElementById('sortSelect').addEventListener('change', (e) => {
        state.sort = e.target.value;
        renderProteinList();
      });

      document.getElementById('exportCuratedBtn').addEventListener('click', exportCuratedJson);
      document.getElementById('exportTsvBtn').addEventListener('click', exportTsvSummary);
      document.getElementById('exportTidyTsvBtn').addEventListener('click', exportRepeatsTidyTsv);

      const themeBtn = document.getElementById('themeToggleBtn');
      themeBtn.addEventListener('click', () => {
        const isDark = document.body.getAttribute('data-theme') === 'dark';
        if (isDark) {
          document.body.removeAttribute('data-theme');
          localStorage.setItem('repeat_reviewer_theme', 'light');
        } else {
          document.body.setAttribute('data-theme', 'dark');
          localStorage.setItem('repeat_reviewer_theme', 'dark');
        }
      });

      if (localStorage.getItem('repeat_reviewer_theme') === 'dark') {
        document.body.setAttribute('data-theme', 'dark');
      }

      const helpModal = document.getElementById('helpModal');
      document.getElementById('helpBtn').addEventListener('click', () => helpModal.classList.add('open'));
      document.getElementById('closeHelpModal').addEventListener('click', () => helpModal.classList.remove('open'));
      document.getElementById('closeHelpModalBtn').addEventListener('click', () => helpModal.classList.remove('open'));

      const uploadModal = document.getElementById('uploadModal');
      const fileInput = document.getElementById('fileInput');
      const dropzone = document.getElementById('dropzoneBox');

      document.getElementById('uploadBtn').addEventListener('click', () => uploadModal.classList.add('open'));
      document.getElementById('closeUploadModal').addEventListener('click', () => uploadModal.classList.remove('open'));
      document.getElementById('cancelUploadBtn').addEventListener('click', () => uploadModal.classList.remove('open'));

      dropzone.addEventListener('click', () => fileInput.click());
      dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
      dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
      dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
          handleFileUpload(e.dataTransfer.files[0]);
        }
      });

      fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
          handleFileUpload(e.target.files[0]);
        }
      });

      const pasteModal = document.getElementById('pasteModal');
      document.getElementById('pasteJsonBtn').addEventListener('click', () => pasteModal.classList.add('open'));
      document.getElementById('closePasteModal').addEventListener('click', () => pasteModal.classList.remove('open'));
      document.getElementById('cancelPasteBtn').addEventListener('click', () => pasteModal.classList.remove('open'));
      document.getElementById('confirmPasteBtn').addEventListener('click', () => {
        const raw = document.getElementById('pasteTextarea').value.trim();
        if (!raw) return;
        try {
          let parsed;
          if (raw.startsWith('[')) {
            parsed = JSON.parse(raw);
          } else {
            parsed = raw.split(/\r?\n/).filter(l => l.trim()).map(l => JSON.parse(l));
          }
          addNewDataset('Pasted JSON (' + new Date().toLocaleTimeString() + ')', parsed);
          pasteModal.classList.remove('open');
          document.getElementById('pasteTextarea').value = '';
          showToast('Pasted JSON loaded!');
        } catch (err) {
          alert('Invalid JSON format: ' + err.message);
        }
      });

      window.addEventListener('keydown', (e) => {
        const activeTag = document.activeElement ? document.activeElement.tagName : '';
        if (['INPUT', 'TEXTAREA', 'SELECT'].includes(activeTag) || document.activeElement?.isContentEditable) return;

        const filtered = getFilteredRecords({ keepActive: true });
        const curIdx = filtered.findIndex(r => r.seq_id === state.activeSeqId);

        if (e.key === 'j' || e.key === 'ArrowDown') {
          e.preventDefault();
          if (curIdx < filtered.length - 1) {
            state.activeSeqId = filtered[curIdx + 1].seq_id;
            renderProteinList();
            renderActiveDetail();
          }
        } else if (e.key === 'k' || e.key === 'ArrowUp') {
          e.preventDefault();
          if (curIdx > 0) {
            state.activeSeqId = filtered[curIdx - 1].seq_id;
            renderProteinList();
            renderActiveDetail();
          }
        } else if (e.key === 's' || e.key === 'S') {
          if (state.activeSeqId) {
            setProteinCuration(state.activeSeqId, { status: 'starred' });
            showToast('Marked as STARRED ★');
          }
        } else if (e.key === 'm' || e.key === 'M') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextSlim = !(cur.isSlim || cur.status === 'slim');
            setProteinCuration(state.activeSeqId, { isSlim: nextSlim });
            showToast(nextSlim ? 'Flagged as SLiM ◆' : 'Removed SLiM flag');
          }
        } else if (e.key === 'n' || e.key === 'N') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextNovelty = cur.novelty === 'novel' ? null : 'novel';
            setProteinCuration(state.activeSeqId, { novelty: nextNovelty });
            showToast(nextNovelty ? 'Marked as NOVEL ✦' : 'Cleared Novel flag');
          }
        } else if (e.key === 'e' || e.key === 'E') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextExtend = !cur.extendKnown;
            setProteinCuration(state.activeSeqId, { extendKnown: nextExtend });
            showToast(nextExtend ? 'Flagged: Extend Known Repeat ↔' : 'Cleared Extend Known Repeat flag');
          }
        } else if (e.key === 'x' || e.key === 'X') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextMissed = !cur.missedStructural;
            setProteinCuration(state.activeSeqId, { missedStructural: nextMissed });
            showToast(nextMissed ? 'Flagged: Missed Structural Repeat ⚠' : 'Cleared Missed Structural Repeat flag');
          }
        } else if (e.key === 't' || e.key === 'T') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextTandemTerminal = !cur.tandemTerminal;
            setProteinCuration(state.activeSeqId, { tandemTerminal: nextTandemTerminal });
            showToast(nextTandemTerminal ? 'Flagged: Tandem Terminal Repeat ⇥' : 'Cleared Tandem Terminal Repeat flag');
          }
        } else if (e.key === 'i' || e.key === 'I') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextInternalTandemDisorder = !cur.internalTandemDisorder;
            setProteinCuration(state.activeSeqId, { internalTandemDisorder: nextInternalTandemDisorder });
            showToast(nextInternalTandemDisorder ? 'Flagged: Internal Tandem Disorder ∿' : 'Cleared Internal Tandem Disorder flag');
          }
        } else if (e.key === 'l' || e.key === 'L') {
          if (state.activeSeqId) {
            const cur = getProteinCuration(state.activeSeqId);
            const nextLlmMissed = !cur.llmMissedRepeat;
            setProteinCuration(state.activeSeqId, { llmMissedRepeat: nextLlmMissed });
            showToast(nextLlmMissed ? 'Flagged: LLM Missed Repeat ⚠' : 'Cleared LLM Missed Repeat flag');
          }
        } else if (e.key === 'a' || e.key === 'A') {
          if (state.activeSeqId) {
            setProteinCuration(state.activeSeqId, { status: 'approved' });
            showToast('Marked as APPROVED');
          }
        } else if (e.key === 'f' || e.key === 'F') {
          if (state.activeSeqId) {
            setProteinCuration(state.activeSeqId, { status: 'flagged' });
            showToast('Marked as FLAGGED');
          }
        } else if (e.key === 'r' || e.key === 'R') {
          if (state.activeSeqId) {
            setProteinCuration(state.activeSeqId, { status: 'rejected' });
            showToast('Marked as REJECTED');
          }
        } else if (e.key === '?') {
          helpModal.classList.toggle('open');
        } else if (e.key === 'Escape') {
          document.querySelectorAll('.modal-overlay').forEach(m => m.classList.remove('open'));
        }
      });
    }

    function handleFileUpload(file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const content = e.target.result.trim();
          let data;
          if (content.startsWith('[')) {
            data = JSON.parse(content);
          } else {
            data = content.split(/\r?\n/).filter(l => l.trim()).map(l => JSON.parse(l));
          }
          addNewDataset(file.name, data);
          document.getElementById('uploadModal').classList.remove('open');
          showToast(`Loaded ${file.name} (${data.length} records)`);
        } catch (err) {
          alert('Could not parse JSON file: ' + err.message);
        }
      };
      reader.readAsText(file);
    }

    function addNewDataset(name, records) {
      const newId = 'user_ds_' + Date.now();
      verifyRawRecords(records);
      state.datasets.push({
        id: newId,
        label: name,
        data: records
      });
      state.currentDatasetId = newId;
      state.activeSeqId = null;

      const dsSelect = document.getElementById('datasetSelect');
      dsSelect.innerHTML = state.datasets.map(d => `<option value="${d.id}">${d.label}</option>`).join('');
      dsSelect.value = newId;

      renderMetrics();
      renderProteinList();
      renderActiveDetail();
    }

    window.addEventListener('DOMContentLoaded', () => {
      setupEventListeners();
      renderMetrics();
      renderProteinList();
      renderActiveDetail();
    });
  </script>
</body>
</html>
'''

def main():
    bundle = load_data_bundle()
    bundle_json_str = json.dumps(bundle)
    html_content = HTML_TEMPLATE.replace("__BUNDLE_JSON__", bundle_json_str)
    out_path = "index.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Web application generated at {out_path} ({len(html_content)} bytes)")


if __name__ == "__main__":
    main()
