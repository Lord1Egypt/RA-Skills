# Chemistry Studio Schema

This generated reference belongs to the adjacent `SKILL.md`. Use it for exact action names, action slugs, parameter summaries, sample parameters, and generated JSON parameter schemas.

Product slug: `chemistry-studio`

x402 availability: not enabled for this product.

## `build_hamiltonian`

Action slug: `build-hamiltonian`

Price: `5` credits

Build the molecular electronic Hamiltonian as a qubit operator (weighted Pauli strings) for VQE, QPE, and other quantum algorithms. Supports active spaces, Jordan-Wigner, Bravyi-Kitaev, parity, and parity with two-qubit tapering. Returns the Hartree-Fock state bitstring and exact reference energy.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `active_electrons` | `integer` | no | Active-space electrons; the rest are frozen core. Default: all electrons and orbitals. |
| `active_orbitals` | `integer` | no | Active-space spatial orbitals above the core. Default: all electrons and orbitals. |
| `basis` | `string` | no | Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default sto-3g. |
| `charge` | `integer` | no | Net charge. Default 0 (PubChem's formal charge for molecule_name). |
| `coefficient_threshold` | `number` | no | Drop terms with smaller \|coefficient\| (Hartree). Default 1e-10. |
| `geometry` | `string` | no | 'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name. |
| `include_exact_energy` | `boolean` | no | Also compute the exact active-space ground-state energy when feasible. Default true. |
| `mapping` | `string` | no | Fermion-to-qubit mapping; parity_tapered removes 2 symmetry qubits. Default jordan_wigner. |
| `molecule_name` | `string` | no | Compound name; fetches a 3D structure from PubChem. |
| `multiplicity` | `integer` | no | 2S+1. Default 1 for even electron counts, 2 for odd. |
| `pauli_format` | `string` | no | sparse ('X0 Y1 Z3') or qiskit (dense label, qubit 0 rightmost). Default sparse. |
| `save_to_file` | `boolean` | no | Store the full Hamiltonian in File Manager even if small (over 600 terms always are). Default false. |
| `spin_order` | `string` | no | interleaved (OpenFermion/PennyLane) or block (Qiskit Nature: all spin-up then spin-down). Default interleaved. |
| `units` | `string` | no | Units of geometry and distances. Default angstrom. |

Sample parameters:

```json
{
  "active_electrons": 1,
  "active_orbitals": 1,
  "basis": "example basis",
  "charge": 1,
  "coefficient_threshold": 0,
  "geometry": "example geometry",
  "include_exact_energy": true,
  "mapping": "jordan_wigner"
}
```

Generated JSON parameter schema:

```json
{
  "active_electrons": {
    "description": "Active-space electrons; the rest are frozen core. Default: all electrons and orbitals.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "active_orbitals": {
    "description": "Active-space spatial orbitals above the core. Default: all electrons and orbitals.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "basis": {
    "description": "Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default sto-3g.",
    "required": false,
    "type": "string"
  },
  "charge": {
    "description": "Net charge. Default 0 (PubChem's formal charge for molecule_name).",
    "required": false,
    "type": "integer"
  },
  "coefficient_threshold": {
    "description": "Drop terms with smaller |coefficient| (Hartree). Default 1e-10.",
    "maximum": 0.01,
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "geometry": {
    "description": "'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name.",
    "required": false,
    "type": "string"
  },
  "include_exact_energy": {
    "description": "Also compute the exact active-space ground-state energy when feasible. Default true.",
    "required": false,
    "type": "boolean"
  },
  "mapping": {
    "description": "Fermion-to-qubit mapping; parity_tapered removes 2 symmetry qubits. Default jordan_wigner.",
    "enum": [
      "jordan_wigner",
      "bravyi_kitaev",
      "parity",
      "parity_tapered"
    ],
    "required": false,
    "type": "string"
  },
  "molecule_name": {
    "description": "Compound name; fetches a 3D structure from PubChem.",
    "required": false,
    "type": "string"
  },
  "multiplicity": {
    "description": "2S+1. Default 1 for even electron counts, 2 for odd.",
    "maximum": 13,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "pauli_format": {
    "description": "sparse ('X0 Y1 Z3') or qiskit (dense label, qubit 0 rightmost). Default sparse.",
    "enum": [
      "sparse",
      "qiskit"
    ],
    "required": false,
    "type": "string"
  },
  "save_to_file": {
    "description": "Store the full Hamiltonian in File Manager even if small (over 600 terms always are). Default false.",
    "required": false,
    "type": "boolean"
  },
  "spin_order": {
    "description": "interleaved (OpenFermion/PennyLane) or block (Qiskit Nature: all spin-up then spin-down). Default interleaved.",
    "enum": [
      "interleaved",
      "block"
    ],
    "required": false,
    "type": "string"
  },
  "units": {
    "description": "Units of geometry and distances. Default angstrom.",
    "enum": [
      "angstrom",
      "bohr"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `calculate_energy`

Action slug: `calculate-energy`

Price: `5` credits

Compute the total electronic energy with HF, DFT, MP2, CCSD, CCSD(T), CASCI, CASSCF, or FCI, plus dipole moment, Mulliken charges, orbital energies, and HOMO-LUMO gap. Use it for reference energies, reaction energies, and checking VQE results.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `active_electrons` | `integer` | no | Active-space electrons; the rest are frozen core. casci/casscf only. |
| `active_orbitals` | `integer` | no | Active-space spatial orbitals above the core. casci/casscf only. |
| `basis` | `string` | no | Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*. |
| `charge` | `integer` | no | Net charge. Default 0 (PubChem's formal charge for molecule_name). |
| `frozen_core` | `boolean` | no | Freeze core orbitals (mp2, ccsd, ccsd_t). Default false. |
| `functional` | `string` | no | Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp. |
| `geometry` | `string` | no | 'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name. |
| `method` | `string` | no | ccsd_t is CCSD(T); fci is exact in the basis; casci/casscf need an active space. Default hf. |
| `molecule_name` | `string` | no | Compound name; fetches a 3D structure from PubChem. |
| `multiplicity` | `integer` | no | 2S+1. Default 1 for even electron counts, 2 for odd. |
| `units` | `string` | no | Units of geometry and distances. Default angstrom. |

Sample parameters:

```json
{
  "active_electrons": 1,
  "active_orbitals": 1,
  "basis": "example basis",
  "charge": 1,
  "frozen_core": true,
  "functional": "example functional",
  "geometry": "example geometry",
  "method": "hf"
}
```

Generated JSON parameter schema:

```json
{
  "active_electrons": {
    "description": "Active-space electrons; the rest are frozen core. casci/casscf only.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "active_orbitals": {
    "description": "Active-space spatial orbitals above the core. casci/casscf only.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "basis": {
    "description": "Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*.",
    "required": false,
    "type": "string"
  },
  "charge": {
    "description": "Net charge. Default 0 (PubChem's formal charge for molecule_name).",
    "required": false,
    "type": "integer"
  },
  "frozen_core": {
    "description": "Freeze core orbitals (mp2, ccsd, ccsd_t). Default false.",
    "required": false,
    "type": "boolean"
  },
  "functional": {
    "description": "Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp.",
    "required": false,
    "type": "string"
  },
  "geometry": {
    "description": "'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name.",
    "required": false,
    "type": "string"
  },
  "method": {
    "description": "ccsd_t is CCSD(T); fci is exact in the basis; casci/casscf need an active space. Default hf.",
    "enum": [
      "hf",
      "dft",
      "mp2",
      "ccsd",
      "ccsd_t",
      "casci",
      "casscf",
      "fci"
    ],
    "required": false,
    "type": "string"
  },
  "molecule_name": {
    "description": "Compound name; fetches a 3D structure from PubChem.",
    "required": false,
    "type": "string"
  },
  "multiplicity": {
    "description": "2S+1. Default 1 for even electron counts, 2 for odd.",
    "maximum": 13,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "units": {
    "description": "Units of geometry and distances. Default angstrom.",
    "enum": [
      "angstrom",
      "bohr"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `calculate_excited_states`

Action slug: `calculate-excited-states`

Price: `10` credits

Compute electronic excitation energies, absorption wavelengths, oscillator strengths, and the main orbital transitions (TDDFT, TDA, or CIS) to predict UV-Vis absorption.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `basis` | `string` | no | Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*. |
| `charge` | `integer` | no | Net charge. Default 0 (PubChem's formal charge for molecule_name). |
| `functional` | `string` | no | Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp. |
| `geometry` | `string` | no | 'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name. |
| `method` | `string` | no | tda is Tamm-Dancoff TDDFT. Default tddft. |
| `molecule_name` | `string` | no | Compound name; fetches a 3D structure from PubChem. |
| `multiplicity` | `integer` | no | 2S+1. Default 1 for even electron counts, 2 for odd. |
| `n_states` | `integer` | no | Excited states to compute (1-20). Default 5. |
| `spin_type` | `string` | no | Closed-shell excitation spin; open shells are unrestricted. Default singlet. |
| `units` | `string` | no | Units of geometry and distances. Default angstrom. |

Sample parameters:

```json
{
  "basis": "example basis",
  "charge": 1,
  "functional": "example functional",
  "geometry": "example geometry",
  "method": "tddft",
  "molecule_name": "example molecule name",
  "multiplicity": 1,
  "n_states": 1
}
```

Generated JSON parameter schema:

```json
{
  "basis": {
    "description": "Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*.",
    "required": false,
    "type": "string"
  },
  "charge": {
    "description": "Net charge. Default 0 (PubChem's formal charge for molecule_name).",
    "required": false,
    "type": "integer"
  },
  "functional": {
    "description": "Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp.",
    "required": false,
    "type": "string"
  },
  "geometry": {
    "description": "'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name.",
    "required": false,
    "type": "string"
  },
  "method": {
    "description": "tda is Tamm-Dancoff TDDFT. Default tddft.",
    "enum": [
      "tddft",
      "tda",
      "cis"
    ],
    "required": false,
    "type": "string"
  },
  "molecule_name": {
    "description": "Compound name; fetches a 3D structure from PubChem.",
    "required": false,
    "type": "string"
  },
  "multiplicity": {
    "description": "2S+1. Default 1 for even electron counts, 2 for odd.",
    "maximum": 13,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "n_states": {
    "description": "Excited states to compute (1-20). Default 5.",
    "maximum": 20,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "spin_type": {
    "description": "Closed-shell excitation spin; open shells are unrestricted. Default singlet.",
    "enum": [
      "singlet",
      "triplet"
    ],
    "required": false,
    "type": "string"
  },
  "units": {
    "description": "Units of geometry and distances. Default angstrom.",
    "enum": [
      "angstrom",
      "bohr"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `export_integrals`

Action slug: `export-integrals`

Price: `5` credits

Export the one- and two-electron integrals of the molecule or an active space as an FCIDUMP file in File Manager, for DMRG, selected-CI, quantum-chemistry, and quantum-computing packages.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `active_electrons` | `integer` | no | Active-space electrons; the rest are frozen core. Default: all (max 50 orbitals). |
| `active_orbitals` | `integer` | no | Active-space spatial orbitals above the core. Default: all (max 50 orbitals). |
| `basis` | `string` | no | Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default sto-3g. |
| `charge` | `integer` | no | Net charge. Default 0 (PubChem's formal charge for molecule_name). |
| `geometry` | `string` | no | 'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name. |
| `molecule_name` | `string` | no | Compound name; fetches a 3D structure from PubChem. |
| `multiplicity` | `integer` | no | 2S+1. Default 1 for even electron counts, 2 for odd. |
| `units` | `string` | no | Units of geometry and distances. Default angstrom. |

Sample parameters:

```json
{
  "active_electrons": 1,
  "active_orbitals": 1,
  "basis": "example basis",
  "charge": 1,
  "geometry": "example geometry",
  "molecule_name": "example molecule name",
  "multiplicity": 1,
  "units": "angstrom"
}
```

Generated JSON parameter schema:

```json
{
  "active_electrons": {
    "description": "Active-space electrons; the rest are frozen core. Default: all (max 50 orbitals).",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "active_orbitals": {
    "description": "Active-space spatial orbitals above the core. Default: all (max 50 orbitals).",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "basis": {
    "description": "Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default sto-3g.",
    "required": false,
    "type": "string"
  },
  "charge": {
    "description": "Net charge. Default 0 (PubChem's formal charge for molecule_name).",
    "required": false,
    "type": "integer"
  },
  "geometry": {
    "description": "'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name.",
    "required": false,
    "type": "string"
  },
  "molecule_name": {
    "description": "Compound name; fetches a 3D structure from PubChem.",
    "required": false,
    "type": "string"
  },
  "multiplicity": {
    "description": "2S+1. Default 1 for even electron counts, 2 for odd.",
    "maximum": 13,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "units": {
    "description": "Units of geometry and distances. Default angstrom.",
    "enum": [
      "angstrom",
      "bohr"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `get_task`

Action slug: `get-task`

Price: `0` credits

Check a calculation that returned status processing. Free. Completed tasks return the original action result in outputs[0].

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `task_id` | `string` | yes | task_id from a processing response. |
| `wait_seconds` | `integer` | no | Seconds to wait for completion (0-55); use 55 when polling. Default 0. |

Sample parameters:

```json
{
  "task_id": "example task id",
  "wait_seconds": 0
}
```

Generated JSON parameter schema:

```json
{
  "task_id": {
    "description": "task_id from a processing response.",
    "required": true,
    "type": "string"
  },
  "wait_seconds": {
    "description": "Seconds to wait for completion (0-55); use 55 when polling. Default 0.",
    "maximum": 55,
    "minimum": 0,
    "required": false,
    "type": "integer"
  }
}
```

## `lookup_molecule`

Action slug: `lookup-molecule`

Price: `1` credits

Find a compound on PubChem by name, SMILES, or CID and return its 3D geometry (Angstrom), formula, molecular weight, formal charge, and electron count, ready to pass to the other actions.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `molecule_name` | `string` | no | Compound name, e.g. 'water', 'benzene', 'caffeine'. Give exactly one of molecule_name, smiles, or pubchem_cid. |
| `pubchem_cid` | `integer` | no | PubChem compound ID. |
| `smiles` | `string` | no | SMILES string, e.g. 'CC(=O)O'. |

Sample parameters:

```json
{
  "molecule_name": "example molecule name",
  "pubchem_cid": 1,
  "smiles": "example smiles"
}
```

Generated JSON parameter schema:

```json
{
  "molecule_name": {
    "description": "Compound name, e.g. 'water', 'benzene', 'caffeine'. Give exactly one of molecule_name, smiles, or pubchem_cid.",
    "required": false,
    "type": "string"
  },
  "pubchem_cid": {
    "description": "PubChem compound ID.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "smiles": {
    "description": "SMILES string, e.g. 'CC(=O)O'.",
    "required": false,
    "type": "string"
  }
}
```

## `optimize_geometry`

Action slug: `optimize-geometry`

Price: `10` credits

Relax a molecular structure to its minimum-energy geometry with HF, DFT, or MP2 and return the optimized coordinates and energy.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `basis` | `string` | no | Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*. |
| `charge` | `integer` | no | Net charge. Default 0 (PubChem's formal charge for molecule_name). |
| `functional` | `string` | no | Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp. |
| `geometry` | `string` | no | 'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name. |
| `max_steps` | `integer` | no | Max optimization steps (1-100). Default 50. |
| `method` | `string` | no | Default hf. |
| `molecule_name` | `string` | no | Compound name; fetches a 3D structure from PubChem. |
| `multiplicity` | `integer` | no | 2S+1. Default 1 for even electron counts, 2 for odd. |
| `units` | `string` | no | Units of geometry and distances. Default angstrom. |

Sample parameters:

```json
{
  "basis": "example basis",
  "charge": 1,
  "functional": "example functional",
  "geometry": "example geometry",
  "max_steps": 1,
  "method": "hf",
  "molecule_name": "example molecule name",
  "multiplicity": 1
}
```

Generated JSON parameter schema:

```json
{
  "basis": {
    "description": "Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*.",
    "required": false,
    "type": "string"
  },
  "charge": {
    "description": "Net charge. Default 0 (PubChem's formal charge for molecule_name).",
    "required": false,
    "type": "integer"
  },
  "functional": {
    "description": "Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp.",
    "required": false,
    "type": "string"
  },
  "geometry": {
    "description": "'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name.",
    "required": false,
    "type": "string"
  },
  "max_steps": {
    "description": "Max optimization steps (1-100). Default 50.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "method": {
    "description": "Default hf.",
    "enum": [
      "hf",
      "dft",
      "mp2"
    ],
    "required": false,
    "type": "string"
  },
  "molecule_name": {
    "description": "Compound name; fetches a 3D structure from PubChem.",
    "required": false,
    "type": "string"
  },
  "multiplicity": {
    "description": "2S+1. Default 1 for even electron counts, 2 for odd.",
    "maximum": 13,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "units": {
    "description": "Units of geometry and distances. Default angstrom.",
    "enum": [
      "angstrom",
      "bohr"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `scan_bond`

Action slug: `scan-bond`

Price: `15` credits

Compute a potential energy curve by stretching the distance between two atoms over a range, e.g. a bond dissociation curve. Returns the energy at each distance and the lowest-energy point.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `active_electrons` | `integer` | no | Active-space electrons; the rest are frozen core. casci/casscf only. |
| `active_orbitals` | `integer` | no | Active-space spatial orbitals above the core. casci/casscf only. |
| `atom_indices` | `array` | yes | [anchor, moving] 0-based atom positions; only the moving atom is displaced. |
| `basis` | `string` | no | Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*. |
| `charge` | `integer` | no | Net charge. Default 0 (PubChem's formal charge for molecule_name). |
| `end_distance` | `number` | yes | Last distance (in units). |
| `frozen_core` | `boolean` | no | Freeze core orbitals (mp2, ccsd, ccsd_t). Default false. |
| `functional` | `string` | no | Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp. |
| `geometry` | `string` | no | 'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name. |
| `method` | `string` | no | ccsd_t is CCSD(T); fci is exact in the basis; casci/casscf need an active space. Default hf. |
| `molecule_name` | `string` | no | Compound name; fetches a 3D structure from PubChem. |
| `multiplicity` | `integer` | no | 2S+1. Default 1 for even electron counts, 2 for odd. |
| `points` | `integer` | no | Evenly spaced points (2-40). Default 10. |
| `start_distance` | `number` | yes | First distance (in units). |
| `units` | `string` | no | Units of geometry and distances. Default angstrom. |

Sample parameters:

```json
{
  "active_electrons": 1,
  "active_orbitals": 1,
  "atom_indices": [
    0
  ],
  "basis": "example basis",
  "charge": 1,
  "end_distance": 1,
  "frozen_core": true,
  "functional": "example functional"
}
```

Generated JSON parameter schema:

```json
{
  "active_electrons": {
    "description": "Active-space electrons; the rest are frozen core. casci/casscf only.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "active_orbitals": {
    "description": "Active-space spatial orbitals above the core. casci/casscf only.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "atom_indices": {
    "description": "[anchor, moving] 0-based atom positions; only the moving atom is displaced.",
    "items": {
      "minimum": 0,
      "type": "integer"
    },
    "maxItems": 2,
    "minItems": 2,
    "required": true,
    "type": "array"
  },
  "basis": {
    "description": "Basis set, e.g. sto-3g, 6-31g*, cc-pvdz, def2-svp. Default 6-31g*.",
    "required": false,
    "type": "string"
  },
  "charge": {
    "description": "Net charge. Default 0 (PubChem's formal charge for molecule_name).",
    "required": false,
    "type": "integer"
  },
  "end_distance": {
    "description": "Last distance (in units).",
    "exclusiveMinimum": 0,
    "maximum": 20,
    "required": true,
    "type": "number"
  },
  "frozen_core": {
    "description": "Freeze core orbitals (mp2, ccsd, ccsd_t). Default false.",
    "required": false,
    "type": "boolean"
  },
  "functional": {
    "description": "Functional for dft, tddft, tda, e.g. b3lyp, pbe0, wb97x. Default b3lyp.",
    "required": false,
    "type": "string"
  },
  "geometry": {
    "description": "'symbol x y z' per atom, newline- or ';'-separated, or XYZ file text. Give geometry or molecule_name.",
    "required": false,
    "type": "string"
  },
  "method": {
    "description": "ccsd_t is CCSD(T); fci is exact in the basis; casci/casscf need an active space. Default hf.",
    "enum": [
      "hf",
      "dft",
      "mp2",
      "ccsd",
      "ccsd_t",
      "casci",
      "casscf",
      "fci"
    ],
    "required": false,
    "type": "string"
  },
  "molecule_name": {
    "description": "Compound name; fetches a 3D structure from PubChem.",
    "required": false,
    "type": "string"
  },
  "multiplicity": {
    "description": "2S+1. Default 1 for even electron counts, 2 for odd.",
    "maximum": 13,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "points": {
    "description": "Evenly spaced points (2-40). Default 10.",
    "maximum": 40,
    "minimum": 2,
    "required": false,
    "type": "integer"
  },
  "start_distance": {
    "description": "First distance (in units).",
    "exclusiveMinimum": 0,
    "maximum": 20,
    "required": true,
    "type": "number"
  },
  "units": {
    "description": "Units of geometry and distances. Default angstrom.",
    "enum": [
      "angstrom",
      "bohr"
    ],
    "required": false,
    "type": "string"
  }
}
```
