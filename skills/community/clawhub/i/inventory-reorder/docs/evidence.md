# Evidence - demand and lane - 2026-11-12

## Demand

- IHL Group 2026 Inventory Distortion Study: out-of-stocks and
  overstocks cost retailers worldwide about $1.7 trillion a year, about
  6.2% of global retail sales. Out-of-stocks are 65.6% of that cost
  (about $1.2 trillion), overstocks 34.4%. Four agreeing secondary
  sources checked 2026-11-12: Retail Insight Network, the PACX white
  paper (citing ihlservices.com), dokan.co, korppi.ai.
- IHL 2023 split (older, dated): $1.77 trillion total, $1.2 trillion
  out-of-stocks, $562 billion overstocks. The 2015 $1.75 trillion figure
  counts three things (overstocks $471.9bn + out-of-stocks $634.1bn +
  preventable returns $642.6bn) and must never be mixed with the
  two-part figures.
- DeHoratius and Raman, Management Science 2008: 65% of nearly 370,000
  inventory records inaccurate across 37 stores of one retailer.
- Katana 2026 (375 brands): the typical brand loses about $21,000 a
  year to stockouts on its best sellers; 59% of stockouts hit a product
  that had already run out earlier the same year. Caveat: Katana sells
  inventory software and the methodology sits behind a download form.
  Quoted only with the caveat.

## Lane - GitHub (checked 2026-11-12)

Method: GitHub API repo search plus CODE search for SKILL.md contents.
Repo search "inventory reorder alert claude skill": 0 results. Code
search "inventory reorder in:path SKILL.md": 12 hits. Every hit is a
prompt-only SKILL.md file. None has a script. None has tests.

1. OneWave-AI/claude-skills `inventory-reorder-planner` - read in full.
   Closest in function: same inputs, same outputs (reorder-plan.csv
   purchase list, dead-stock report, ABC classes, velocity from
   in-stock days, seasonality only where shown). Prompt-only.
2. Leooooooow/Awesome-eCommerce-Skills `inventory-reorder-calculator` -
   read in full. Single-SKU estimate, assumptions table. Prompt-only.
3. Fully-Powered-AI/ecommerce-workflow-templates `inventory-reorder-plan`
   - head read. Workflow template (TEMPLATE.md + EXAMPLE.md), draft POs
   per supplier. Prompt-only.
4. SamoTech/skills-tree `inventory-reordering` - head read. Prompt-only.
5. zidsa/maharat-skills `plan-inventory-reorder` - head read. Same job
   in Arabic. Prompt-only.
6. Eli-yu-first/skillshub `Inventory-Reorder-Calculator` - head read.
   Tool type with a temperature parameter: LLM-based. Prompt-only.
7. gabrielmoreira/agent-skills-mirror - a mirror of jeremylongworth
   AgentLogistics `calculate-reorder-point`. Single-item threshold.
   Prompt-only.
8. energelpen/1010-Chengdu-Hackathon `inventory-reorder` - head read.
   Prompt-only, JSON schema + example.
9. ticoteam/tico `compute-a-reorder-point` - head read. Single item.
   Prompt-only. Source of this skill's max-minus-average safety stock
   fallback.
10. TheSkibidi1712/CafeChain `inventory-reorder-explanation` - head
    read. An explanation layer only, explicitly not a calculator.
11. Shixuuu/grokbot-pi-templates `shopify-inventory-and-reorder` - head
    read. Shopify bot cues. Prompt-only.
12. bg-szy/TOP-SKILLS `inventory-reorder-planner` - 404 on main
    (moved); a bundle copy, same pattern.

## Lane - Agensi (direct site search, 2026-11-12)

- "Inventory Supply Chain Risk Analyst", $11: a framework. ROP and
  safety stock formulas, CSV/Markdown input, analysis and stress
  testing. No script mentioned.
- "Price and Inventory Watcher", $24: monitors URLs or store inventory
  and alerts on price drops and restocks. A watcher, not a reorder plan.
- No standalone tested script skill on either side.

## The honest difference

The lane is NOT empty. The difference is deterministic, tested code
versus LLM judgment: the same numbers in, the same plan out, every
time, free and local. Same differentiation pattern as no-show-reducer
versus the SkillMedev prompt-only playbook, which the user accepted on
2026-11-12. The README states this plainly and names the closest
incumbent.
