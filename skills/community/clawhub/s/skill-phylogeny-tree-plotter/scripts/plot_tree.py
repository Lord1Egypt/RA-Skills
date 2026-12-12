#!/usr/bin/env python3
"""Render a Newick phylogeny as a rectangular tree in PDF and PNG formats."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from Bio import Phylo


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path, help="Input Newick tree")
    parser.add_argument("output_dir", type=Path, help="Directory for figure files")
    parser.add_argument("--outgroup", help="Exact terminal name to root on")
    parser.add_argument("--prefix", help="Output filename prefix; defaults to tree filename")
    parser.add_argument(
        "--support-threshold", type=float, default=0,
        help="Minimum support to label (percent scale; default: show all present support)",
    )
    parser.add_argument("--label-size", type=float, default=9.5, help="Tip label font size")
    return parser.parse_args()


def main():
    args = parse_args()
    if not args.tree.is_file():
        raise SystemExit(f"Input tree not found: {args.tree}")

    tree = Phylo.read(args.tree, "newick")
    if not tree.get_terminals():
        raise SystemExit("The input tree has no terminal taxa")
    if args.outgroup:
        matches = [tip for tip in tree.get_terminals() if tip.name == args.outgroup]
        if len(matches) != 1:
            raise SystemExit(f"Outgroup must match exactly one tip; found {len(matches)}: {args.outgroup}")
        tree.root_with_outgroup(matches[0])
    tree.ladderize()

    tips = tree.get_terminals()
    names = [(tip.name or "unnamed").replace("_", " ") for tip in tips]
    display_names = dict(zip(tips, names))
    depths = tree.depths()
    has_lengths = any((clade.branch_length or 0) > 0 for clade in tree.find_clades())
    max_depth = max(depths.values()) if has_lengths else 0
    if max_depth <= 0:
        depths = tree.depths(unit_branch_lengths=True)
        max_depth = max(depths.values())

    positions = {tip: (depths[tip], len(tips) - i - 1) for i, tip in enumerate(tips)}

    def y_position(clade):
        if clade not in positions:
            positions[clade] = (
                depths[clade],
                sum(y_position(child) for child in clade.clades) / len(clade.clades),
            )
        return positions[clade][1]

    fig_height = max(4.5, 0.34 * len(tips) + 1.2)
    fig, ax = plt.subplots(figsize=(12, fig_height))
    branch_color = "#252525"
    label_offset = max_depth * 0.012

    def draw_clade(clade):
        x = depths[clade]
        if clade.clades:
            child_ys = [y_position(child) for child in clade.clades]
            ax.plot([x, x], [min(child_ys), max(child_ys)], color=branch_color, lw=0.9)
            if clade is not tree.root and clade.confidence is not None:
                support = float(clade.confidence)
                if support <= 1:
                    support *= 100
                if support >= args.support_threshold:
                    ax.text(x - label_offset, y_position(clade), f"{support:g}",
                            ha="right", va="center", fontsize=8, color=branch_color,
                            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.3})
            for child in clade.clades:
                child_x, child_y = depths[child], y_position(child)
                ax.plot([x, child_x], [child_y, child_y], color=branch_color, lw=0.9)
                draw_clade(child)
        else:
            ax.text(x + label_offset, y_position(clade), display_names[clade],
                    ha="left", va="center", fontsize=args.label_size, color=branch_color)

    if len(tree.root.clades) > 1:
        root_ys = [y_position(child) for child in tree.root.clades]
        ax.plot([depths[tree.root], depths[tree.root]], [min(root_ys), max(root_ys)],
                color=branch_color, lw=0.9)
    for child in tree.root.clades:
        draw_clade(child)

    if has_lengths:
        scale = max_depth * 0.05
        scale_x, scale_y = max_depth * 0.035, -1.1
        ax.plot([scale_x, scale_x + scale], [scale_y, scale_y], color=branch_color, lw=1)
        ax.plot([scale_x, scale_x], [scale_y - 0.12, scale_y + 0.12], color=branch_color, lw=1)
        ax.plot([scale_x + scale, scale_x + scale], [scale_y - 0.12, scale_y + 0.12], color=branch_color, lw=1)
        ax.text(scale_x + scale / 2, scale_y - 0.22, f"{scale:g}", ha="center", va="top", fontsize=8)
        bottom = scale_y - 0.5
    else:
        bottom = -0.6

    longest_label = max(map(len, names))
    label_space = max_depth * 0.012 * longest_label * 0.58
    ax.set_xlim(-max_depth * 0.04, max_depth + label_space + label_offset)
    ax.set_ylim(bottom, len(tips) - 0.2)
    ax.set_axis_off()
    fig.subplots_adjust(left=0.02, right=0.99, top=0.98, bottom=0.06)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    prefix = args.prefix or args.tree.stem
    fig.savefig(args.output_dir / f"{prefix}.pdf", bbox_inches="tight")
    fig.savefig(args.output_dir / f"{prefix}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Tips: {len(tips)}")
    print(f"Rooted on: {args.outgroup if args.outgroup else 'input root'}")
    print(f"Outputs: {args.output_dir / prefix}.pdf and .png")


if __name__ == "__main__":
    main()
