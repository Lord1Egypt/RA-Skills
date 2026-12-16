---
name: code-readability
description: Review or improve code readability. Identify what makes code hard to follow and choose changes that preserve behavior.
metadata:
  language: en
  translation_of: code-readability-cn
  version: 0.1.1
---

## Identify reading obstacles

Start with the question the reader needs to answer. Point to the exact code and explain what makes it hard to follow. Report only obstacles supported by evidence.

| Cost | Where does the reader get stuck? | Evidence | Try first |
|---|---|---|---|
| Guessing | What does this term mean? | Overloaded names, bare boolean arguments, unclear units or bounds | Use domain terms, specify units, and give distinct operations explicit names. |
| Memory | What state must readers track? Where does it come from and who can change it? | Reassignments, flags kept in sync | Limit mutable scope, prefer returning results, and derive state when possible instead of storing a second copy. |
| Reasoning | What rule do these conditions express? | Multiple negations, nested branches, scattered checks | Name intermediate conclusions, handle special cases with guard clauses, and express each rule in one place. |
| Navigation | Which definitions must the reader open to answer one question? | Pass-through layers, scattered logic, implicit callback chains | Keep related code together and inline single-caller methods that only forward calls. |
| Background knowledge | What external fact explains this choice? | Implicit protocols, time zone conventions, compatibility constraints, exceptions | Check the source. Record contracts, rationale, and boundaries in interfaces, tests, or comments. |

## Choose a change

Weigh the work saved against any new burden on the reader. Choose the smallest change that removes the obstacle.

| Expert guidance | Ask | How to decide |
|---|---|---|
| Screaming Architecture by Robert C. Martin | Do top-level directories and module names alone tell readers what the software does and what users can do? | Organize top-level modules by business capability. Name use cases with concrete actions such as Borrow Book, Return Book, and Renew Loan. |
| Naming by Boswell and Foucher, ubiquitous language by Evans | What might the reader misunderstand? What term do domain experts use? | Check existing terminology. Include details that rule out misreadings and omit implementation details. |
| Reading order and statement grouping by Kent Beck | Does information appear when the reader needs it? | Try paragraph breaks for a continuous sequence. Preserve initialization behavior when moving declarations. |
| Abstraction levels by Robert C. Martin, intent and implementation by Fowler | Does the private method's name let readers skip its implementation? | Keep methods that convey intent. If readers must open several to understand one rule, consider modeling the related state and rules as a single domain concept. |
| Command-query separation by Meyer, flag arguments by Fowler | Can the reader predict the operation and its side effects at the call site? | Make intent explicit. Report changes to public interfaces, atomicity, or calling protocols as separate design proposals. |
| Information hiding by Parnas, deep modules by Ousterhout | Which decision can the module own alone? | Hide details callers can ignore. Keep the contract they need visible. |
| Comments by Ousterhout | Which facts remain unclear after reading the implementation? | Use names to express local intent. Cite the basis for external constraints and flag unknowns. |
| Behavior examples by Dan North and Chris Matts | Can a concrete scenario explain the rule? | Give the precondition, action, and expected outcome. If a boundary is easy to misread, add a neighboring case with a different outcome. |
| Mapping structure to behavior by Daniel Jackson and Eagon Meng | Can readers go straight from a user action to the code that implements it? | Identify the entry point and use synchronization rules to show which actions follow. |

## Simplify before adding structure

For reviews, give advice only. When refactoring, preserve all observable behavior and handle bugs separately.

1. **Capture behavior first.** Use tests or examples to record return values, exceptions, and side effects, including key boundary cases. Verify each small step against that baseline.
2. **Could you remove half the code and keep every feature?** Use this to find redundancy without setting a quota. Clear dead code and orphan references first. Drop duplicate internal checks only after confirming every relevant entry point enforces the same constraint.
3. **Decide whether an abstraction helps.** Identify the branches, invalid states, or repeated decisions the new structure would eliminate. Leave clear local logic alone.
4. **Reread from the original entry point.** Report the behavior checks and the work saved for readers. Revert your own edits that did not improve readability.

## References

- [Screaming Architecture](https://blog.cleancoder.com/uncle-bob/2011/09/30/Screaming-Architecture.html)
- [Naming](https://www.oreilly.com/library/view/the-art-of/9781449318482/index.html) · [Ubiquitous language](https://martinfowler.com/bliki/UbiquitousLanguage.html)
- [Reading order](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch05.html) · [Chunk statements](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch11.html)
- [Abstraction levels](https://www.informit.com/content/images/9780132350884/samplepages/9780132350884.pdf) · [Intent and implementation](https://martinfowler.com/bliki/FunctionLength.html)
- [Command-query separation](https://martinfowler.com/bliki/CommandQuerySeparation.html) · [Flag arguments](https://martinfowler.com/bliki/FlagArgument.html)
- [Information hiding](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html) · [Deep modules](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=modularDesign)
- [Comments](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=comments)
- [Behavior examples](https://martinfowler.com/bliki/GivenWhenThen.html)
- [Mapping structure to behavior (concepts and synchronizations)](https://essenceofsoftware.com/posts/wysiwid/)
