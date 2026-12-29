# Worked example (invented)

Everything here is invented to show the method. The firm, the contractor and every figure are fictional. The figures are internally consistent and were checked in code.

## The situation

An electrical contractor is quoting a small parts distributor to replace the lighting in its warehouse. The owner sent last year's electricity bills and will make the decision. The warehouse has 160 old fluorescent fittings, on about 14 hours a day, six days a week. Lighting used about 120,000 kWh last year, about £30,000 at the 25p per kWh on the owner's bills. A one-week sensor survey found the lights on in empty aisles for about a third of those hours. Only a third of the floor has roof lights, which matters for daylight dimming. The firm is VAT-registered and reclaims VAT, so prices are shown before VAT, the way it pays them. Installation takes three weeks, and savings are counted from the month after.

## Step 1. The brief

- Reader and decision. The owner, who decides whether to go ahead and which option.
- Big Idea. LED fittings with motion sensors should cut the warehouse's lighting electricity by 60 to 73%, and the £26,000 cost pays back within 18 months even in the low case.
- What they must believe. Most of the saving comes from the fittings and from switching off empty aisles, without changing how the warehouse works.
- The one action. Reply naming an option, or sign the acceptance line, within 30 days.
- Type. Decision document. The bill analysis and the sensor survey go in a short appendix after the decision pages.

## Step 2. The storyline (dot-dash)

- LED lighting with motion sensors should cut your lighting electricity by 60 to 73% and pay back within 18 months.
  - Lighting used about 120,000 kWh last year, about £30,000 (appendix, page 4).
  - The lights are on in empty aisles for about a third of their hours (sensor survey, appendix, page 4).
  - It costs £26,000 before VAT and pays for itself once it has saved 104,000 kWh, about 16 months at the expected rate.
- LED with sensors pays back fastest of the three options in every case we modelled.
  - Paybacks of 18, 16 and 15 months in the low, expected and high cases, against 19, 17 and 16 for fittings alone and 21, 19 and 17 with daylight dimming.
  - Daylight dimming only helps the third of the floor that has roof lights.
- Reply within 30 days and installation can start the following month.
  - Installation takes three weeks, with one aisle closed at a time.

Read the dots alone. They tell the whole story, so the storyline is ready for layout. Each dot becomes one page title, and its dashes become the evidence on that page.

## Step 3. The page plan

1. The decision. Title "LED lighting with motion sensors should cut your lighting electricity by 60 to 73% and pay back within 18 months". Under it, one sentence each for where they are (about £30,000 of lighting electricity last year, a third of it in empty aisles, with a small line chart of kWh by month), what they get and by when (savings of £18,000 to £22,000 a year from the month after a three-week installation), what it costs (£26,000 before VAT, which pays for itself once it has saved 104,000 kWh, about 16 months at the expected rate), and the next step (reply naming an option within 30 days). A line pointing to the appendix on page 4.
2. The options. Title "LED with sensors pays back fastest of the three options in every case we modelled". The options table below, then one break-even line per option and the assumptions, both at body size.
3. What happens next. Title "Reply within 30 days and installation can start the following month". Three steps, what's included and not, payment terms, one way to accept.
4. Appendix. Last year's bills by month and the sensor survey. The appendix sits outside the three-page budget.

## Step 4. The options table (page 2)

| | LED fittings | LED with motion sensors (recommended) | LED, sensors and daylight dimming |
|---|---:|---:|---:|
| Electricity saved a year, low, expected, high (thousand kWh) | 54, 60, 66 | 72, 80, 88 | 76, 86, 94 |
| Saving a year, low, expected, high (£) | 13,500, 15,000, 16,500 | 18,000, 20,000, 22,000 | 19,000, 21,500, 23,500 |
| Pays back within (months), low, expected, high | 19, 17, 16 | 18, 16, 15 | 21, 19, 17 |
| First year of savings after the cost, low, expected, high (£) | -7,500, -6,000, -4,500 | -8,000, -6,000, -4,000 | -14,000, -11,500, -9,500 |
| Five-year saving after the cost, low, expected, high (£) | 46,500, 54,000, 61,500 | 64,000, 74,000, 84,000 | 62,000, 74,500, 84,500 |
| Installed price, before VAT (£) | 21,000 | 26,000 | 33,000 |

Outcomes sit above the price so the price is never read alone, and units sit in the row labels rather than in every cell (the table rules in `showing-data.md`).

The recommended column carries a one-line reason. "Recommended because it pays back fastest in every case, and daylight dimming only helps the third of the floor that has roof lights." Two rows need that reason. Over five years the dimming option comes out about level in the expected and high cases, and in the first year the fittings-only option is level in the expected case and slightly ahead in the low case. A reader who sees an equal or better figure with no explanation will ask, so the page answers first.

Directly under the table, at body size, the break-even line. "Each option pays for itself once it has saved its price in electricity, 84,000 kWh for LED fittings (about 17 months), 104,000 kWh with sensors (about 16) and 132,000 kWh with daylight dimming (about 19)." Then the assumptions. "Savings are valued at the 25p per kWh before VAT on your bills. If your price rises, the savings rise with it. Paybacks are rounded up to the next whole month and counted from the month after installation."

The contractor's own sanity check stays out of the document. Over five years the expected saving is just under four times the cost. That is short of the tenfold some value-pricing writers aim for, but every case pays back well inside the fittings' life, so the option stands at this price.

## What the checks caught in the first draft

- Page 2 was titled "Pricing" and page 3 "Next steps". The lint flagged both as TOPIC, and the headline test read as a table of contents rather than a story. Both now state their point.
- The first chart put monthly kWh and the electricity price on one chart with two y-axes, so the lines crossed at a point that meant nothing. It became one line chart of kWh by month, and the price moved into a sentence.
- Page 1 said the recommended option pays back in about 16 months and page 2 said 15, because one figure had been rounded down. Paybacks are now rounded up everywhere, computed from one script and read back from the rendered pages.
