# The schedule, CBP rulings, and additional duties

## The schedule (HTSUS)

USITC publishes the Harmonized Tariff Schedule of the United States at hts.usitc.gov. It is public domain and is
revised several times a year. Always work from the current export, and tell the person which revision and date you
used.

- **Download** (once a session; again if it is more than a few weeks old):
  ```bash
  curl -L -o hts.json "hts.usitc.gov/reststop/exportList?from=0100&to=9999&format=JSON&styles=false"
  python3 scripts/hts_data.py hts.json
  ```
  If that address doesn't answer, use the site itself: hts.usitc.gov, then **Export**, then JSON (or CSV) for the
  whole schedule, saved as `hts.json` (or `hts.csv`). The scripts read both formats.
- **Without web access**, ask the person to download it. Never classify to 10 digits from memory: statistical
  suffixes change every revision.
- The export holds the tariff lines, rates and footnotes. It doesn't hold the **Section and Chapter Notes**, the
  General Notes or the statistical notes. Those are in the chapter PDFs on the same site. Read the Notes of the
  chapters you are deciding between.
- **Revision**: the site names the current revision (for example "2026 Revision 3") on its front page. Note it in the
  report.

## CBP rulings (CROSS)

CBP's Customs Rulings Online Search System (CROSS, rulings.cbp.gov) holds New York (NY) and Headquarters (HQ)
classification rulings. They are US government works. A ruling binds CBP only for the person who asked and for goods
identical to those described. But rulings are the best guide to how CBP reads the schedule, and brokers expect them
to be cited.

1. **Find candidates.** Search CROSS with the product's deciding words (material, function, construction), as a
   person would on rulings.cbp.gov, or with a web search limited to the site (`site:rulings.cbp.gov` plus the words).
   Prefer recent rulings: older ones cite codes that may have changed.
2. **Fetch each one by number**, into a folder for that product:
   ```bash
   mkdir -p rulings/item1
   curl -L -o rulings/item1/N351518.json "rulings.cbp.gov/api/ruling/N351518"
   ```
   If the rulings are already saved in a file, one CROSS answer per line, search it instead:
   `python3 scripts/rulings.py search "cotton knit cardigan" --source rulings.jsonl --save rulings/item1`.
   If the API doesn't answer, save the ruling page's text as `rulings/N351518.txt`.
3. **Read them**: `python3 scripts/rulings.py rulings/` lists each ruling's date, status, codes and goods.
   `--vote` shows where the rulings in force agree (4, 6, 8 and 10 digits). Vote on one product's folder at a time,
   holding only rulings on matching goods.
4. **Use them properly.**
   - Follow precedent where the goods match on the facts that decide the heading. If you depart from it, say why
     (different material, function or construction).
   - A **revoked or modified** ruling doesn't count; read the ruling that replaced it.
   - Cite only rulings you fetched and read: `check_codes.py --rulings <folder with all of them>` checks that each cited ruling
     exists, names the same subheading and is in force.
   - A ruling's 10-digit code may be out of date. Match on 6 or 8 digits and take the current statistical suffix from
     the schedule.

Never invent a ruling number. If you couldn't search CROSS, say so, and leave `rulings` empty.

## Additional duties (Chapter 99)

The general (column 1) rate is not always the whole duty. Chapter 99 adds duties that depend on the **country of
origin** and the **date of entry**. Examples: Section 301 duties on many products of China; Section 232 duties on
steel, aluminum and copper and on articles made of them; and other measures that the President or Congress put in
place. Several changed during 2025 and 2026, and they keep changing.

- `check_codes.py` and `hts_search.py code` list the Chapter 99 provisions named in a line's footnotes, for example
  "See 9903.88.15". Those are the ones tied to that line. Others apply by country or by material and are not in the
  footnotes.
- Report the general rate and the footnoted provisions. Name the country of origin if you know it. Don't present a
  total duty as final: point the person to the current Chapter 99 and to CBP's guidance for the entry date, or to
  their broker.
- Special programs (the "Special" column: USMCA, GSP if in force, free trade agreements) need the goods to qualify
  under that program's rules of origin.

## Binding answers

- A **binding ruling** comes from CBP: an importer can request one through CBP's eRulings program (19 CFR Part 177).
  It usually takes about 30 days.
- A **licensed customs broker** can classify and file the entry.
- Getting it wrong can mean penalties for lack of reasonable care, and back duty. A wrong code already used on
  entries can be corrected through a post-summary correction or a prior disclosure; that is the broker's or
  lawyer's job.
- **Other agencies.** Classification doesn't cover other agencies' rules (FDA, USDA, CPSC, FCC, EPA, Fish and
  Wildlife). The worksheet flags products where they are likely ("other-agency").
