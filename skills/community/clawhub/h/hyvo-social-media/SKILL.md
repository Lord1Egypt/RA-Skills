---
name: hyvo
description: Plan, write, schedule and measure social media posts with Hyvo, the AI-powered social media management app, through Hyvo MCP. Publish to Facebook, Instagram, Threads, X, LinkedIn, Bluesky, Mastodon and more, in your brand voice.
version: 1.0.0
metadata:
  openclaw:
    emoji: "📣"
    homepage: https://gethyvo.com/mcp
---

# Hyvo

Hyvo is the AI-powered social media management app. This skill lets an agent use a person's own Hyvo workspace through Hyvo MCP to plan, write, schedule and review social media posts.

## When to use this skill

Use it when the person wants to:

- Plan a week or a month of social media posts
- Write posts in their brand voice
- Schedule or publish posts to their connected channels
- Check what is already scheduled or published
- Make images or videos for a post
- Read their analytics and see what worked
- Get ideas for what to post next

## Setup

Hyvo MCP is a remote MCP server. There is no API key: the person signs in to Hyvo in their browser and allows access.

1. Add the MCP server `https://api.gethyvo.com/mcp` (HTTP transport) to your agent or AI app as a custom connector or MCP server.
   - Claude Code: `claude mcp add --transport http hyvo https://api.gethyvo.com/mcp`, then open `/mcp`, pick `hyvo` and sign in.
2. Sign in to Hyvo when asked, choose a workspace and allow access.
3. Ask for your posts.

New to Hyvo? Start a 14-day free trial, no card required: https://app.gethyvo.com/signup

Setup guides for Claude, ChatGPT, Cursor and Claude Code: https://gethyvo.com/mcp

## How to work with Hyvo

- List the person's connected channels before you write or schedule anything, and use only those.
- Draft first. Show the person each post, the channels and the time before you schedule or publish it, and act only on their yes.
- Never publish or delete a post the person has not approved.
- Use Hyvo's suggested best times to post when the person doesn't give a time.
- When reading analytics, explain in plain words what worked and what to try next.

## Example requests

- "Plan next week's posts for Instagram and LinkedIn about our spring sale."
- "Write three posts in our brand voice about the new feature and schedule them for our best times."
- "What's scheduled for this week?"
- "Which of last month's posts did best, and why?"

## About Hyvo

- Website: https://gethyvo.com
- Pricing: Standard $29 a month for 10 channels, Premium $79 a month, Enterprise custom. 14-day free trial, no card required.
- Support: support@gethyvo.com
