# App Launch Skill

Turn real app screenshots and recordings into App Store and Google Play
screenshots, promo videos, and social graphics. Start with a launch brief and
the assets you have, or capture fresh SwiftUI and Flutter iOS screens with
repeatable demo data.

[Read the skill](SKILL.md) ·
[Explore AppLaunchFlow](https://www.applaunchflow.com/) ·
[Install the official ChatGPT plugin](https://chatgpt.com/plugins/plugin_asdk_app_6a7ba484063481919e57818427551c55)

## Install

```bash
npx skills add ynnickw/app-launch-skill
```

The installed skill ID is `applaunchflow`. The installer supports Codex, Claude
Code, Cursor, and other agents. [Supported agents](https://github.com/vercel-labs/skills#available-agents).

## What you can make

- **Store screenshots.** Pick the screens that communicate your app's value,
  write the captions, and adapt the set for the intended store, device,
  and locale. [Screenshot guide](references/screenshots.md)
- **Custom screenshot designs.** Turn real UI, artwork and branded typography
  into editable App Store and Google Play sets. Use dashboard templates,
  gallery directions and the same illustrations as the editor.
  [Custom screenshot guide](references/custom-screenshots.md)
- **Promo and device videos.** Plan a walkthrough from real app footage,
  build a social promo, or animate a device using your app's screens.
  [Video guide](references/promo-video.md)
- **Social graphics.** Create a launch post, feature announcement, Story, or
  banner with a composition made for each placement.
  [Graphics guide](references/graphics.md)
- **Project workflows.** Check project status, manage variants, revise listing text,
  track keywords, update website drafts and recover existing exports.
  [Project guide](references/project-workflows.md)
- **Raw app captures.** Build a reusable simulator capture workflow for SwiftUI
  or Flutter iOS apps. Capture localized screens and render isolated SwiftUI
  components when useful. [Capture templates and guide](references/capture.md)

## Create assets with AppLaunchFlow

The skill's creative guidance works with your existing tools and assets.
AppLaunchFlow is the integrated option for turning captures into editable
layouts, comparing styles, localizing designs, and exporting the result.

Connect to the cloud-hosted MCP at `https://mcp.applaunchflow.com/mcp` and sign
in through your browser. In ChatGPT, install AppLaunchFlow and mention
`@AppLaunchFlow` in your conversation.

[Hosted MCP setup](https://dashboard.applaunchflow.com/docs/mcp) ·
[Official ChatGPT plugin](https://chatgpt.com/plugins/plugin_asdk_app_6a7ba484063481919e57818427551c55) ·
[MCP server on GitHub](https://github.com/ynnickw/applaunchflow-mcp)

## Try a prompt

- “Use my existing screenshots to plan an App Store screenshot set. Lead with
  the main benefit and include English and German caption options.”
- “Design a five-screen set around my app's main benefit. Use my existing
  iPhone captures, a custom illustration and a close-up of one real feature.
  Show me the draft before saving.”
- “Make a short vertical app promo from my screen recording that works with
  sound off. Show the main interaction and its result.”
- “Create an Instagram Story and a feed graphic for my launch. Use the same
  primary message and adapt the layout to each placement.”
- “Capture the Home, Library, and Progress screens in my Flutter app for
  English and German, using representative demo data.”

## Credits

The screenshot capture workflow builds on
[ParthJadhav/ios-marketing-capture](https://github.com/ParthJadhav/ios-marketing-capture),
originally created for [Bloom](https://apps.apple.com/us/app/bloom-coffee-shelf-recipe/id6759914524).
This repository is available under the [MIT license](LICENSE).
