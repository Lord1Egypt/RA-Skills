"""Tests for doc_lint.py. Run from this folder: python3 -B -m unittest test_doc_lint -v
(-B stops Python leaving cache files in the skill folder.)

Needs PyMuPDF. Each test builds a small PDF in a temporary folder that is
deleted when the test ends. The documents and firms are invented.
"""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("doc_lint", HERE / "doc_lint.py")
dl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dl)
pymupdf = dl.pymupdf

W, H = 842, 595  # A4 landscape, in points
CSS = "* {font-family: sans-serif;}"


def make_pdf(path, pages):
    """pages: list of lists of (x, y, size, text)."""
    doc = pymupdf.open()
    for items in pages:
        page = doc.new_page(width=W, height=H)
        for x, y, size, text in items:
            page.insert_text((x, y), text, fontsize=size)
    doc.save(path)


BODY = [
    "Lighting used about 120,000 kWh in the warehouse last year.",
    "The sensor survey found lights on in empty aisles for a third of the hours.",
    "LED fittings use about half the power of the old tubes.",
    "Your team keeps the same working pattern.",
    "Installation takes three weeks with one aisle closed at a time.",
]


def body_lines(y0=170, size=12):
    return [(60, y0 + i * 22, size, line) for i, line in enumerate(BODY)]


GOOD = [
    [(60, 90, 26, "LED lighting with motion sensors should cut your"),
     (60, 122, 26, "lighting electricity by 60 to 73% within 18 months")]
    + body_lines()
    + [(60, 560, 8, "Source the electricity bills, last 12 months")],
    [(60, 90, 26, "LED with sensors pays back fastest in every case"),
     (60, 122, 26, "we modelled, within 18 months even in the low case")]
    + body_lines()
    + [(60, 400, 8, "0 20 40 60")],  # chart axis ticks in small type
]

BAD = [
    [(60, 90, 26, "Pricing")]
    + body_lines()
    + [(60, 560, 8, "Prices assume a 12 month minimum term and exclude tax.")],
    [(60, 90, 26, "Next steps"),
     (60, 170, 12, "We will leverage our holistic platform for the warehouse."),
     (60, 192, 12, "This sentence keeps going on and on because it wants to show how a long sentence"),
     (60, 206, 12, "that never stops reads to someone busy who has a minute between two other meetings."),
     (60, 228, 12, "Call us at 9:30 or reply. Meeting note: bring the bills.")],
]


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = dl.main([str(a) for a in args])
    return code, out.getvalue()


class DocLintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.good = self.dir / "good.pdf"
        self.bad = self.dir / "bad.pdf"
        make_pdf(self.good, GOOD)
        make_pdf(self.bad, BAD)

    def tearDown(self):
        self.tmp.cleanup()

    def small_case(self, text, body=12, size=8, y=560, extra=()):
        """One page with a title, body text and one small line at height y."""
        path = self.dir / "small.pdf"
        make_pdf(path, [[(60, 90, 26, "LED fittings with sensors should cut lighting costs by two thirds")]
                        + body_lines(size=body) + [(60, y, size, text)] + list(extra)])
        return run(path)

    def title_case(self, items):
        path = self.dir / "title.pdf"
        make_pdf(path, [items + body_lines(260)])
        return run(path)

    # Headline test and topic titles

    def test_good_document_passes(self):
        code, out = run(self.good)
        self.assertEqual(code, 0, out)
        self.assertNotIn("TOPIC", out)
        self.assertIn("1. LED lighting with motion sensors should cut your lighting electricity by 60 to 73%", out)

    def test_bad_document_is_flagged(self):
        code, out = run(self.bad)
        self.assertEqual(code, 1, out)
        self.assertIn("TOPIC   title 'Pricing'", out)
        self.assertIn("TOPIC   title 'Next steps'", out)
        self.assertIn("SMALL   'Prices assume a 12 month minimum term", out)
        self.assertIn("LONG", out)
        self.assertIn("JARGON  holistic, leverage", out)

    def test_callouts_are_not_the_title(self):
        title = "LED with sensors pays back within 18 months"
        for callout in ["£26,000", "£26,000 installed, paid back in about 16 months", "About £26,000",
                        "104,000 kWh pays for it"]:
            for y in (70, 230):
                _, out = self.title_case([(60, y, 40, callout), (60, 140, 26, title)])
                self.assertIn(f"TITLE   {title}\n", out, (callout, y))

    def test_short_titles_with_numbers_stay_titles(self):
        for title in ["Lighting cost £30,000 last year", "Empty aisles use 33% of the power",
                      "2026 bills rose 12%"]:
            _, out = self.title_case([(60, 90, 24, title)])
            self.assertIn(f"TITLE   {title}\n", out)

    def test_numeric_titles_above_subheadings(self):
        for title in ["LED with sensors pays back within 18 months", "Lighting cost £30,000 last year"]:
            _, out = self.title_case([(60, 90, 24, title), (60, 200, 15, "What the survey found")])
            self.assertIn(f"TITLE   {title}\n", out)

    def test_page_without_a_title_is_flagged(self):
        path = self.dir / "untitled.pdf"
        make_pdf(path, [body_lines(90)])
        _, out = run(path)
        self.assertIn("TOPIC   no title found", out)
        self.assertIn("1. (no title)", out)

    def test_wrapped_title_and_section_heading(self):
        _, out = self.title_case([(60, 90, 26, "LED with sensors pays back fastest in every case"),
                                  (60, 122, 26, "within 18 months"),
                                  (60, 240, 26, "What happens next")])
        self.assertIn("TITLE   LED with sensors pays back fastest in every case within 18 months\n", out)

    def test_centred_cover_title(self):
        path = self.dir / "cover.pdf"
        make_pdf(path, [[(60, 40, 14, "Example Electrical Ltd"),
                         (120, 300, 30, "Cut your lighting electricity by 60 to 73%"),
                         (120, 338, 30, "and pay back the cost within 18 months")]])
        _, out = run(path)
        self.assertIn("TITLE   Cut your lighting electricity by 60 to 73% and pay back the cost within 18 months", out)

    # Small print that changes the decision

    def test_decision_critical_small_print_flags(self):
        for text in ["Prepared for the warehouse. Prices valid for 30 days and exclude VAT.",
                     "Sources and assumptions. Figures are sales, not profit, and assume a 12 month term.",
                     "Page 3 | Prices exclude VAT and assume a 12 month minimum term.",
                     "Page 3 - Savings are before tax and assume today's price",
                     "Source: electricity bills. Figures are savings before tax.",
                     "Source: electricity bills, figures are sales not profit",
                     "Data from the bills, before materials and tax",
                     "Copyright Example Ltd, prices exclude VAT",
                     "Example Lighting Ltd, registered in England 01234567, prices exclude VAT and rise 5% in April",
                     "VAT no. GB 123 4567 89, all prices exclude VAT",
                     "Prices exclude VAT.", "Savings from month 2 only.", "12-month contract, no early exit.",
                     "Auto-renews each year unless stopped in writing.", "Invoiced quarterly in advance.",
                     "Work starts once the deposit is paid.", "* Per fitting, per month.",
                     "* First 3 months only.", "* Billed annually.", "* Annual plan required.",
                     "After the first year the charge goes up by 5 percent.", "Figures are gross.",
                     "30 days to pay.", "Cancel with 30 days' notice.", "Requires a 24-month agreement.",
                     "Minimum 12-month term", "12 months minimum", "Min. 12 months",
                     "Savings use the 25p per kWh on your bills.", "Savings valued at 25p per kWh",
                     "Based on 14 hours a day, 6 days a week", "Payback calculated at 25p per kWh"]:
            code, out = self.small_case(text)
            self.assertIn("    SMALL", out, text)

    def test_small_sentences_and_footnotes_gate(self):
        for text in ["Prices exclude VAT.", "Figures are gross.", "30 days to pay.", "* Per fitting, per month.",
                     "* First 3 months only.", "1 Prices exclude VAT and are valid for 30 days.",
                     "Work starts once the deposit is paid.",
                     "Example Lighting Ltd, registered in England 01234567, prices exclude VAT and rise 5% in April"]:
            code, out = self.small_case(text)
            self.assertEqual(code, 1, text + "\n" + out)

    def test_terms_without_a_verb_in_the_footer_are_listed_to_read(self):
        for text in ["+VAT", "Excl. VAT", "Payable monthly.", "Rolling monthly after 12 months.",
                     "Quote held for 14 days.", "Payment due within 7 days.",
                     "Annual report 2026 | Page 4", "Example Parts business plan, 2027"]:
            code, out = self.small_case(text)
            self.assertEqual(code, 0, text + "\n" + out)
            self.assertIn("    SMALL?", out, text)

    def test_terms_mid_page_are_listed_to_read(self):
        for text in ["Plus VAT at 20%", "Excluding VAT and installation", "Per user, per month, billed annually",
                     "First 3 months only, then 49 a month", "Payment due within 7 days.", "Billed annually.", "+VAT",
                     "Lease over 60 months"]:
            code, out = self.small_case(text, 11, 9.5, y=420)
            self.assertIn("    SMALL", out, text)

    def test_cover_validity_line_and_smaller_appendix_pass(self):
        path = self.dir / "cover_appendix.pdf"
        cover = [(60, 60, 12, "Example Electrical Ltd"), (60, 200, 28, "Cut your lighting electricity by 60 to 73%"),
                 (60, 236, 28, "and pay back the cost within 18 months"), (60, 290, 14, "Lighting quote for Example Parts Ltd"),
                 (60, 320, 12, "1 March 2027. This quote is valid until 31 March 2027.")]
        appendix = [(60, 90, 24, "Appendix. The bills and the survey behind the figures")] + [
            (60, 150 + i * 16, 10, line) for i, line in enumerate(
                ["Aisles 3 to 7 were empty for 41% of lit hours in the survey week.",
                 "January was the highest month at 11,800 kWh and July the lowest at 8,900 kWh.",
                 "The survey logged every aisle for seven days with a motion counter."] * 3)]
        make_pdf(path, [cover, GOOD[0], GOOD[1], appendix])
        code, out = run(path)
        self.assertEqual(code, 0, out)

    def test_more_small_print_does_not_hide_small_print(self):
        notes = ["* Savings are valued at the 25p per kWh before VAT on your bills and rise with your price.",
                 "* Prices exclude VAT and are valid for 30 days. A deposit of 10% is due on order.",
                 "* Paybacks are rounded up and counted from the month after installation is finished.",
                 "* A minimum 12-month maintenance contract applies to the sensor option at 40 a month."]
        path = self.dir / "notes.pdf"
        page2 = [(60, 90, 20, "LED with sensors pays back fastest in every case we modelled")] + \
            [(60, 330 + i * 12, 9, n) for i, n in enumerate(notes)]
        make_pdf(path, [GOOD[0], page2])
        _, out = run(path)
        self.assertEqual(out.count("    SMALL   '*"), 4, out)

    def test_dense_appendix_does_not_change_the_body_size(self):
        path = self.dir / "appendix.pdf"
        page2 = [(60, 90, 20, "LED with sensors pays back fastest in every case we modelled")] + body_lines(150)[:2] + \
            [(60, 400, 9, "* Prices exclude VAT and are valid for 30 days only.")]
        appendix = [(60, 60, 16, "Appendix. The bills and the survey behind the figures")] + [
            (60, 90 + i * 11, 9, f"Aisle {i % 9 + 1} was lit for {300 + i} hours and empty for {90 + i} of them in the week.")
            for i in range(40)]
        make_pdf(path, [GOOD[0], page2, GOOD[1], appendix])
        code, out = run(path)
        self.assertEqual(code, 1, out)
        self.assertIn("SMALL   '* Prices exclude VAT", out)

    def test_footnotes_ending_in_figures_are_not_table_rows(self):
        for text in ["* Prices rise each April: 400, 420, 440", "* Early exit fee (per month left) 400",
                     "Prices exclude VAT and rise each year: 400, 420, 440"]:
            for y in (420, 560):
                code, out = self.small_case(text, 11, 9, y=y)
                self.assertIn("    SMALL", out, f"{text} at {y}")
        _, out = self.small_case("Setup fee (one-off, payable on signing) 1,500", 11, 9, y=420)
        self.assertIn("    SMALL", out)

    def test_table_at_the_bottom_of_a_page_passes(self):
        rows = [("Saving a year, expected (£)", "15,000", "20,000"), ("Deposit on order (£)", "2,100", "2,600"),
                ("Minimum term (months)", "12", "12"), ("Guarantee on fittings (years)", "5", "5")]
        items = [(60, 90, 24, "LED with sensors pays back fastest in every case")] + body_lines(150, 11)
        for i, (label, b, c) in enumerate(rows):
            y = 520 + i * 12
            items += [(60, y, 9, label), (300, y, 9, b), (380, y, 9, c)]
        path = self.dir / "bottom.pdf"
        make_pdf(path, [items])
        code, out = run(path)
        self.assertEqual(code, 0, out)

    def test_status_lines_and_labels_with_terms_words_do_not_gate(self):
        for text in ["Example and Co LLP is a limited liability partnership registered in England OC123456",
                     "Office cleaning contract proposal for Example Parts | Page 2 of 6",
                     "Contract renewal proposal for Example Parts | Page 2"]:
            code, out = self.small_case(text)
            self.assertEqual(code, 0, text + "\n" + out)
        for label in ["Liabilities and equity, £k", "Contract revenue, £ thousand, 2026",
                      "Renewable share of electricity, %", "Guaranteed response time, hours",
                      "Savings under three assumptions, £ thousand"]:
            code, out = self.small_case(label, 12, 9, y=420)
            self.assertEqual(code, 0, label + "\n" + out)

    def layout(self, pages):
        path = self.dir / "layout.pdf"
        make_pdf(path, pages)
        return run(path)

    def test_body_size_with_small_headings_or_none(self):
        lines = [f"Line {i} of the quote explains the work, the dates and what the warehouse team needs to do."
                 for i in range(28)]
        notes = [(60, 560, 10, "1 Prices exclude VAT and are valid for 30 days."),
                 (60, 572, 10, "2 A minimum 12-month term applies and a deposit of 10% is due on order.")]
        page = [(60, 40, 12, "Lighting upgrade quote for the warehouse")] + \
            [(60, 60 + i * 17, 11, line) for i, line in enumerate(lines)] + notes
        code, out = self.layout([page, page])
        self.assertEqual(code, 1, out)
        letter = [(60, 60 + i * 17, 11, line) for i, line in enumerate(lines)] + \
            [(60, 560, 9, "* Prices exclude VAT and are valid for 30 days. A minimum 12-month term applies.")]
        code, out = self.layout([letter, letter])
        self.assertEqual(code, 1, out)

    def test_lead_paragraph_and_letterhead_are_not_the_body(self):
        lead = [(60, 60, 22, "LED with sensors should cut lighting costs by two thirds")] + \
            [(60, 110 + i * 18, 13, "The recommended option costs 26,000 and pays back in about 16 months.")
             for i in range(5)] + body_lines(220, 11)
        code, out = self.layout([lead, GOOD[1]])
        self.assertEqual(code, 0, out)
        letterhead = [(60, 40, 20, "Example Electrical Ltd"),
                      (60, 90, 16, "LED lighting with sensors should cut your lighting"),
                      (60, 110, 16, "electricity by 60 to 73% and pay back within 18 months"),
                      (60, 160, 11, "The recommended option costs 26,000 before VAT and is installed in three weeks."),
                      (60, 178, 11, "Savings of 18,000 to 22,000 a year start the month after installation."),
                      (60, 196, 11, "Reply naming an option within 30 days and we will agree the dates.")]
        code, out = self.layout([letterhead])
        self.assertEqual(code, 0, out)

    def test_page_number_beside_a_caveat_does_not_hide_it(self):
        for text in ["Prices exclude VAT (20%) and are valid for 30 days",
                     "Quote valid until 31 March 2027 (prices exclude VAT)"]:
            code, out = self.small_case(text, extra=[(760, 560, 8, "2")])
            self.assertIn("    SMALL", out, text)

    def test_table_rows_with_word_cells_pass(self):
        items = [(60, 90, 24, "LED with sensors pays back fastest in every case")] + body_lines(150, 11)
        for i, cells in enumerate([("Minimum term", "12 months", "12 months", "24 months"),
                                   ("Cancellation notice", "30 days", "30 days", "60 days"),
                                   ("Payment in advance", "Yes", "Yes", "No")]):
            y = 420 + i * 12
            items += [(60 + j * 130, y, 9, cell) for j, cell in enumerate(cells)]
        code, out = self.layout([items])
        self.assertEqual(code, 0, out)

    def test_portrait_terms_page_does_not_shrink_document_body(self):
        path = self.dir / "terms.pdf"
        doc = pymupdf.open()
        for number in range(3):
            page = doc.new_page(width=595, height=842)
            page.insert_text((40, 40), "Sensors should pay back within 18 months", fontsize=20)
            for i in range(25):
                page.insert_text((40, 80 + i * 18),
                                 "The warehouse team can choose the dates and keep every aisle open.", fontsize=11)
            page.insert_text((40, 735), "* Prices exclude VAT and are valid for 30 days.", fontsize=9)
        page = doc.new_page(width=595, height=842)
        page.insert_text((40, 40), "Terms and conditions", fontsize=12)
        for i in range(75):
            page.insert_text((40, 65 + i * 9),
                             "The minimum term is 12 months and a deposit of 10% is due on order.", fontsize=8)
        doc.save(path)
        code, out = run(path)
        self.assertEqual(code, 1, out)
        self.assertIn("body 11.0pt", out)
        self.assertIn("    SMALL   '* Prices exclude VAT", out)

    def test_bold_page_numbers_do_not_hide_footer_terms(self):
        path = self.dir / "bold-footer.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((40, 40), "Sensors should pay back within 18 months", fontsize=20)
        for i in range(10):
            page.insert_text((40, 100 + i * 18), "The warehouse team can choose dates and keep aisles open.", fontsize=11)
        page.insert_text((40, 800), "Prices exclude VAT and are valid for 30 days", fontsize=8)
        for x, text, font in [(470, "Page", "helv"), (490, "3", "hebo"), (500, "of", "helv"), (512, "4", "hebo")]:
            page.insert_text((x, 800), text, fontsize=8, fontname=font)
        doc.save(path)
        code, out = run(path)
        self.assertEqual(code, 1, out)
        self.assertIn("    SMALL   'Prices exclude VAT", out)

    def test_addresses_numbered_rows_and_timelines_pass(self):
        for text in ["27 Old Mill Lane, Anytown", "14 Station Road Anytown", "12 May Survey of every aisle",
                     "17 June Aisles 1 to 4 fitted"]:
            code, out = self.small_case(text, 11, 8, y=420)
            self.assertEqual(code, 0, text + "\n" + out)

    def test_phone_number_or_date_beside_a_caveat_does_not_hide_it(self):
        for extra in [[(560, 560, 8, "01632 960000"), (760, 560, 8, "3")], [(560, 560, 8, "10.12.2026"),
                                                                          (760, 560, 8, "3")]]:
            code, out = self.small_case("Prices exclude VAT and are valid for 30 days", extra=extra)
            self.assertIn("    SMALL", out)

    def test_typed_superscript_marks_a_footnote(self):
        if not hasattr(pymupdf.Page, "insert_htmlbox"):
            self.skipTest("this PyMuPDF has no insert_htmlbox")
        path = self.dir / "typed_sup.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=W, height=H)
        page.insert_htmlbox(pymupdf.Rect(50, 40, W - 50, 110),
                            "<p style='font-size:24px'>LED with sensors pays back within 18 months</p>", css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 120, W - 50, 300), "<p style='font-size:11px'>" + " ".join(BODY) + "</p>",
                            css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 460, W - 50, 480), "<p style='font-size:9px'>\u00b9 Plus VAT.</p>", css=CSS)
        doc.save(path)
        _, out = run(path)
        self.assertIn("    SMALL", out)

    def test_template_pages_with_tables_keep_the_body_size(self):
        pages = []
        for n in range(3):
            items = [(60, 60, 18, "LED with sensors pays back fastest in every case we modelled")] + body_lines(100, 11)[:4]
            for i in range(8):
                y = 220 + i * 14
                items += [(60, y, 10, f"Row {i} of the options"), (300, y, 10, "21,000"), (380, y, 10, "26,000"),
                          (460, y, 10, "33,000")]
            items.append((60, 500, 10, "* Prices exclude VAT and are valid for 30 days."))
            pages.append(items)
        code, out = self.layout(pages)
        self.assertEqual(code, 1, out)
        self.assertIn("body 11.0pt", out)

    def test_raised_footnote_number_marks_a_footnote(self):
        if not hasattr(pymupdf.Page, "insert_htmlbox"):
            self.skipTest("this PyMuPDF has no insert_htmlbox")
        path = self.dir / "sup.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=W, height=H)
        page.insert_htmlbox(pymupdf.Rect(50, 40, W - 50, 110),
                            "<p style='font-size:24px'>LED with sensors pays back within 18 months</p>", css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 120, W - 50, 300), "<p style='font-size:11px'>" + " ".join(BODY) + "</p>",
                            css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 460, W - 50, 480),
                            "<p style='font-size:9px'><sup>1</sup> Per fitting, per month</p>", css=CSS)
        doc.save(path)
        code, out = run(path)
        self.assertEqual(code, 1, out)

    def test_caveat_sharing_a_baseline_with_a_page_number_flags(self):
        code, out = self.small_case("Page 2", extra=[(500, 560, 8, "Prices exclude VAT")])
        self.assertIn("    SMALL", out)
        code, out = self.small_case("Source: electricity bills, last 12 months",
                                    extra=[(480, 560, 8, "Figures are savings, not profit")])
        self.assertEqual(code, 1, out)

    def test_common_footnote_sizes_flag(self):
        for body, foot in [(10, 8), (11, 9), (11, 10), (12, 10), (10, 8.5), (10, 9), (11, 9.5), (12, 10.5), (12, 11)]:
            code, out = self.small_case("Figures are savings, not profit.", body, foot)
            self.assertEqual(code, 1, f"{foot} under {body}\n{out}")

    def test_small_sentence_mid_page_flags(self):
        code, out = self.small_case("Savings are valued at 25p per kWh", 12, 9, y=420)
        self.assertEqual(code, 1, out)

    # Labels and boilerplate that may stay small

    def test_labels_tables_and_company_footers_do_not_gate(self):
        for label in ["Lighting electricity by month, kWh, last 12 months", "Revenue by month, £ thousands, 2026",
                      "Monthly cost including VAT (£)", "Price a month (£, inc. VAT)", "Sales by quarter, % of total",
                      "Cost per fitting, £", "Installed price, before VAT (£)   21,000   26,000   33,000",
                      "£26,000 installed", "Mon am 32   Tue am 14   Wed am 12   Thu am 10   Fri am 9   Sat am 8",
                      "Increase in kWh saved, by option", "Minimum, expected and maximum saving (thousand kWh)",
                      "Hours each zone requires lighting, by aisle", "Customer agreement score, %",
                      "* Source: one-week sensor survey", "(1) Source: supplier price list, 2026"]:
            code, out = self.small_case(label, 12, 9, y=420)
            self.assertEqual(code, 0, label + "\n" + out)
        for footer in ["Example Electrical Ltd, registered in England 01234567. VAT no. GB 123 4567 89",
                       "Example Electrical Ltd | VAT registration 123456789",
                       "Source: electricity bills, January to June 2026",
                       "Lighting quote for Example Parts, March 2027", "\u00a9 Example Electrical Ltd 2027",
                       "Page 2 of 4", "Privacy notice: example.com/privacy", "www.example.net | 01632 960000 | Page 2",
                       "Monthly status report, March 2027", "Confidential. Prepared for Example Parts Ltd only."]:
            code, out = self.small_case(footer)
            self.assertEqual(code, 0, footer + "\n" + out)

    def test_options_table_set_small_passes(self):
        if not hasattr(pymupdf.Page, "insert_htmlbox"):
            self.skipTest("this PyMuPDF has no insert_htmlbox")
        rows = [("Electricity saved a year, low, expected, high (thousand kWh)", "54, 60, 66", "72, 80, 88"),
                ("Pays back within (months), low, expected, high", "19, 17, 16", "18, 16, 15"),
                ("Installed price, before VAT (£)", "21,000", "26,000"), ("Upfront cost, before VAT (£)", "500", "500"),
                ("Deposit on order (£)", "2,100", "2,600"), ("Guarantee on fittings (years)", "5", "5"),
                ("Minimum term (months)", "12", "12"), ("Cancellation notice (days)", "30", "30")]
        table = "<table>" + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows) + "</table>"
        path = self.dir / "table.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=W, height=H)
        page.insert_htmlbox(pymupdf.Rect(50, 40, W - 50, 110),
                            "<p style='font-size:22px'>LED with sensors pays back fastest in every case</p>", css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 120, W - 50, 200), "<p style='font-size:11px'>" + " ".join(BODY) + "</p>",
                            css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 210, W - 50, 330), f"<div style='font-size:9.5px'>{table}</div>", css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 340, W - 50, 400),
                            "<p style='font-size:11px'>Savings use the 25p per kWh on your bills.</p>", css=CSS)
        doc.save(path)
        code, out = run(path)
        self.assertEqual(code, 0, out)
        # The same page with the assumptions set at footnote size must flag,
        # even though the table sets the page's median type size.
        page.insert_htmlbox(pymupdf.Rect(50, 420, W - 50, 450),
                            "<p style='font-size:9px'>Savings are valued at the 25p per kWh on your bills.</p>", css=CSS)
        doc.save(self.dir / "table2.pdf")
        code, out = run(self.dir / "table2.pdf")
        self.assertEqual(code, 1, out)

    def test_axis_ticks_and_source_lines_are_not_small_flags(self):
        code, out = run(self.good, "--json")
        data = json.loads(out)
        kinds = [k for p in data["pages"] for k, _ in p["flags"]]
        self.assertNotIn("SMALL", kinds)

    # Options and other checks

    def test_colons_only_flag_when_banned_and_times_are_ignored(self):
        _, out = run(self.bad)
        self.assertNotIn("    PUNCT", out)
        _, out = run(self.bad, "--ban-colons")
        self.assertIn("    PUNCT   'Call us at 9:30 or reply. Meeting note", out)
        self.assertEqual(out.count("    PUNCT"), 1, out)

    def test_skip_and_allow_small(self):
        code, out = run(self.bad, "--allow-small", "^Prices assume")
        self.assertEqual(code, 0, out)
        code, out = run(self.bad, "--skip", "Prices assume a 12 month minimum term and exclude tax.")
        self.assertNotIn("Prices assume", out)

    def test_skip_removes_only_the_matched_text(self):
        code, out = self.small_case("Example quote | Prices exclude VAT, valid 14 days")
        self.assertEqual(code, 1, out)
        code, out = run(self.dir / "small.pdf", "--skip", "Example quote")
        self.assertEqual(code, 1, out)
        self.assertIn("1 --skip matches removed", out)

    def test_custom_jargon_file_and_no_defaults(self):
        words = self.dir / "jargon.txt"
        words.write_text("# house list\nmotion sensors\n", encoding="utf-8")
        _, out = run(self.good, "--jargon-file", words, "--no-default-jargon")
        self.assertIn("JARGON  motion sensors", out)
        _, out = run(self.bad, "--no-default-jargon")
        self.assertNotIn("JARGON", out)

    def test_ligatures_are_read_as_plain_letters(self):
        self.assertEqual(dl.clean("pro\ufb01t and \ufb02ow"), "profit and flow")
        if not hasattr(pymupdf.Page, "insert_htmlbox"):
            self.skipTest("this PyMuPDF has no insert_htmlbox")
        path = self.dir / "ligature.pdf"
        doc = pymupdf.open()
        page = doc.new_page(width=W, height=H)
        page.insert_htmlbox(pymupdf.Rect(50, 40, W - 50, 120), "<h1 style='font-size:26px'>Pricing</h1>", css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 140, W - 50, 400), "<p style='font-size:12px'>" + " ".join(BODY) + "</p>",
                            css=CSS)
        page.insert_htmlbox(pymupdf.Rect(50, 540, W - 50, 570),
                            "<p style='font-size:8px'>Totals shown are not profit.</p>", css=CSS)
        doc.save(path)
        _, out = run(path)
        self.assertIn("    SMALL   'Totals shown are not profit.'", out)

    def test_blank_page_is_reported(self):
        path = self.dir / "blank.pdf"
        make_pdf(path, [GOOD[0], []])
        _, out = run(path)
        self.assertIn("NOTEXT", out)
        self.assertIn("=== 2 pages", out)

    def test_bullets_are_not_one_long_sentence(self):
        path = self.dir / "bullets.pdf"
        items = ["\u2022 New LED fittings for all 160 positions", "\u2022 Motion sensors in every aisle",
                 "\u2022 Removal and recycling of the old tubes", "\u2022 A report on energy used each month",
                 "\u2022 Training for the warehouse team in one session"]
        make_pdf(path, [[(60, 90, 26, "Every option includes fitting, recycling and a monthly report")]
                        + [(60, 170 + i * 16, 12, item) for i, item in enumerate(items)]])
        _, out = run(path)
        self.assertNotIn("LONG", out)

    def test_unreadable_file_is_usage_error(self):
        code, _ = run(self.dir / "missing.pdf")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
