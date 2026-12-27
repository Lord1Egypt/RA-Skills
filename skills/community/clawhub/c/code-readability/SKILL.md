---
name: code-readability
description: Explain, review, or improve code readability. Align the reader’s mental model with domain concepts and code. Preserve behavior when refactoring.
metadata:
  language: en
  translation_of: code-readability-cn
  version: 0.2.1
---

## Align the reader’s mental model and the code

Use domain facts to check both the reader’s understanding and the code.

- **Help readers understand.** Use accurate, familiar terms. Draw on examples as needed to explain relationships, rules, and design decisions.
- **Improve how code communicates.** Let structure reveal purpose and interfaces convey behavior. Reduce what readers need to know.

Match depth to the task. Callers need the contract, explanations need the rationale, and changes require understanding impact and constraints. Stop when readers know enough for their task.

## Identify reading obstacles

At the point of use, distinguish essential domain knowledge from extra work the code imposes. Report only obstacles supported by evidence.

- **Misleading** — Could a name suggest the wrong responsibility or behavior?
- **Unclear** — Can readers explain the intent, rules, and constraints after reading?
- **Demanding** — What extra state, reasoning, or navigation does understanding require?

| Reading cost | Evidence | Try first |
|---|---|---|
| Guessing | Overloaded or misleading names, bare boolean arguments, unclear units | Make responsibilities, operations, and units explicit. |
| Memory | Multiple names for one concept, reassignments, state kept in sync | Remove needless aliases, limit mutable scope, and avoid storing derived state. |
| Reasoning | Multiple negations, nested branches, scattered checks | Name intermediate conclusions and handle special cases with guard clauses. |
| Navigation | Pass-through layers, scattered logic, implicit callback chains | Remove unnecessary indirection. |
| Background knowledge | Implicit protocols, time zone conventions, compatibility constraints, exceptions | Check the source. Record contracts, rationale, and boundaries in interfaces, tests, or comments. |

## Choose a change using design principles

Choose the smallest change that removes the obstacle. When callers repeatedly supply, convert, or explain the same information, check the source first. Reject local simplifications that make the whole harder to understand.

| Principle | Expert guidance | How to apply it |
|---|---|---|
| **Reveal purpose through structure** | Martin’s Screaming Architecture | Let readers go directly from a business question to the corresponding behavior. |
| **Keep concepts accurate and consistent** | Evans’s ubiquitous language and Jackson’s concept design | Test purpose and boundaries against real scenarios. Within a context, use one name per concept. Different names should signal different meanings. |
| **Make ownership clear** | Parnas on information hiding and Beck on reading order | Keep related rules and state together. Present information when readers need it. |
| **Hide incidental complexity** | Ousterhout’s deep modules | Give complex implementations simple contracts. Reduce the concepts and dependencies readers must learn. |
| **Make behavior predictable** | Meyer on command-query separation and Jackson and Meng on synchronization | State preconditions, results, failure modes, and significant side effects. |

Choose concepts for fit first, familiarity second, and economy third. Supply missing meaning and omit what context conveys. Add concepts only when they reduce the overall effort of understanding the code.

## When refactoring, remove, then rewrite, then add

For reviews, give advice only. When refactoring, preserve all observable behavior and handle bugs separately. Preserve initialization behavior when moving declarations. Report changes to public interfaces, atomicity, or calling protocols as separate design proposals.

1. **Align understanding and capture behavior.** Explore relevant docs, use cases, code, and tests to verify domain concepts, terms, and rules. Ask only if a key ambiguity remains. Capture observable behavior and boundary cases with tests or examples. Verify each step.
2. **Remove redundancy.** Clear dead code and orphan references. Remove duplicate checks only after confirming all entry points enforce the same constraint.
3. **Rewrite what remains.** Add comments or abstractions only if obstacles remain. Explain which branches, invalid states, or repeated decisions the abstraction eliminates.
4. **Reread and summarize.** Check for clearer code at the point of use. Revert ineffective edits. Briefly describe changes to concepts and structure, what readers can now understand more easily, and the results of behavior checks.

## References

- [Bounded Context](https://martinfowler.com/bliki/BoundedContext.html) · [Vertical Slice Architecture](https://www.jimmybogard.com/vertical-slice-architecture/)
- [Screaming Architecture](https://blog.cleancoder.com/uncle-bob/2011/09/30/Screaming-Architecture.html)
- [Naming](https://www.oreilly.com/library/view/the-art-of/9781449318482/index.html) · [Ubiquitous language](https://martinfowler.com/bliki/UbiquitousLanguage.html)
- [Reading order](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch05.html) · [Chunk statements](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch11.html)
- [Abstraction levels](https://www.informit.com/content/images/9780132350884/samplepages/9780132350884.pdf) · [Intent and implementation](https://martinfowler.com/bliki/FunctionLength.html)
- [Command-query separation](https://martinfowler.com/bliki/CommandQuerySeparation.html) · [Flag arguments](https://martinfowler.com/bliki/FlagArgument.html)
- [Information hiding](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html) · [Deep modules](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=modularDesign)
- [Comments](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=comments)
- [Behavior examples](https://martinfowler.com/bliki/GivenWhenThen.html)
- [Mapping structure to behavior (concepts and synchronizations)](https://essenceofsoftware.com/posts/wysiwid/)
