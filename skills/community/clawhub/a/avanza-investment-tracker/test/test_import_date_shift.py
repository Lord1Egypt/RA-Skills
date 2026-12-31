"""Tests for deduplication of cash rows whose booking date Avanza re-dates.

Avanza can move the booking date of a cash movement between exports (e.g. a
weekend deposit shows the bank debit date first, the Avanza booking date
later). The exact-date dedup key would then miss and re-import the row.
"""
import logging

from database_handler import DatabaseHandler
from data_parser import DataParser

HEADER = (
    "Datum;Konto;Typ av transaktion;Värdepapper/beskrivning;Antal;Kurs;"
    "Belopp;Transaktionsvaluta;Courtage;Valutakurs;Instrumentvaluta;ISIN;Resultat\n"
)


def _write_csv(path, rows):
    path.write_text(HEADER + "\n".join(rows) + "\n", encoding="utf-8")


def _deposit_row(date, amount="5200", account="1111"):
    return f"{date};{account};Insättning;Direktinsättning från Nordea Bank;;;{amount};SEK;;;;;"


def _deposit_count(db):
    db.connect()
    n = db.conn.execute(
        "SELECT COUNT(*) FROM transactions WHERE transaction_type='Insättning'"
    ).fetchone()[0]
    db.disconnect()
    return n


def test_redated_deposit_is_not_duplicated(tmp_path):
    """Re-import where Avanza shifted the deposit date does not add a row."""
    first = tmp_path / "first.csv"
    _write_csv(first, [_deposit_row("2026-12-26")])
    db = DatabaseHandler(tmp_path / "test.db")
    parser = DataParser(db)
    assert parser.add_data(str(first)) == 1

    second = tmp_path / "second.csv"
    _write_csv(second, [_deposit_row("2026-12-28")])
    assert DataParser(db).add_data(str(second)) == 0
    assert _deposit_count(db) == 1


def test_redated_deposit_logs_skip(tmp_path, caplog):
    """The skip is reported so a user can see the date was revised."""
    first = tmp_path / "first.csv"
    _write_csv(first, [_deposit_row("2026-12-26")])
    db = DatabaseHandler(tmp_path / "test.db")
    parser = DataParser(db)
    parser.add_data(str(first))

    second = tmp_path / "second.csv"
    _write_csv(second, [_deposit_row("2026-12-28")])
    with caplog.at_level(logging.INFO):
        DataParser(db).add_data(str(second))
    assert any("re-dated cash row" in r.message for r in caplog.records)


def test_redated_deposit_outside_window_is_imported(tmp_path):
    """Same amount outside the tolerance window is a separate payment."""
    first = tmp_path / "first.csv"
    _write_csv(first, [_deposit_row("2026-12-01")])
    db = DatabaseHandler(tmp_path / "test.db")
    parser = DataParser(db)
    parser.add_data(str(first))

    second = tmp_path / "second.csv"
    _write_csv(second, [_deposit_row("2026-12-28")])
    assert DataParser(db).add_data(str(second)) == 1
    assert _deposit_count(db) == 2


def test_redated_deposit_one_to_one(tmp_path):
    """One existing row absorbs only one of two identical proposed rows."""
    first = tmp_path / "first.csv"
    _write_csv(first, [_deposit_row("2026-12-26")])
    db = DatabaseHandler(tmp_path / "test.db")
    parser = DataParser(db)
    parser.add_data(str(first))

    second = tmp_path / "second.csv"
    _write_csv(second, [_deposit_row("2026-12-27"), _deposit_row("2026-12-28")])
    assert DataParser(db).add_data(str(second)) == 1
    assert _deposit_count(db) == 2


def test_redated_deposit_wider_amount_differs_is_imported(tmp_path):
    """A different amount is a different payment even on an adjacent date."""
    first = tmp_path / "first.csv"
    _write_csv(first, [_deposit_row("2026-12-26", "5200")])
    db = DatabaseHandler(tmp_path / "test.db")
    parser = DataParser(db)
    parser.add_data(str(first))

    second = tmp_path / "second.csv"
    _write_csv(second, [_deposit_row("2026-12-28", "5000")])
    assert DataParser(db).add_data(str(second)) == 1
    assert _deposit_count(db) == 2


def test_trade_date_shift_is_not_deduplicated(tmp_path):
    """Trades keep the exact-date key: a shifted trade date still inserts."""
    buy = "2020-01-16;1111;Köp;Avanza Global;10;100;-100;SEK;;;;SE0000000001;"
    first = tmp_path / "first.csv"
    _write_csv(first, [buy])
    db = DatabaseHandler(tmp_path / "test.db")
    parser = DataParser(db)
    parser.add_data(str(first))

    second = tmp_path / "second.csv"
    _write_csv(second, ["2020-01-17;1111;Köp;Avanza Global;10;100;-100;SEK;;;;SE0000000001;"])
    assert DataParser(db).add_data(str(second)) == 1
