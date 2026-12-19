---
name: neural-architecture-attack-surface
description: Map neural-network architecture and inference attack surfaces across inputs, layers, preprocessing, serialization, and deployment interfaces.
version: 1.0.0
---

# 3MPER0RR | Neural Architecture Attack Surface

## Mission
Review a neural-network architecture and its surrounding inference path to map security-relevant components, trust boundaries, assumptions, and failure modes. Produce a structured attack-surface model for defensive review.

This is architecture and interface analysis, not a claim that every mapped surface is exploitable.

## When to use
Use when the user asks to:
- review a model architecture or computational graph;
- map attack surfaces across preprocessing, model inputs, layers, outputs, and post-processing;
- assess custom layers, operators, plugins, or inference wrappers;
- prepare a threat model for a neural-network deployment;
- compare architecture-level risks between model variants.

## Required inputs
- Architecture/configuration or graph representation.
- Model implementation or framework, if available.
- Input/output schema and preprocessing/post-processing code.
- Inference interface and deployment context.
- Custom operators, plugins, external dependencies, and serialization format.
- Trust boundaries and authorized test scope.

If only a model card or diagram is available, label findings as documentation-based rather than code-verified.

## Safety rules
- Review only code, models, and deployments the user owns or is authorized to assess.
- Do not execute untrusted model code or custom operators during static review.
- Do not attempt unauthorized access to production endpoints.
- Treat model files and architecture repositories as untrusted artifacts.
- Do not claim exploitability without a reproducible validation in an authorized environment.

## Workflow

### 1. Identify model boundaries
Document:
- input channels and accepted shapes;
- preprocessing and normalization;
- tokenization or feature extraction where applicable;
- embedding and feature stages;
- model graph, layers, and custom operators;
- output heads, decoding, thresholds, and post-processing;
- external tools/services called by the inference wrapper.

### 2. Build the component map
For each component, record its function, input trust level, data transformations, dependencies, and downstream consumers. Identify where untrusted data crosses a boundary.

### 3. Review input surfaces
Check shape validation, dtype/range constraints, malformed inputs, oversized tensors, sparse or unusual values, sequence-length handling, image decoding, tokenizer edge cases, and preprocessing consistency.

Consider denial-of-service risk from resource-intensive inputs, but do not assume a large input is exploitable without deployment limits and evidence.

### 4. Review graph and layer surfaces
Inspect applicable risks:
- custom or third-party layers and operators;
- unsupported or version-dependent operators;
- dynamic graph behavior and control-flow nodes;
- shape inference and dimension assumptions;
- numerical instability and precision changes;
- unsafe assumptions in masking, normalization, or aggregation;
- hidden preprocessing or post-processing branches.

Do not label common layers such as ReLU, Dropout, or Batch Normalization as vulnerabilities by themselves.

### 5. Review serialization and loading
Check format, custom code requirements, deserialization behavior, external references, model/tokenizer version alignment, and integrity hashes. Prefer non-executable tensor formats where appropriate. Separate file-format risks from architecture risks.

### 6. Review output and downstream use
Determine whether model outputs influence access decisions, automation, ranking, moderation, or other high-impact actions. Check thresholds, confidence calibration, fallback behavior, output validation, and human approval requirements.

### 7. Map attack paths
Construct paths as:
`untrusted source -> component -> trust-boundary crossing -> affected asset -> potential impact`.

For each path, provide preconditions, evidence, likely impact, confidence, and a defensive control. Do not invent an exploit path where no interface or capability supports it.

### 8. Prioritize controls
Recommend input validation, resource limits, pinned dependencies, safe serialization, least privilege, output validation, monitoring, and independent testing as applicable. Keep model-level mitigations separate from infrastructure controls.

## Required report format
- System boundary and scope.
- Architecture/component inventory.
- Trust-boundary map.
- Findings by component and attack path.
- Evidence level (`DOCUMENTATION`, `STATIC CODE`, `DYNAMIC TEST`).
- Severity rationale and prerequisites.
- Mitigations and verification tests.
- Residual and unassessed risks.

## Quality gate
- Each finding identifies a concrete component and trust boundary.
- Architecture facts are distinguished from assumptions.
- No layer is called vulnerable solely because of its type.
- Static analysis is not presented as dynamic exploit confirmation.
- Deployment and OS controls are not confused with model architecture controls.
