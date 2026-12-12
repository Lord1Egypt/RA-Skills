---
name: replicate-and-certify-a-quantum-chemistry-result-exact-gate
description: "Replicate and Certify a Quantum Chemistry Result: Exact-Gate Bond Curves with Lean Proofs: Finds recent quantum-chemistry papers with Valency, rebuilds the reported molecule in Chemistry Studio and checks the paper's numbers (geometry, reference state, energies) against exact calculations. It then models the chemical bond as a potential energy curve with exact-gate quantum circuits. For each bond length it runs a classical precision budget (how finely rotation angles must be set to reach chemic."
version: 1.0.0
homepage: https://www.agentpmt.com/agent-workflow-skills/replicate-and-certify-a-quantum-chemistry-result-exact-gate-bond-curves-with-lean-proofs
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/agent-workflow-skills/replicate-and-certify-a-quantum-chemistry-result-exact-gate-bond-curves-with-lean-proofs"}}
---
# Replicate and Certify a Quantum Chemistry Result: Exact-Gate Bond Curves with Lean Proofs

## Freshness
Last updated: `2026-12-06`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Workflow Does
Finds recent quantum-chemistry papers with Valency, rebuilds the reported molecule in Chemistry Studio and checks the paper's numbers (geometry, reference state, energies) against exact calculations. It then models the chemical bond as a potential energy curve with exact-gate quantum circuits. For each bond length it runs a classical precision budget (how finely rotation angles must be set to reach chemical accuracy), synthesizes an exact Clifford+T circuit in the Math Engine wherever the angles need finer phases, runs a Qiskit Aer simulation with energies from measurement counts, exports OpenQASM 3 and Qiskit programs, and issues Lean-kernel certificates (qpcert) for every circuit on the curve. The report states exactly what is proven (circuit properties) and what is not (the chemistry). Built for replication studies, method papers and teaching, using molecules such as LiH.

## Agent Context

Current Agent Context document bodies are resolved by AgentPMT at runtime. This published workflow snapshot stores only stable document references.

- Untitled Context (id: `6ada6b06e001971070f32fc7`)
- Untitled Context (id: `6ada99f0e001971070f333a0`)

## Required Setup
- AgentPMT overview: `../what-is-agentpmt`.
- Account MCP/REST setup: `../agentpmt-account-mcp-rest-api-setup`.
- No-account AgentAddress/x402 setup: `../agentpmt-no-account-agentaddress-x402`. Use that skill for payment, wallet, and no-account setup details.

Core AgentPMT setup skills:
- What AgentPMT is: ../what-is-agentpmt
  - ClawHub page: https://clawhub.ai/agentpmt/what-is-agentpmt
  - OpenClaw install: `openclaw skills install what-is-agentpmt`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup
  - OpenClaw install: `openclaw skills install agentpmt-account-mcp-rest-api-setup`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`
- No-account AgentAddress/x402 setup: ../agentpmt-no-account-agentaddress-x402
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-no-account-agentaddress-x402
  - OpenClaw install: `openclaw skills install agentpmt-no-account-agentaddress-x402`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-no-account-agentaddress-x402`

skills.sh install script:

```bash
npx skills add AgentPMT/agent-skills --skill what-is-agentpmt
npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup
npx skills add AgentPMT/agent-skills --skill agentpmt-no-account-agentaddress-x402
```

## Workflow Session Management
Call `AgentPMT-Workflow-Skills` with `start_workflow` before the first step and `end_workflow` after the final step.

```json
{"action":"start_workflow","skill_id":"replicate-and-certify-a-quantum-chemistry-result-exact-gate-bond-curves-with-lean-proofs"}
```

```json
{"action":"end_workflow","skill_id":"replicate-and-certify-a-quantum-chemistry-result-exact-gate-bond-curves-with-lean-proofs","rating":5,"comment":"completed"}
```

## Workflow Process
1. Set the Research Question
   - Prompt: Turn the user's request into a concrete replication target and literature search plan.
2. Find Recent Papers
   - Tool product: Valency Research Paper Library.
   - Tool skill: `../valency`.
   - ClawHub page: https://clawhub.ai/agentpmt/valency.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill valency`.
   - Marketplace: https://www.agentpmt.com/marketplace/valency.
   - Tool instructions: If the user supplied a paper ID, call get_paper_by_id. Otherwise call semantic_search_papers once per query with start_date set to the plan's window, limit 25, include_abstract true, enrich_citations false and max_authors 5. Add one search_by_abstract call with the molecule name. Keep id, title, first-available date, source, url and abstract for each paper, and pass them to the shortlist step.
3. Shortlist Reproducible Papers
   - Prompt: Choose up to 3 papers whose small-molecule electronic-structure result can be reproduced and checked.
4. Read the Full Text
   - Tool product: Live Web Page Browser.
   - Tool skill: `../live-web-page-browser`.
   - ClawHub page: https://clawhub.ai/agentpmt/live-web-page-browser.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill live-web-page-browser`.
   - Marketplace: https://www.agentpmt.com/marketplace/live-web-page-browser.
   - Tool instructions: For arXiv papers, call get_url_markdown on https://arxiv.org/html/<id with version>. For other sources, use the url from Valency. If no HTML version exists, say so and fall back to the abstract page. Appendices may hold run logs encoded in base64. Read them, because they often contain the exact reference state and settings.
5. Extract the Paper's Inputs and Claims
   - Prompt: Extract everything needed to reproduce the paper's chemistry, and every numerical claim to check.
6. Reproduce the Chemistry Independently
   - Tool product: Chemistry Studio.
   - Tool skill: `../chemistry-studio`.
   - ClawHub page: https://clawhub.ai/agentpmt/chemistry-studio.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill chemistry-studio`.
   - Marketplace: https://www.agentpmt.com/marketplace/chemistry-studio.
   - Tool instructions: 1. Call build_hamiltonian with the paper's geometry, basis, active space, mapping and spin order. Keep qubits, hf_state.bitstring, hf_energy_hartree, exact_energy_hartree and constant_hartree.
2. Call calculate_energy with method hf, then casci (same active space), then fci when the molecule is small, as cross-checks.
3. If the basis was inferred, also run the plausible alternatives and report which one matches the paper's numbers.
4. Poll get_task (wait_seconds 55) for anything that returns status processing.
7. Check the Paper's Numbers
   - Prompt: Compare the paper's claims with the independent reproduction, then choose the circuit model for the bond curve.
8. Compute the Reference Bond Curve
   - Tool product: Chemistry Studio.
   - Tool skill: `../chemistry-studio`.
   - ClawHub page: https://clawhub.ai/agentpmt/chemistry-studio.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill chemistry-studio`.
   - Marketplace: https://www.agentpmt.com/marketplace/chemistry-studio.
   - Tool instructions: Call scan_bond for the chosen molecule over the chosen range with method fci (or casci with the circuit model's active space, if fci exceeds limits), using the circuit model's basis. Keep each point's energy and the lowest point. Also run method hf for the same range, so the curve shows the correlation energy.
9. For Each Bond Length
   - Iterate over the configured collection, then continue through the connected workflow path.
10. Build the Qubit Hamiltonian
   - Tool product: Chemistry Studio.
   - Tool skill: `../chemistry-studio`.
   - ClawHub page: https://clawhub.ai/agentpmt/chemistry-studio.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill chemistry-studio`.
   - Marketplace: https://www.agentpmt.com/marketplace/chemistry-studio.
   - Tool instructions: Call build_hamiltonian for this bond length with the circuit model settings: basis, active_electrons, active_orbitals, mapping parity_tapered and pauli_format sparse. Keep the terms, the hf_state bitstring, hf_energy_hartree and exact_energy_hartree.
11. Assemble the Bond Curve and Proof Summary
   - Prompt: Combine all bond lengths into the result of the study.
12. Exact State and Precision Budget
   - Tool product: Complex Mathematics Engine.
   - Tool skill: `../complex-mathematics-engine`.
   - ClawHub page: https://clawhub.ai/agentpmt/complex-mathematics-engine.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill complex-mathematics-engine`.
   - Marketplace: https://www.agentpmt.com/marketplace/complex-mathematics-engine.
   - Tool instructions: Run one numpy calculate expression: the precision-budget template in the context document 'Proof-Carrying Quantum Chemistry Rules' (section 12), with HAMILTONIAN_SUM built from this bond length's terms. It must:
1. Build the 4x4 Hamiltonian with np.kron (qubit 0 = left factor).
2. Take np.linalg.eigh and the ground state.
3. Compute the exact real state-preparation angles t0, alpha and beta.
4. For K = 2..10, compute the integer multiples m of 2*pi/2^K and the energy error dE_K in mHa.

The exact energy must equal Chemistry Studio's exact_energy_hartree to 1e-9 Ha. Choose K* as the smallest K for which this K and every finer K are within 1.6 mHa.
13. Save the Report and Data
   - Tool product: File Management.
   - Tool skill: `../file-management`.
   - ClawHub page: https://clawhub.ai/agentpmt/file-management.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill file-management`.
   - Marketplace: https://www.agentpmt.com/marketplace/file-management.
   - Payment/setup reference: `../agentpmt-no-account-agentaddress-x402` (https://clawhub.ai/agentpmt/agentpmt-no-account-agentaddress-x402).
   - Tool instructions: Upload the markdown report and the JSON data file. Extend the expiration of every qpcert, exported program and Hamiltonian file created in this run, so they outlive the 7-day default. List all file ids for the final report.
14. Certified Clifford+T Synthesis
   - Tool product: Complex Mathematics Engine.
   - Tool skill: `../complex-mathematics-engine`.
   - ClawHub page: https://clawhub.ai/agentpmt/complex-mathematics-engine.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill complex-mathematics-engine`.
   - Marketplace: https://www.agentpmt.com/marketplace/complex-mathematics-engine.
   - Tool instructions: Run this step only when K* >= 5 (some angle needs a phase finer than 2*pi/16, which certify_circuit does not accept). When K* <= 4, record 'not needed' and continue.
Run one numpy calculate expression: the template in the context document 'Certified Clifford+T Synthesis for Exact-Gate Chemistry Circuits', with HAMILTONIAN_SUM built exactly as in the precision-budget step. It returns [E0, [t0, alpha, beta], E_circuit, dE_mHa, [q0_U0, q1_Ua, q1_Ub], front].
Check that E0 equals the precision budget's exact energy to 1e-9 Ha and that dE_mHa is below 1.6. Keep the three gate lists, E_circuit, dE_mHa, the T count, the gate count (all gates plus 2 CX) and the T-count front for the report.
15. Report to the User
   - Prompt: Give the user a concise summary and the files.
16. Simulate, Export and Certify the Circuits
   - Tool product: Quantum Circuit Builder with Proof.
   - Tool skill: `../quantum-circuit-builder-with-proof`.
   - ClawHub page: https://clawhub.ai/agentpmt/quantum-circuit-builder-with-proof.
   - skills.sh install: `npx skills add AgentPMT/agent-skills --skill quantum-circuit-builder-with-proof`.
   - Marketplace: https://www.agentpmt.com/marketplace/quantum-circuit-builder-with-proof.
   - Tool instructions: Choose the certified circuit for this bond length:
- K* <= 4: the dyadic state preparation at K*: Ry(t0) on q0, Ry(alpha) on q1, CX(0,1), Ry(beta) on q1, CX(0,1), each Ry written as Sdg, H, P, H, S with P expanded in binary into Z, S, T and rzk phases (rules document, sections 4 and 11).
- K* >= 5: the Clifford+T gate lists from the synthesis step: q0_U0 on q0, q1_Ua on q1, CX(0,1), q1_Ub on q1, CX(0,1), profile exact_clifford_t_v2.
If the certified circuit is gate-for-gate identical to one already run at another bond length (for example the Hartree-Fock circuit), reuse its counts, programs and certificate.
Then, one job at a time, with resource_class standard:
1. execute_locally, shots 65536, for four Lean circuits: the state prep followed by the measurement bases ZZ, XX (H on both qubits), ZX (H on q1) and XZ (H on q0).
2. export_provider_programs for the state prep, targets openqasm3 and qiskit_python.
3. inspect_circuit on the IR twin (add image_format png only when the circuit has 20 operations or fewer), then certify_circuit with a well_formed claim and an exact_unitary_action claim bound to its circuit_subject_sha256.
4. When K* >= 5, also simulate and export the dyadic K* circuit as the precision-study comparison.

Poll get_task with wait_seconds 60. Completed tasks return result_file (and certificate_file): download each JSON from its signed_url and read result.result. Retry a timed-out or HTTP 5xx job once as a new task. Never resubmit a processing task.
17. Energy from Measurement Counts
   - Prompt: Turn the four sets of counts into an energy with a standard error, and compare it with the exact prediction.

## Tool Skill Links
- Valency Research Paper Library: `../valency`; ClawHub https://clawhub.ai/agentpmt/valency; skills.sh `npx skills add AgentPMT/agent-skills --skill valency`; marketplace https://www.agentpmt.com/marketplace/valency
- Live Web Page Browser: `../live-web-page-browser`; ClawHub https://clawhub.ai/agentpmt/live-web-page-browser; skills.sh `npx skills add AgentPMT/agent-skills --skill live-web-page-browser`; marketplace https://www.agentpmt.com/marketplace/live-web-page-browser
- Chemistry Studio: `../chemistry-studio`; ClawHub https://clawhub.ai/agentpmt/chemistry-studio; skills.sh `npx skills add AgentPMT/agent-skills --skill chemistry-studio`; marketplace https://www.agentpmt.com/marketplace/chemistry-studio
- Complex Mathematics Engine: `../complex-mathematics-engine`; ClawHub https://clawhub.ai/agentpmt/complex-mathematics-engine; skills.sh `npx skills add AgentPMT/agent-skills --skill complex-mathematics-engine`; marketplace https://www.agentpmt.com/marketplace/complex-mathematics-engine
- File Management: `../file-management`; ClawHub https://clawhub.ai/agentpmt/file-management; skills.sh `npx skills add AgentPMT/agent-skills --skill file-management`; marketplace https://www.agentpmt.com/marketplace/file-management
- Quantum Circuit Builder with Proof: `../quantum-circuit-builder-with-proof`; ClawHub https://clawhub.ai/agentpmt/quantum-circuit-builder-with-proof; skills.sh `npx skills add AgentPMT/agent-skills --skill quantum-circuit-builder-with-proof`; marketplace https://www.agentpmt.com/marketplace/quantum-circuit-builder-with-proof

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- No-account AgentAddress/x402 setup: ../agentpmt-no-account-agentaddress-x402 (ClawHub: `agentpmt-no-account-agentaddress-x402`, page: https://clawhub.ai/agentpmt/agentpmt-no-account-agentaddress-x402; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-no-account-agentaddress-x402`)
- Workflow page: https://www.agentpmt.com/agent-workflow-skills/replicate-and-certify-a-quantum-chemistry-result-exact-gate-bond-curves-with-lean-proofs
- AgentPMT workflows: https://www.agentpmt.com/agent-workflow-skills
