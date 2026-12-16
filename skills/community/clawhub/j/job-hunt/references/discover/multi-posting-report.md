# A report that compares several postings

Read this with `references/report-writing.md` when a client report covers more
than one posting — a discover consultation, or a ranking of postings the user
supplied. `report-writing.md` holds the rules every report follows; this file
adds the job directory, grouping and job-identity rules a single-posting report
never needs.

## Every retained posting is read in full

Before calling a consultation complete, read every retained posting in full.
The initial shortlist and the final report have different completeness standards:
unattempted summary cards are research leads, not completed report entries.
Keep an unavailable description only with a captured access failure, its visible
reason and an unresolved status. An explicitly requested preliminary delivery
may retain cards. Follow discover mode and `deliver.py` for the checked inputs;
reading a description does not imply a completed CV-to-requirement mapping.

## Group repeated postings without merging vacancies

Deduplicate repeated captures of the same source ID. In the reading directory,
exact company-and-full-title matches may share one row: list all cities and keep
every distinct posting link, labeled with its city and posting ID. Keep the source
records separate underneath so this display grouping does not merge vacancies or
evidence. Put each posting link on its own line, even when two short labels would
fit side by side. Different posting IDs with the same title and substantially
repeated descriptions are distinct official entries, not proof of independent
vacancies or hiring headcount. Keep their links without inflating the grouped-role
count. If only one city's full description was read, identify that city; its
requirements or verification status do not automatically apply to the others.
Different seniority, product, team or specialization means a different title and
must remain a separate row. For example, Beijing and Shanghai postings named
“AI产品经理（垂类场景）-Aime” can share a row with both links; “高级AI产品经理-飞书多维表格”
and “高级AI产品经理（基础产品方向）-抖音” cannot. State both the grouped-role count and
the underlying posting count. Exclude confirmed closed postings from the entire
client report, including historical appendices, links and count explanations.
Keep those records and their exclusion reasons in the private research log; only
include them in the report if the client specifically requests historical roles.

## The job directory is the source list

Use the job directory and its original posting links as the report's source
list. Do not add a separate source/methodology/scope chapter when that directory
already supplies the links.

Group the job directory by hiring company, keeping that company's roles
consecutive. In a full directory, use separate company, position, location
and original-link columns.
In the PDF, show a shared company name in a visibly merged cell spanning its
roles: internal row dividers must not cross that company cell. If the renderer
cannot merge cells, repeat the full company name on each row. Repeat it in plain
Markdown tables, which have no row spans; do not leave a blank company cell under
a full-width row divider. When a group crosses a page, repeat the company name
on the new page. Preserve each role's full title and distinct links, including
the city/ID grouping rules above. Company grouping does not merge different
roles or imply identical vacancies.

For a short comparison with one link per job, the opening table can also
serve as the directory. Use `公司 | 职位原文 | 区域 | 建议与理由` or
`Company | Job posting | Location | Application advice` in the reader's language. Link
the full title to its captured posting. A shared city can appear once
above the table. Keep the district when it affects the commute. Separate
required `not_selected` links below the advice and label any summary-only
leads. See the [linked title labels](../search-coverage.md).

For a longer list or grouped openings, keep the first choice clickable up
front and put the complete directory after the recommendations. Paginate it
by the rendered height of whole entries, including their links.

Keep the captured employer and full title together on the row with their
own link. If using a local company name, keep the original in parentheses,
for example 字节跳动（ByteDance）. A card with no individual URL stays a
named lead without a clickable target until a matching source supplies one.
Do not send the reader hunting for a description that appears in no title.
Use the row's actual company and title when naming what to check next.

## The consultation-report pattern

Name the roles or the career change in the title. Keep instructions and
employer verdicts out of it. For example, “值班经理与储备店长岗位对比” identifies
the choice. The first sentence can then say “建议先问必胜客嘉定方泰店的排班。”
Keep a requested shift in the advice until the employer confirms it.

Read just the opening lines and first comparison as the applicant.
Which exact job should I open, what do I do there, and why skip the other
one? Put the decisive condition in the opening and explain each choice
beside its link. Limit the judgment to that vacancy, even if another job
at the same employer is a poor fit. Distinguish a job worth applying to
now, one worth a question, and one to leave alone. If none clear the
client's constraints, say so. If a posting may be stale, put its date
and the need to confirm it is open beside the decision. Never promote a
summary, inaccessible listing or repost to fill a slot.

- **Ready to apply.** Point to the posting, explain how to apply there and
  name one experience to lead with. Follow the employer's submission
  instructions. Name a CV file only when it exists.
- **Ask first.** In the opening, say what to do if the question cannot be
  answered. An unresolved hard limit can warrant holding off. A preference
  may be worth raising later. Separate what the client can check now from
  what only the employer knows. If the posting asks for experience missing
  from the CV, name the requirement and what the CV actually shows. The
  client may have left relevant work out. Treat training or credit for a
  related project as a question until the employer confirms it.
  Give a short message if a contact is listed.
  Never invent a chat button, phone number or inbox. Explain which reply
  would justify applying, how to submit then, and where to turn if nobody
  replies. Keep CV edits together after the deciding condition.
- **Skip.** Compare the requirement with the client's actual experience or
  constraint. Mentioning a year of store management means little without
  saying why training two colleagues does not establish it. Do not assign
  outreach or preparation for a role already ruled out.

Explain surprising rankings. A five-year requirement can be worth asking
about when it includes retail projects the reader has worked on, while a
two-year requirement specific to ERP implementation can rule out the other
opening. Count verified project months separately from total employment.

Keep the priority table, numbered key jobs, remaining tradeoffs, ordered
preparation steps, interview practice and linked directory where applicable.
For each key job connect a real task to the client's work, explain the
decisive gap and give an action. Use meaningful headings instead of repeating
“匹配依据 / 经验缺口 / 投递准备” under every job unless a template requires them.
When two roles use the same project, describe it once and show the different
questions each team might ask. Give company, full title, location, reading
status and usable original links in the directory. Use PDF bookmarks in
short reports and a linked contents list in longer ones.

## Keep job identities consistent across sections

Keep job identities consistent across the priority table, detailed sections
and directory. Prefer an unnumbered company-grouped directory: company, full
job title and original link identify the role without an awkward reordered rank
sequence. If the user requests displayed job numbers, retain each number across
sections; do not renumber merely because company grouping changes row order.
If a section promises the key or priority jobs,
its selection and order must follow the stated priority list; put the remaining
jobs in the remaining-jobs section. A deliberately different selection needs a
clear section label and a reason visible to the reader. An internal limit on
how many jobs were mapped is not a reader-facing reason to call lower-priority
jobs the priorities. Check the job identities and numbers, not just the counts.

## Two more questions for the full-report review

Add these to the reader questions in `report-writing.md`, "Review the rendered
report before delivery":

- Do the priority list, key-job section, remaining-job section and directory
  refer to the same jobs, keeping any displayed numbers stable? Check identities
  and order; correct an unexplained mismatch even when all section counts are
  correct.
- Can I click the right job without scrolling to the end? Check the first
  visible title and PDF link against the original posting, including which
  team, store or city it is. Inspect company groups across page breaks and
  keep every Markdown row's company identifiable.
