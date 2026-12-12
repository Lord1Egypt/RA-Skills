---
name: phylogeny-tree-plotter
description: Plot an existing phylogenetic tree from Newick into publication-ready PDF and PNG files, with optional rooting, support labels, and branch-length scale bar. Use when the user asks to draw, format, or export an existing tree; this skill does not infer a tree from sequence data.
---

# Phylogeny Tree Plotter

Use this skill to visualize an existing Newick tree (`.tre`, `.tree`, `.nwk`). It creates a clean rectangular phylogram with readable tip labels, optional support values, and a scale bar. The bundled script uses Biopython and Matplotlib.

## Workflow

1. Locate the requested tree file and inspect its format, tip names, branch lengths, and support values. Do not assume a tree-building method or alter topology.
2. Ask the user for an outgroup only if rooting is requested and no outgroup was specified. If supplied, require an exact match to a terminal name; report a missing match instead of silently selecting another tip.
3. Run `scripts/plot_tree.py TREE OUTPUT_DIR` with optional `--outgroup NAME` and `--prefix NAME`. Use an available Python environment containing `biopython` and `matplotlib`; prefer the project's existing environment.
4. Inspect the PNG to confirm all tips and labels are visible, the scale bar agrees with branch lengths, and no support labels obscure the tree. Adjust figure sizing or label handling when needed.
5. Provide both PDF (vector) and 300-dpi PNG paths. State whether rooting was changed and which tree file was plotted.

## Interpretation and safeguards

- Plotting must preserve the input topology and branch lengths except for the explicit rooting operation. Never imply the drawing itself is a new phylogenetic inference.
- Keep the input tree unchanged. Write outputs to the requested directory, using a distinct prefix to avoid overwriting unrelated figures.
- If branch lengths are absent or all zero, render a cladogram and omit the numeric scale bar; do not invent evolutionary distances.
- Display internal support values only when present. Normalize fractional support (0-1) to percent for display; do not label absent support as 100%.
- Use readable names by replacing underscores with spaces in labels only; preserve the original tree-tip names.
- If the source tree has a very large number of tips, choose dimensions from tip count and inspect the rendered image rather than shrinking labels until illegible.

## Script

The helper accepts Newick and writes `<prefix>.pdf` and `<prefix>.png`. Run `python scripts/plot_tree.py --help` for all options.
