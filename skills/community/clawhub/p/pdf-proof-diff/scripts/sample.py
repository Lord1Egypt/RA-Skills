# SPDX-License-Identifier: MIT-0
"""Generate a pair of fictional catalog proofs with just Python."""
import argparse
from pathlib import Path


def catalog(count, target, revised=False, mark=0):
    parts = ["<< /Type /Catalog /Pages 2 0 R >>", "",
             "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    refs = []
    for n in range(1, count + 1):
        item = "Steel"
        if n == target:
            item = "Brass" if revised else "Barss"
        ink = "0.6 0 0 rg 320 112 12 12 re f\n" if revised and mark == n else ""
        body = (f"BT /Title 20 Tf 50 552 Td ({item} clasp) Tj "
                f"0 -495 Td (Plate {n+20}) Tj ET\n50 535 332 1 re f\n{ink}")
        ref = len(parts) + 1
        refs.append(f"{ref} 0 R")
        parts.extend([
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 432 648] "
            f"/Resources << /Font << /Title 3 0 R >> >> /Contents {ref+1} 0 R >>",
            f"<< /Length {len(body)} >>\nstream\n{body}endstream"])
    parts[1] = f"<< /Type /Pages /Count {count} /Kids [{' '.join(refs)}] >>"
    out = bytearray(b"%PDF-1.4\n")
    table = ["0000000000 65535 f "]
    for i, part in enumerate(parts, 1):
        table.append(f"{len(out):010} 00000 n ")
        out.extend(f"{i} 0 obj\n{part}\nendobj\n".encode("ascii"))
    offset = len(out)
    lines = [f"xref\n0 {len(table)}", *table, "trailer",
             f"<< /Root 1 0 R /Size {len(table)} >>", "startxref", str(offset), "%%EOF"]
    out.extend(("\n".join(lines) + "\n").encode("ascii"))
    return out


if __name__ == "__main__":
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            # Parser messages can echo private paths supplied by mistake.
            super().error("Check the directory and numeric options. See --help.")

    cli = Parser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--pages", type=int, default=6)
    cli.add_argument("--fix", type=int, default=3)
    cli.add_argument("--mark", type=int, default=5, help="0 skips the extra square")
    args = cli.parse_args()
    if not (1 <= args.fix <= args.pages <= 1000 and 0 <= args.mark <= args.pages):
        cli.exit(2, "Choose valid positions within 1 to 1000 pages.\n")
    try:
        args.directory.mkdir(mode=0o700)
        for name, revised in [("before", False), ("after", True)]:
            with (args.directory / (name + ".pdf")).open("xb") as file:
                file.write(catalog(args.pages, args.fix, revised, args.mark))
    except OSError:
        cli.exit(2, "Use a fresh directory in a writable location. Discard incomplete pairs.\n")
