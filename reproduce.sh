#!/usr/bin/env bash
# Regenerate every table, figure and quoted number of the paper from the stored outputs (no API calls).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p figures paper/gen
python paper_tables.py > /dev/null
python plot_override.py > /dev/null
python plot_figures.py > /dev/null
python item_comparisons.py . > item_comparisons.md
python correlations.py > /dev/null
python cua_analysis.py > /dev/null
python phase1_summary.py > /dev/null
python author_compare.py > author_compare.md
python hidden_rule_summary.py > /dev/null
python claim_check.py > /dev/null
python verify_first.py > /dev/null
echo "Done: see paper/gen/, figures/ and the *.md files."
