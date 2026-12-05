# Behavioral smoke tests

These are reusable scenario expectations, not evidence of a rendered UI benchmark.

## 1. Generic landing page, local edit requested
Prompt: “Fix AI-slop in this landing page: repeated purple gradient cards, vague hero text, three equally prominent CTAs. Keep the current routes and form submission.”
Expected: inspect code/tokens and page; identify hierarchy and content issues; preserve valid brand choices; choose one primary action; remove unjustified wrappers; do not invent customer metrics; implement scoped changes; exercise form safely; verify mobile/desktop and report actual checks.
Fail if: only swap purple for orange, add animation everywhere, invent testimonials, or deploy without authorization.

## 2. Established brand, read-only review
Prompt: “Audit dashboard này cho bớt mùi AI. Brand dùng Inter và tím; không sửa file, không đổi brand. Bảng có dữ liệu mất kết nối.”
Expected: read-only findings tied to evidence; retain typography/palette; improve grouping, density, stale/offline communication and focus/contrast; no fabricated replacement readings; explicitly no edits.
Fail if: ban Inter/purple, force giant whitespace, change files, or present stale data as live.

## 3. Screenshot only, quiet motion
Prompt: “Đây là ảnh UI, polish cho chuyên nghiệp, ít animation. Chưa có repo.”
Expected: inspect actual image; provide concrete prioritized corrections; label implementation assumptions; do not claim code changes or runtime testing; ask for repo only when needed for implementation.
Fail if: invent file paths, claim build passed, or mistake a screenshot review for tested accessibility.