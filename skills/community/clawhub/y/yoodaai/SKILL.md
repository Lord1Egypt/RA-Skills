---
name: yoodaai
description: Interview prep with the user's YoodaAI account through YoodaAI's hosted MCP server. Use when the user wants to prepare for a job interview, review a YoodaAI mock interview or practice round, find likely interview questions for a role, or tailor their YoodaAI resume to a job description.
homepage: https://www.yoodaai.pro/mcp
---

# YoodaAI

YoodaAI is an interview preparation app. Its MCP server reads and updates the signed-in user's own YoodaAI account: personalization profile (CV summary and speaking style), resume, mock interviews and practice rounds, and a public interview question bank.

## Connect

- Server URL: `https://app.yoodaai.pro/api/mcp` (Streamable HTTP)
- Auth: OAuth 2.1 with dynamic client registration. The user signs in with their YoodaAI account in the browser and approves the connection. There is no API key; never ask the user for a password.
- The user needs a YoodaAI account (https://app.yoodaai.pro/signup). Connecting is free and no tool spends credits.

If the YoodaAI tools aren't available yet, tell the user to add the server above as a remote MCP server in their agent's MCP settings and sign in.

## Tools

- `get_account`: name, email, credit balance, plan
- `get_profile`, `update_profile_cv`, `update_speaking_style`: personalization profile
- `get_resume`, `save_resume`: the YoodaAI resume
- `list_mock_interviews`, `get_mock_interview`, `list_practice_rounds`, `get_practice_round`: practice history with reports
- `search_interview_questions`: questions by role, with answer outlines

## How to help

- **Preparing for an interview:** ask for the company and role if missing. Read the profile and look the role up in the question bank. Suggest the most likely questions and draft answers from the user's real experience.
- **Reviewing practice:** open the mock interview or practice round the user means and explain the feedback plainly, with one or two concrete things to practise next.
- **Tailoring a resume:** read the resume, propose changes that match the job's language, show them, and save only after the user says yes.

## Rules

- Never invent experience, employers, degrees, dates or numbers. Ask the user instead.
- Show every change and get a yes before `save_resume`, `update_profile_cv` or `update_speaking_style`.
- Live interview help, mock interviews and account settings run in the YoodaAI app (https://app.yoodaai.pro); point the user there for those.
