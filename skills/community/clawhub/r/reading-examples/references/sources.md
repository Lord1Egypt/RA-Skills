# Sources

The method draws on practical experience of requests that were read wrongly, and on the sources below. Three things shaped it.

- Agents stop at the named case, and they also go too far. A skill that only says "think wider" fixes one fault and feeds the other.
- Many requests that get misread have no "for example" or "etc" in them. There's one case, or a plain instruction that gets stretched or shrunk.
- Telling an agent that examples aren't a checklist often isn't enough, which is why step 2 is something you write down.

It was tested with and without the skill on requests that weren't used to write it. It helped with a good share of the hard ones and missed others, often because they needed a detail the agent had to go and find. The first draft made plain instructions worse by treating them all as samples, which is why step 1 comes first. On short, tidy requests it made little difference, because a good model reads those properly anyway.

These are the outside sources.

- Fei Xu and Joshua Tenenbaum, [Word Learning as Bayesian Inference](https://tallinzen.net/media/readings/xu_tenenbaum_2007.pdf) (2007). In a study of learning new words, adults shown one example often stretched it to the everyday kind, such as all dogs. Shown three that were all alike, they mostly kept to the narrow kind, such as Dalmatians. Step 2 uses this for what the named things have in common.
- Courts have rules for reading lists. [Ejusdem generis](https://www.law.cornell.edu/wex/ejusdem_generis) says general words after a list reach only things of the same kind as the list. The [canons of construction](https://www.law.uh.edu/faculty/adjunct/dstevenson/2018Spring/CANONS%20OF%20CONSTRUCTION.pdf) adapted from Scalia and Garner add that "include" introduces examples, that naming one thing can shut out others, and that permission for an act covers the steps it can't be done without. Those are behind steps 1 to 3.
- Gojko Adzic, [Specification by Example](https://manning-content.s3.amazonaws.com/download/d/5a22dfb-908c-408d-aaa1-46873b6b18c9/adzic_ch02.pdf). Successful teams start from the customer's goal and work out key examples with them. Developers and testers add edge cases, and the work isn't done until every example passes. Steps 2 and 6 draw on this.
- [Ambig-SWE](https://arxiv.org/abs/2502.13069). On software tasks, most models found it hard to tell a clear request from an unclear one. When they could ask about the unclear ones they did better, by up to 74 per cent, though it varied by model. Step 4 is there for that.
