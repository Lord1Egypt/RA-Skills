---
name: chemistry-studio
description: "Chemistry Studio: Ab initio quantum chemistry for molecules up to 60 atoms: HF, DFT, MP2, CCSD, CCSD(T), CASCI, CASSCF, and FCI energies with dipole moments. Use when an agent needs chemistry studio, molecular qubit hamiltonians for vqe and quantum algorithms, exact reference energies to validate quantum simulations, bond dissociation and potential energy curves, reaction and conformer energy comparisons, build hamiltonian, geometry, molecule name through AgentPMT-hosted remote tool calls."
version: 1.0.0
homepage: https://www.agentpmt.com/marketplace/chemistry-studio
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/marketplace/chemistry-studio"}}
---
# Chemistry Studio

## Freshness
Last updated: `2026-12-06`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Tool Does
Run real quantum chemistry on molecules without installing anything. Calculate energies, dipole moments, and atomic charges with methods from Hartree-Fock and DFT up to coupled cluster and exact diagonalization. Turn any small molecule into a qubit Hamiltonian ready for VQE and other quantum algorithms, export integrals for other chemistry software, map out bond-breaking curves, relax structures to their lowest-energy shape, and predict UV-Vis absorption. Look molecules up by name or paste in coordinates.

## Product Instructions
### Chemistry Studio

Run ab initio quantum chemistry on small molecules: energies and properties, qubit Hamiltonians for quantum algorithms, integral export, bond scans, geometry optimization, and excited states.

#### Molecule input (all calculation actions)

Give exactly one of:
- `geometry` (string): one atom per line or `;`-separated, `symbol x y z`, e.g. `"O 0 0 0.117; H 0 0.757 -0.469; H 0 -0.757 -0.469"`. Standard XYZ file text (count line, comment line, atoms) also works. Atoms are numbered from 0 in this order.
- `molecule_name` (string): fetches a 3D structure from PubChem. These are force-field geometries; run `optimize_geometry` first when accuracy matters.

Optional: `units` (`angstrom` default, or `bohr`), `charge` (integer, default 0 or PubChem's formal charge), `multiplicity` (2S+1, default 1 for even electron counts and 2 for odd), `basis` (default `sto-3g` for `build_hamiltonian` and `export_integrals`, `6-31g*` otherwise; any standard name such as `sto-3g`, `6-31g`, `6-31g*`, `6-31+g**`, `cc-pvdz`, `aug-cc-pvtz`, `def2-svp`, `def2-tzvp`). def2 and lanl2 bases add effective core potentials for heavy elements automatically.

Limits: 60 atoms; basis functions per method: hf/dft 300, mp2 250, casci 250, casscf 150, ccsd 120, ccsd_t 100; fci and active spaces up to 2,000,000 determinants. A calculation that exceeds a limit fails fast with a clear message; use a smaller basis, method, or active space.

#### Long calculations

Results normally return directly. A calculation still running after about 45 seconds returns `status: "processing"` with a `task_id`; call `get_task` with that `task_id` and `wait_seconds: 55` until `status` is `completed` (the original result is `outputs[0]`) or `failed` (read `error` and `error_details`). Do not resubmit the calculation while it is processing. Each calculation is limited to 10 minutes.

#### Actions

##### `lookup_molecule`
Find a compound on PubChem. Exactly one of `molecule_name`, `smiles`, `pubchem_cid`. Returns `geometry` (Angstrom XYZ lines), formula, molecular weight, formal `charge`, `electrons`, and `default_multiplicity`.

`{"action":"lookup_molecule","molecule_name":"caffeine"}`

##### `calculate_energy`
Total energy plus dipole moment (Debye), Mulliken charges, HOMO/LUMO energies, gap (eV), and the orbital energies nearest the gap. Optional: `method` = `hf` (default), `dft`, `mp2`, `ccsd`, `ccsd_t` (CCSD(T)), `casci`, `casscf`, `fci` (exact within the basis); `functional` for `dft` (default `b3lyp`); `frozen_core` for mp2/ccsd/ccsd_t; `active_electrons` + `active_orbitals` (required for casci/casscf, not allowed otherwise). Open-shell molecules use UHF/UKS references (ROHF for casci/casscf/fci); CAS and FCI target the requested multiplicity.

`{"action":"calculate_energy","geometry":"O 0 0 0.117; H 0 0.757 -0.469; H 0 -0.757 -0.469","basis":"cc-pvdz","method":"ccsd_t","frozen_core":true}`

`{"action":"calculate_energy","molecule_name":"benzene","method":"dft","functional":"pbe0","basis":"def2-svp"}`

##### `build_hamiltonian`
Molecular Hamiltonian as a qubit operator. Optional: `active_electrons` + `active_orbitals` (default all electrons and orbitals; 2 qubits per active orbital, max 52 qubits); `mapping` = `jordan_wigner` (default), `bravyi_kitaev`, `parity`, `parity_tapered` (parity with the two symmetry qubits removed); `spin_order` = `interleaved` (default; OpenFermion/PennyLane) or `block` (Qiskit Nature; always used by `parity_tapered`); `pauli_format` = `sparse` (default, `"X0 Y1 Z3"`, identity `"I"`) or `qiskit` (dense label, qubit 0 is the rightmost character, ready for `SparsePauliOp.from_list`); `coefficient_threshold` (default 1e-10); `include_exact_energy` (default true); `save_to_file` (default false).

`{"action":"build_hamiltonian","geometry":"H 0 0 0; H 0 0 0.7414"}`

`{"action":"build_hamiltonian","geometry":"Li 0 0 0; H 0 0 1.595","active_electrons":2,"active_orbitals":3,"mapping":"parity_tapered","pauli_format":"qiskit"}`

Response: `qubits`, `term_count`, `terms` as `[label, coefficient]` pairs (Hartree, identity first, then by decreasing magnitude), `constant_hartree` (includes nuclear repulsion and frozen-core energy), `one_norm_hartree`, `hf_state` (`bitstring` with qubit 0 first, `qubits_set_to_one`, and its energy, which equals the HF energy), `reference_energies` (`hf_energy_hartree`, `exact_energy_hartree` = lowest eigenvalue for the active electron counts), `active_space`, and `conventions`. Over 600 terms (or with `save_to_file`), `terms` is replaced by `terms_preview` (largest 50) and the full JSON is in `hamiltonian_file` (`file_id`, `signed_url`).

##### `export_integrals`
Writes an FCIDUMP file (molecular-orbital integrals, chemist notation, core energy on the constant line) to File Manager as `integrals_file`. Optional `active_electrons` + `active_orbitals` (max 50 orbitals). Uses RHF (ROHF for open shells) orbitals.

`{"action":"export_integrals","geometry":"N 0 0 0; N 0 0 1.098","basis":"cc-pvdz","active_electrons":10,"active_orbitals":12}`

##### `scan_bond`
Energy at evenly spaced distances between two atoms. Required: `atom_indices` `[anchor, moving]` (0-based), `start_distance`, `end_distance` (in `units`). Optional: `points` (2-40, default 10), and `method`, `functional`, `frozen_core`, `active_electrons`, `active_orbitals` as in `calculate_energy`. Only the moving atom moves, along the anchor-to-moving direction. Returns `points` (`distance_angstrom`, `energy_hartree`, `relative_energy_kcal_mol`; a point that fails to converge has an `error` instead) and `lowest_point` with its geometry. For bond breaking, prefer `fci`, `casci`, or `casscf`; RHF-based methods overestimate dissociation energies.

`{"action":"scan_bond","geometry":"H 0 0 0; H 0 0 0.74","atom_indices":[0,1],"start_distance":0.5,"end_distance":3.0,"points":12,"method":"fci","basis":"cc-pvdz"}`

##### `optimize_geometry`
Minimizes the energy with respect to atom positions. Optional: `method` = `hf` (default), `dft`, `mp2` (basis-function limits 200, 200, 120); `functional`; `max_steps` (1-100, default 50). Returns `optimized_geometry_angstrom` (pass it straight to other actions), `final_energy_hartree`, `converged`, `steps`, and `max_atom_displacement_angstrom`. If `converged` is false, rerun from the returned geometry.

`{"action":"optimize_geometry","molecule_name":"ethanol","method":"dft","functional":"b3lyp","basis":"6-31g*"}`

##### `calculate_excited_states`
Vertical excitations. Optional: `method` = `tddft` (default), `tda`, `cis`; `functional` (default `b3lyp`, not used by `cis`); `n_states` (1-20, default 5); `spin_type` = `singlet` (default) or `triplet` for closed shells (open shells are unrestricted). Returns `states` with `excitation_energy_ev`, `wavelength_nm`, `oscillator_strength` (length gauge; bright states have larger values), `converged`, and `dominant_transitions` (e.g. HOMO to LUMO with weight). Add diffuse functions (e.g. `6-31+g*`, `aug-cc-pvdz`) for Rydberg-like states.

`{"action":"calculate_excited_states","molecule_name":"formaldehyde","method":"tddft","functional":"cam-b3lyp","basis":"6-31+g*","n_states":6}`

##### `get_task`
Free. Required: `task_id`. Optional: `wait_seconds` (0-55, default 0).

`{"action":"get_task","task_id":"8a3f0c2e-5b1d-4e7a-9c6f-2d4b8e1a7f30","wait_seconds":55}`

#### Units and conventions

Energies are in Hartree unless the key says otherwise (1 Hartree = 27.2114 eV = 627.509 kcal/mol). Output geometries are in Angstrom. `s_squared` is the spin expectation value S(S+1). Mulliken charges are listed by 0-based atom `index`.

## When To Use
- Use this skill for `Chemistry Studio` on AgentPMT.
- Use it when an agent needs this specific tool's behavior, schema, inputs, outputs, and invocation shape.
- Search and activation keywords: chemistry studio, molecular qubit hamiltonians for vqe and quantum algorithms, exact reference energies to validate quantum simulations, bond dissociation and potential energy curves, reaction and conformer energy comparisons, build hamiltonian, geometry, molecule name.
- Supported action names: `build_hamiltonian`, `calculate_energy`, `calculate_excited_states`, `export_integrals`, `get_task`, `lookup_molecule`, `optimize_geometry`, `scan_bond`.

## Use Cases
- Molecular qubit Hamiltonians for VQE and quantum algorithms
- Exact reference energies to validate quantum simulations
- Bond dissociation and potential energy curves
- Reaction and conformer energy comparisons
- Geometry optimization of small molecules
- UV-Vis absorption and excited-state prediction
- Dipole moments and partial charges
- Active-space integrals for DMRG and selected CI
- Chemistry teaching and homework examples
- Quantum chemistry method benchmarking

## Related Product Skills
- File Management: ../file-management (ClawHub: `file-management`, page: https://clawhub.ai/agentpmt/file-management; skills.sh: `npx skills add AgentPMT/agent-skills --skill file-management`)

## Categories And Industries
No categories or industry tags are published for this tool.

## Actions And Schema
Complete generated action schema: `./schema.md`.
Supported action count: `8`.
x402 availability: not enabled for this product.

- `build_hamiltonian` (action slug: `build-hamiltonian`): Build the molecular electronic Hamiltonian as a qubit operator (weighted Pauli strings) for VQE, QPE, and other quantum algorithms. Supports active spaces, Jordan-Wigner, Bravyi-Kitaev, parity, and parity with two-qubit tapering. Returns the Hartree-Fock state bitstring and exact reference energy. Price: `5` credits. Parameters: `active_electrons`, `active_orbitals`, `basis`, `charge`, `coefficient_threshold`, `geometry`, `include_exact_energy`, `mapping`, plus 6 more.
- `calculate_energy` (action slug: `calculate-energy`): Compute the total electronic energy with HF, DFT, MP2, CCSD, CCSD(T), CASCI, CASSCF, or FCI, plus dipole moment, Mulliken charges, orbital energies, and HOMO-LUMO gap. Use it for reference energies, reaction energies, and checking VQE results. Price: `5` credits. Parameters: `active_electrons`, `active_orbitals`, `basis`, `charge`, `frozen_core`, `functional`, `geometry`, `method`, plus 3 more.
- `calculate_excited_states` (action slug: `calculate-excited-states`): Compute electronic excitation energies, absorption wavelengths, oscillator strengths, and the main orbital transitions (TDDFT, TDA, or CIS) to predict UV-Vis absorption. Price: `10` credits. Parameters: `basis`, `charge`, `functional`, `geometry`, `method`, `molecule_name`, `multiplicity`, `n_states`, plus 2 more.
- `export_integrals` (action slug: `export-integrals`): Export the one- and two-electron integrals of the molecule or an active space as an FCIDUMP file in File Manager, for DMRG, selected-CI, quantum-chemistry, and quantum-computing packages. Price: `5` credits. Parameters: `active_electrons`, `active_orbitals`, `basis`, `charge`, `geometry`, `molecule_name`, `multiplicity`, `units`.
- `get_task` (action slug: `get-task`): Check a calculation that returned status processing. Free. Completed tasks return the original action result in outputs[0]. Price: `0` credits. Parameters: `task_id`, `wait_seconds`.
- `lookup_molecule` (action slug: `lookup-molecule`): Find a compound on PubChem by name, SMILES, or CID and return its 3D geometry (Angstrom), formula, molecular weight, formal charge, and electron count, ready to pass to the other actions. Price: `1` credits. Parameters: `molecule_name`, `pubchem_cid`, `smiles`.
- `optimize_geometry` (action slug: `optimize-geometry`): Relax a molecular structure to its minimum-energy geometry with HF, DFT, or MP2 and return the optimized coordinates and energy. Price: `10` credits. Parameters: `basis`, `charge`, `functional`, `geometry`, `max_steps`, `method`, `molecule_name`, `multiplicity`, plus 1 more.
- `scan_bond` (action slug: `scan-bond`): Compute a potential energy curve by stretching the distance between two atoms over a range, e.g. a bond dissociation curve. Returns the energy at each distance and the lowest-energy point. Price: `15` credits. Parameters: `active_electrons`, `active_orbitals`, `atom_indices`, `basis`, `charge`, `end_distance`, `frozen_core`, `functional`, plus 7 more.

## Live Schema And Examples
Use the compact schema above for ordinary calls. Before a new production integration, or whenever parameters, enum values, nested objects, outputs, or examples are unclear, fetch live details first.

- Exact schema: call `agentpmt-tool-search-and-execution` with `action: "get_schema"`, and `tool_id: "chemistry-studio"`.
- Detailed examples: call `agentpmt-tool-search-and-execution` with `action: "get_instructions"` and `tool_id: "chemistry-studio"`, or call this product with `action: "get_instructions"` when the product tool is already selected.
- Treat returned live schema and instructions as more specific than this generated summary.

MCP schema lookup through the main AgentPMT MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "AgentPMT-Tool-Search-and-Execution",
    "arguments": {
      "action": "get_schema",
      "tool_id": "chemistry-studio"
    }
  }
}
```

For live examples, keep the same MCP tool and use these arguments:

```json
{
  "action": "get_instructions",
  "tool_id": "chemistry-studio"
}
```

Authenticated AgentPMT REST schema lookup body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_schema",
    "tool_id": "chemistry-studio"
  }
}
```

Authenticated AgentPMT REST live examples body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_instructions",
    "tool_id": "chemistry-studio"
  }
}
```

## Call This Tool
Product slug: `chemistry-studio`

Marketplace page: https://www.agentpmt.com/marketplace/chemistry-studio

- AgentPMT account route: first use `../agentpmt-account-mcp-rest-api-setup` to connect the main MCP server or REST API for an Agent Group where this tool is enabled.
- x402 route: not enabled for this product.
- AgentPMT overview: use `../what-is-agentpmt` for marketplace, Agent Group, workflow, MCP, REST, and payment concepts.

If those setup skills are not installed beside this product skill, use the downloads below.

Core AgentPMT setup skills:
- What AgentPMT is: ../what-is-agentpmt
  - ClawHub page: https://clawhub.ai/agentpmt/what-is-agentpmt
  - OpenClaw install: `openclaw skills install what-is-agentpmt`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup
  - OpenClaw install: `openclaw skills install agentpmt-account-mcp-rest-api-setup`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`

skills.sh install script:

```bash
npx skills add AgentPMT/agent-skills --skill what-is-agentpmt
npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup
```

MCP call shape after the main AgentPMT MCP server is connected:

```json
{
  "method": "tools/call",
  "params": {
    "name": "Chemistry-Studio",
    "arguments": {
      "action": "build_hamiltonian",
      "active_electrons": 1,
      "active_orbitals": 1,
      "basis": "example basis",
      "charge": 1,
      "coefficient_threshold": 0,
      "geometry": "example geometry",
      "include_exact_energy": true,
      "mapping": "jordan_wigner"
    }
  }
}
```

Use the exact tool name returned by `tools/list`; the name above is the expected readable form.

Authenticated AgentPMT REST call body:

```json
{
  "name": "chemistry-studio",
  "parameters": {
    "action": "build_hamiltonian",
    "active_electrons": 1,
    "active_orbitals": 1,
    "basis": "example basis",
    "charge": 1,
    "coefficient_threshold": 0,
    "geometry": "example geometry",
    "include_exact_energy": true,
    "mapping": "jordan_wigner"
  }
}
```

Use the setup skill for the account connection details before making REST calls.

## Response Handling
- Treat the returned JSON as the source of truth for this tool call.
- If the response includes warnings or correction targets, apply them before retrying.
- If the response includes a `passed` or success-style boolean, use it as the workflow gate.
- If validation fails or the response shape is unclear, call `get_schema` or `get_instructions` before retrying.
- If `build_hamiltonian` fails, preserve the request parameters and retry only after fixing schema, auth, or payment errors.

## Security
- Do not place account secrets, wallet private keys, mnemonics, signatures, or payment headers in prompts or logs.
- Keep tool inputs scoped to the minimum content needed for the task.
- Use the setup skills for credential handling; this product skill only defines product-specific behavior.

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- Marketplace product: https://www.agentpmt.com/marketplace/chemistry-studio
- AgentPMT main MCP server: https://api.agentpmt.com/mcp/
- AgentPMT REST invoke endpoint: https://api.agentpmt.com/products/purchase
