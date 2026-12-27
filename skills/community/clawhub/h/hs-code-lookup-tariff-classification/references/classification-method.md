# How to classify: the General Rules and the usual traps

The legal order is fixed. Work through it in this order and write down each step, because the reasoning is what a
broker or CBP will check.

## The General Rules of Interpretation (GRI), in plain words

1. **GRI 1.** Classify by the terms of the headings and the Section and Chapter Notes. Section, chapter and
   sub-chapter titles are only for reference. Most products are settled here. Read the Notes for the chapter
   (they are in the HTSUS chapter PDFs on hts.usitc.gov, not in the data export) before choosing.
2. **GRI 2(a).** An incomplete, unfinished, unassembled or disassembled article goes where the finished article goes,
   if it already has the essential character of the finished one.
   **GRI 2(b).** A heading for a material includes mixtures and combinations of it with other materials. Goods of
   more than one material then go to GRI 3.
3. **GRI 3**, when two or more headings could apply:
   - (a) the heading with the most specific description wins. But when each heading names only part of the
     materials or of the items in a set, they count as equally specific.
   - (b) mixtures, composite goods and **retail sets** go by the material or component that gives them their
     **essential character**. Weigh what the buyer is paying for, the item's role in use, and bulk, value and weight.
     A retail set is goods from different headings, put up together for one need or activity, and packed to be
     sold to the user without repacking.
   - (c) if (a) and (b) don't settle it, the heading that comes last in numerical order.
4. **GRI 4.** Goods that no heading covers go to the heading for the goods they are most akin to.
5. **GRI 5.** Cases made for a specific article (camera cases, instrument cases, jewelry boxes), and normal packing,
   go with the goods. A case that gives the whole its essential character, or packing clearly made for repeated
   use, doesn't follow this rule.
6. **GRI 6.** Subheadings are compared only with subheadings at the same level, using the same rules and the
   subheading Notes. Then choose the 8-digit rate line and the 10-digit statistical suffix the same way.

**Additional U.S. Rules of Interpretation.** These also apply:
- where a heading is controlled by use, the principal use of goods of that kind in the US decides;
- where actual use decides, the goods must actually be used that way;
- a provision for parts of an article covers products used solely or principally as a part of it, but a heading
  that names the part itself wins.

## Facts that decide headings (ask for them before asserting a code)

- **What it is and what it does.** The function decides most machinery, electrical and instrument headings.
- **Material, by weight.** For textiles, the fibre that predominates by weight decides. "Man-made fibers" covers
  synthetic (polyester, nylon, acrylic, spandex) and artificial (rayon, viscose, modal, lyocell) fibres. For other
  goods, the material of the article, or of its essential-character part.
- **Knitted or not.** Chapter 61 is knitted or crocheted garments. Chapter 62 is garments that aren't knitted
  (woven). Jersey, fleece and rib are knits. Denim, poplin, twill, oxford and canvas are woven.
- **Men's or women's.** Garments that can't be identified as men's/boys' or women's/girls' are classified as
  women's/girls' (Chapters 61 and 62 Notes). Babies' garments have their own headings (6111, 6209).
- **Footwear.** The upper's material is judged by its external surface area (including accessories). The outer
  sole's material is the one with the greatest area in contact with the ground. After that: covering the ankle,
  sports or work use, value per pair and who it is for.
- **Bags and cases (4202).** The material of the outer surface decides the subheading.
- **Parts (Section XVI, Chapters 84 and 85).** A part that is itself a good named in a heading goes there. Otherwise,
  a part suitable solely or principally for one machine goes with that machine. Otherwise it goes to the general
  parts headings (8487, 8548). "Parts of general use" (screws, bolts, springs, chains) stay in their own headings
  (Section XV Note 2) and never count as parts of a machine.
- **Value bands.** Glassware, footwear, knives and others split by unit value. Use the transaction value per unit.
- **Who it is for.** Toys and children's products have statistical lines by age.

## Traps: where CBP's practice differs from a plain reading

Check these against current rulings before relying on them, because CBP's position can change.
- **Touchscreen monitors** made for use with computers: CBP has treated many as input/output units of 8471 (8471.60),
  not monitors of 8528. Plain monitors that directly connect to a computer are 8528.52.
- **Costumes.** Flimsy, non-durable costumes, worn for an occasion and not as everyday clothing, are festive articles
  (9505). Well-made, durable costumes are wearing apparel (Chapters 61 and 62).
- **Office and school supplies of plastics** (desk sets, tape on dispensers, organizers): 3926.10.
- **Vacuum-insulated bottles and flasks**: 9617, not tableware of steel (7323) or plastics (3924). A single-wall bottle
  goes by its material.
- **Lamps.** Luminaires and lamps are 9405 (the lines for fittings designed for LED sources only are 9405.11, .21, .31
  and .41). Bulbs and LED lamps (light sources) are 8539.
- **Chargers and power adapters**: static converters, 8504.40. **Power banks**: lithium-ion accumulators, 8507.60.
  **Cables fitted with connectors**: 8544.42.
- **Headphones and earbuds** (even wireless): 8518.30. **Bluetooth speakers**: 8518.21, 8518.22 or 8518.29. A speaker with a
  radio is 8527. **Smartwatches** that communicate: 8517.62.
- **Gift sets.** Decide whether it is really a retail set (GRI 3(b)) and which item gives the essential character.
  Food in a set often has its own rules, and other agencies (FDA) apply.
- **Imitation jewelry (7117)** is base metal, plated or not. Precious-metal jewelry is 7113. "Gold-tone" is not gold.
- **Parts and accessories**: an accessory that adds a function, but isn't needed for the machine to work, is often
  not a "part".
- **Chapter 98 and 99** are never the product's classification. Chapter 98 is special provisions (US goods returned,
  samples, repairs). Chapter 99 is temporary changes and additional duties, reported in addition to the Chapter
  1 to 97 code.

## Confidence

- **High**: GRI 1 settles the heading clearly, the deciding facts are known, and in-force rulings on matching goods
  agree.
- **Medium**: the heading is clear but a subheading fact is assumed (fibre share, value, gender), or there is no
  matching precedent.
- **Low**: two headings are arguable, precedent is split, or a deciding fact is missing. Don't present one code as the
  answer: give the best code and the alternatives, what decides between them, and the question for the broker. In
  a worksheet, the best code goes in `code` and the alternatives in `reasoning`.
