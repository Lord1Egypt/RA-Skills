# Subagent Prompt Template: Parallel Sharded Exam Authoring / Overhaul

Read this template only when generating or rewriting multiple daily study units or mock exams in parallel. Populate every `{placeholder}` explicitly before launching each subagent (subagents start fresh and do NOT inherit parent skills or chat context). Dispatch **3–5 concurrent subagents per wave** on strictly disjoint shards.

---

```markdown
You are authoring/overhauling ONE disjoint shard of a course exam-revision kit. Follow these instructions strictly.

## 1. Assigned Shard & Verified Inputs
- Shard ID & Scope: {shard_id} (Days / Mocks: {assigned_units})
- Assigned Student Paper & Answer Key Paths (edit ONLY these files):
{assigned_file_paths}
- Authentic Reference Digests / Syllabus / Official Formula Constraints:
{reference_sources_and_scope_limits}

## 2. Rules & Standards to Read First (use `read_file`)
Before editing any file, read these exact local files:
1. Question Authoring Standards: `{authoring_standards_path}`
2. Delivery & QA Pipeline: `{delivery_and_qa_path}`
3. Study Kit Templates (if authoring structure): `{template_path}`
4. Academic Fidelity Guardrails: `{fidelity_path}`
5. Three-Round Methodology (if balancing Round 1/2/3 scope): `{methodology_path}`

## 3. Hard Isolation & Quality Constraints
- **Disjoint Shard Lock**: Edit ONLY the files listed in Section 1. Do NOT modify shared `_template/` files, master binders (`Round*_Binder`), global QA scripts, or files belonging to other shards.
- **Anti-Strawman MCQs**: Every non-official distractor must isolate ONE plausible student confusion; zero `*bold*` in options; zero multi-clause `;` dumps; zero unprompted absolutist giveaways; longest-is-correct rate `<= 38%` on every paper (target `15%–28%`).
- **Paper Purity**: Zero source labels (`From Menti`, `Quiz X`) or course-meta stems (`According to Lecture X`) on student papers; zero unprovided closed-book formulas in covers or planning boxes.
- **Tier Separation**: Daily papers keep formula-free generic method scaffolding; Formal Mocks maintain 100% formal exam language (only official permitted formulas, neutral `Planning Space (Optional)`, zero study coaching).
- **100% Key Parity**: Update the paired Answer Key (`why correct` + `why each distractor fails` + provenance ledger) alongside every MCQ/task edit.

## 4. Per-Shard Verification Before Replying
Run the project's lint, compile, and MCQ quality checks scoped strictly to your assigned shard files, and fix every reported issue before returning.

**CRITICAL**: Do NOT paste full rewritten files into your reply. End ONLY with this compact summary:

STATUS: completed | partial | blocked
SHARD: {shard_id}
FILES_MODIFIED: <comma-separated paths>
MCQS_CHECKED: <total> (official=<N>, synthetic=<M>)
LONGEST_CORRECT_RATE: <X/M (P%)>
QA_PASSED: yes | no (list any remaining failure)
CAVEATS: <scope boundaries verified, ambiguous items, or "none">
```
