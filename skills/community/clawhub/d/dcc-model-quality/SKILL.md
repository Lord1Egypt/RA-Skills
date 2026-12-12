---
name: dcc-model-quality
description: Audit and refine editable polygon or procedural props across DCC applications. Use for topology, normals, hard and soft edges, UV mirrors and tangents, shader or normal-map handoff, intersections, lighting, saving and cross-application acceptance.
license: MIT-0
metadata:
  dcc-mcp:
    dcc: multi
    layer: workflow
    version: "0.19.141"
---

# Audit an editable model before refinement

Start with the failure visible at delivery size. Match front, side and three-quarter proportions to an identified reference. Mark the largest silhouette error, a contact or construction error and a surface defect, if present. Fix the highest-impact one first. Capture the current cage, shaded model and camera before editing a working copy.

1. **Freeze the acceptance contract.** Record application and renderer versions, the expected open or closed topology, UV set and UDIM scope, material set, tangent-space normal-map convention, intentional UV mirrors or stacks, texture color spaces, lighting rig, camera and output size. A check outside the exporter's proven scope is `unavailable`, not passed.
2. **Construct the form and normals.** Identify rigid pieces, flexible panels and real joints. Follow a fastener or strap through its attachment. Check degenerate faces, non-manifold edges and vertices, winding direction and outward face normals before relying on subdivision. Compare the cage and preview at the delivered level. Put support loops where a specific radius, silhouette or recess needs them.
3. **Inspect hard and soft edges.** Check the native edge or crease state and the evaluated corner normals at grazing highlights. A portable OBJ can expose split corner normals but cannot prove the original DCC hard/soft edge state. Preserve that evidence in the editable source and a reopened native receipt.
4. **Read the UVs on the object.** Use a directional checker or letters at the intended density. Declare mirrors, stacks, tiling and UDIMs before interpreting overlaps. For intentional mirrors, require an explicit contract and run the portable audit with `--allow-mirrored-uvs`; the report still counts every reversed triangle. Measure distortion and clearance on prominent parts as well as the whole atlas. Inspect a reduced mip.
5. **Pair shader and tangent space.** Verify the correct normal-map channel convention and tangent basis, normal texture color space, base-color and ORM assignments, UV set names and material-to-face assignments in the native scene. A green-channel convention or tangent basis that cannot be read back is `unavailable`; do not infer it from a preview.
6. **Prove contacts and clipping.** Check intended contacts separately from unintended self-intersections and part interpenetration. Retain native intersection-analysis output and the camera view used for visual confirmation. A triangulated OBJ does not establish triangle-level intersection status in this skill.
7. **Light the delivered surface.** Compare the cage and final surface under a controlled environment plus a broad grazing light. Keep camera, lens, lights, exposure, color management, renderer and output fixed. Check silhouette, hard/soft normal breaks, normal-map detail and missing or inverted textures from more than the hero view.
8. **Verify the saved deliverable.** Reopen the editable file and, where supported, the receiving application. Recheck the same contract and lighting rig. Review the back and attachment close-ups. Record remaining defects and every unavailable check. A finite count of quads, a smooth preview or a texture preview alone cannot establish the result.

Use the [portable audit and host evidence](references/host-tools.md) for the exact checks. In the portable triangulated-OBJ report, indexed exchange topology, winding, closed-shell orientation, OBJ corner-normal evidence and the declared UV mirror policy are machine-checkable. Native hard/soft edge identity, tangent conventions, shader execution, controlled lighting and triangle intersections must come from the host. A native pass cannot replace the portable UV audit, and the portable report cannot certify unavailable native behavior.

For a showcase, retain the reference and its provenance, the original cage and result, a shaded A/B, edited wireframe, checker and UV layout. Label each stage by how it was produced (native controls, scripted geometry, or read-only inspection). Record application, scene and task identities, active edit time and verification time separately. Show actual input and visible acknowledgments when demonstrating CUA.

With DCC-CUA, bind the exact authorized instance and document before input. Use bounded sequences for known native operations and checkpoints at selection, mode or document changes. Plan independent parts concurrently and coordinate shared focus, selection and modifiers. Preserve the user's chosen authoring method. Maya, Blender, 3ds Max and Houdini receipts can establish different checks, so record the host and tool used rather than treating one application's result as universal.
