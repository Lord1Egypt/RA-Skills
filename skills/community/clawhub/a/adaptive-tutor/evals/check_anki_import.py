"""Optional integration test using Anki's backend in a disposable collection."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from anki.collection import Collection
from anki.import_export_pb2 import ImportCsvRequest

ROOT = Path(__file__).resolve().parents[1]


def main():
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder).resolve()
        source = temp / "notes.json"
        collection = Collection(str(temp / "test.anki2"))
        try:
            notes = json.loads((ROOT / "evals/fixtures/cards.json").read_text(encoding="utf-8"))
            for mode, data, total_notes, total_cards in [
                ("basic", notes, 3, 3),
                ("reverse", [{"front": "red", "back": "rouge", "tags": ["fr"]}], 4, 5),
                ("cloze", [{"front": "A {{c1::square}} has {{c2::four}} equal sides."}], 5, 7),
            ]:
                source.write_text(json.dumps(data), encoding="utf-8")
                out = temp / f"{mode}.txt"
                subprocess.run([sys.executable, "-B", str(ROOT / "scripts/export_anki.py"),
                                str(source), str(out), "--mode", mode], check=True)
                meta = collection.get_csv_metadata(str(out), None)
                assert meta.tags_column == 3 and meta.is_html
                result = collection.import_csv(ImportCsvRequest(path=str(out), metadata=meta))
                assert len(result.log.new) == len(data), result.log
                assert collection.note_count() == total_notes
                assert collection.card_count() == total_cards
                print(mode, total_notes, "notes and", total_cards, "cards in total")
            imported = [collection.get_note(nid) for nid in collection.find_notes("")]
            assert any("中文" in n.tags and n.fields[1] == "知道，明白。" for n in imported)
            assert any("&lt;vector&gt;" in n.fields[0] for n in imported)
            assert any("review" in n.tags and "<br>" in n.fields[1] for n in imported)
        finally:
            collection.close()
            os.chdir(cwd)


if __name__ == "__main__":
    main()
