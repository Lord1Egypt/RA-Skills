---
name: build-website
description: Build a responsive website around one working customer task, then verify the result locally on phone and desktop.
disable-model-invocation: true
---

# Build a website people can use

Use the project the user described. If you have no brief, ask one question about who will use the site and what they should be able to do. Wait for the answer.

## Decide what the visitor takes away

Read the project's own instructions and inspect the existing work before editing. Identify the visitor, the decision they face and the result they need. Choose one concrete action to complete. Write down what you expect the visitor to see before and after that action, including a way to check the result independently. Then build it.

For example, a bike repair visitor might want to budget for one visit. If a repair costs 20, a second costs 30 and travel costs 10 once, the estimate should go from 30 to 60 to 40 when the first repair is removed. With no repairs there is no visit fee. A saved estimate should agree with the screen. This is just an illustration. Derive the task and checks from this project's actual brief.

## Make the first version work locally

- Work in the existing stack and design system. Preserve unrelated edits. In an empty folder, a self-contained index.html with semantic HTML, CSS and JavaScript is a good starting point when the task can run in a browser alone.
- Lead with the decision or activity. Give the visitor useful content and a working control on the opening screen. Shape the layout, type and visual details around the subject. Use the owner's assets with permission. Mark sample data clearly and leave out invented endorsements, addresses and claims.
- Connect the main action all the way to its result. Derive a displayed result and any saved or printed version from the same state. Keep valid inputs on error, explain how to recover and let the visitor revise a choice. Use visible labels, keyboard focus, readable contrast and a result that assistive technology can announce.
- Stay local with disposable data. Keep secrets and personal records out. Do not deploy, buy, send messages, contact live services or modify live data. When a real integration is missing, make the local part useful, name the boundary on screen and leave the external action unsubmitted.

## Verify and hand over

Open the result locally using the project's supported tools. Try the main task at a narrow phone width and a wide desktop width, with keyboard as well as pointer input. Change a choice after seeing the result, then exercise the most revealing empty or error state. Compare what actually happens with your independent expectation. Inspect saved output or reload when relevant. Repair failures and rerun the affected checks.

Leave a working project and give the shortest way to open it. Report what you tested, what you observed, and any unverified behavior or dependencies for a public launch. If browser access is unavailable, say so and give exact manual checks. A successful build alone does not establish that the visitor can finish the task.
