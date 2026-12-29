---
name: capital-equipment
description: "CapNetEq research tools over MCP: 33 calculators for field geochemistry and XRF (assay units, XRF QA/QC, pXRF vs lab, drill intercepts, acid-base screening), XRD and NIR/SWIR (Bragg, Scherrer, pattern and spectrum analysis, X-ray absorption, structure factors, gold sampling), soil and rock (sieve analysis, USCS/AASHTO classification, Proctor, RMR/Q/GSI) and rheometer data (amplitude sweep, LAOS, master curves, Maxwell fit, wall slip, asphalt PG grading) and the lab bench (centrifugation, spectrophotometry, microscopy, flow cytometry, viscosity, depreciation), plus a search of an index of research instruments. Free, read-only, no sign-in."
homepage: https://capneteq.com/mcp
metadata: {"openclaw": {"emoji": "🔬", "requires": {"env": []}, "homepage": "https://capneteq.com/mcp"}}
---

# 🔬 CapNetEq research tools

Thirty-four free, read-only tools from [CapNetEq](https://capneteq.com), served at the
remote MCP endpoint `https://capneteq.com/api/mcp` (Streamable HTTP, no sign-in).
The current list is always at https://capneteq.com/mcp and in `tools/list`.

## When to use

**Field geochemistry and XRF**
- "What is 0.25 oz/ton in g/t?", "6.9% Fe2O3 as Fe?" → `geochem_unit_converter`
- A handheld XRF CSV export and a question about precision, blanks, repeats, drift or standard recovery → `xrf_results_checker`
- Handheld XRF readings and lab assays of the same samples → `pxrf_vs_lab`
- "XRD says 12% pyrite; does the XRF chemistry allow it?" → `mineral_cross_check`
- Sulfur by XRF and carbonates by XRD, and a question about acid drainage risk → `acid_base_accounting` (a screen, not the laboratory test)
- A hole's from/to/grade table and a cut-off → `drill_intercept_calculator`
- The user's own purchase price, rental rates and days of use for a handheld XRF → `xrf_rent_vs_buy` (it holds no prices: ask the user for theirs)

**XRD, X-ray and NIR / SWIR**
- Oxide to element, detection limit against count time, how many readings a field program needs, CRM or duplicate checks → `xrf_calculator`
- "What 2θ is d = 3.34 Å with a cobalt tube?", crystallite size from a peak width → `xrd_calculator`
- A powder pattern pasted as two columns (2θ, intensity) → `xrd_pattern_analyzer` (ask what the material is; one pattern per call, up to 10,000 points)
- "Will this powder absorb too much in a 0.5 mm capillary with Mo radiation?" → `xray_absorption_calculator`
- "Why is the (100) of halite absent?", the powder lines of a structure → `structure_factor_calculator`
- A band position in nm and what it means, nm to cm⁻¹ → `nir_swir_calculator`
- One reflectance spectrum, 350–2500 nm, pasted as text → `nir_swir_analyzer` (one spectrum per call)
- Sample mass for coarse gold, grade from a pan count, ppb to oz/ton → `gold_sampling_calculator`

**Soil and rock**
- Masses caught on each sieve → `sieve_analysis_calculator`
- Percent passing and Atterberg limits → `soil_classification_calculator`
- Proctor test points, with or without a field density test → `proctor_compaction_checker`
- A description of a rock mass and its joints → `rock_mass_classification_calculator`

**Rheometer data** (pasted exports)
- Amplitude sweep → `amplitude_sweep_analyzer`; one LAOS waveform → `laos_analyzer`
- Frequency sweeps at several temperatures → `master_curve_builder`; one frequency sweep → `generalized_maxwell_fit`
- Flow curves at two or three gaps or dies → `wall_slip_correction`
- "Is this point inside what the rheometer can measure?" → `measurement_window_checker`
- Interfacial shear rheology → `boussinesq_number_calculator`
- DSR, BBR or MSCR results for an asphalt binder → `asphalt_pg_grading_calculator`

**Lab bench**
- RPM to × g for a rotor → `centrifugation_calculator`
- Concentration from an absorbance → `spectrophotometry_calculator`
- Resolution of an objective, field of view, pixel size → `microscopy_calculator`
- Stain index, cells per µL, antibody volumes → `flow_cytometry_calculator`
- cP to Pa·s, shear rate, Reynolds number → `rheology_calculator`
- Book value of an instrument from the user's own purchase price, life and date → `depreciation_calculator` (it holds no prices: ask the user for theirs)

Most calculators take a `mode` and then that mode's inputs; a call with only the
mode comes back listing what is needed.

**Finding an instrument**
- "Where is there a Titan Krios?", "Orbitrap near Toronto" → `search_equipment`. It returns the instrument, its facility and place, and its page. It does not book, price or show availability: send the user to the facility through the page.

Each answer has the same numbers as the tool's page on capneteq.com and ends with
a link to it. Missing input comes back as an error that says what is needed: ask
the user for it rather than guessing.

## Setup

Connect the server once, then check it:

```bash
openclaw mcp add capneteq \
  --url https://capneteq.com/api/mcp \
  --transport streamable-http
openclaw mcp doctor capneteq --probe
```

Or in config (`mcp.servers`):

```json5
{
  mcp: {
    servers: {
      capneteq: {
        url: "https://capneteq.com/api/mcp",
        transport: "streamable-http",
        enabled: true,
      },
    },
  },
}
```

No sign-in or headers are needed.

Without MCP configuration, the endpoint also answers plain JSON-RPC over HTTPS:

```bash
curl -s https://capneteq.com/api/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"geochem_unit_converter","arguments":{"value":0.25,"from":"ozst","to":"gt"}}}'
```

## Limits and privacy

Free and read-only. Nothing you send to a tool is stored: the server logs the
kind of request, tool name, client, status and duration, and the hosting keeps
standard request logs (time, IP address, user agent, address, status, sizes);
all are kept for 30 days. 30 requests a minute per IP (going over blocks that IP
for 10 minutes), 256 KB per request (1,024 KB for `pxrf_vs_lab`, 512 KB for
`xrd_pattern_analyzer`), 2,000 rows per pasted table (2,500 lines for a NIR /
SWIR spectrum, 10,000 points for an XRD pattern), 25 search results.
