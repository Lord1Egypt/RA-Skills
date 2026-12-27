# Picking a person or character

How to pick, set up and reuse the people who appear in the user's Zebracat AI videos.

---

## Three sources

| Source | What it is | Best for |
|--------|-----------|----------|
| **The user's photo** | A person made from one photo of the user or their mascot (`create_avatar_from_image`) | The user on camera, a brand mascot, a real likeness they own |
| **A saved character** | A person kept in the user's Library by title, description and picture (`create_character`) | Recurring characters in a series or a story |
| **A ready-made person** | Someone from Zebracat's catalogue (`list_avatars`) | Fast setup when any good face will do |

Default to the user's photo when they have one; otherwise a ready-made person. Whichever it is, the
person appears in AI videos as a reference picture and speaks with lip-sync in the paired voice.

## Browsing ready-made people

**MCP:** `list_avatars()` · **CLI:** `zebracat avatar list --human` · **REST:** `GET /avatars`

Each entry has a picture and an id. **Always show the pictures**: people pick faces by sight. Narrow
to 3–5 before showing:

- **Match the audience.** B2B/finance → polished. Lifestyle/DTC → warm, casual. Youth/gaming → energetic.
- **Match the wardrobe to the topic,** or make a new look later (Phase 2 of the skill).

## Saved characters

`list_characters()` shows the Library; `create_character(…)` saves one by title, description and
picture; `update_character(id, …)` changes it. They stay the same across videos. CLI:
`zebracat character list`, `zebracat character create`; REST `/characters`.

## Photo guidance

The person is kept exactly as in the photo, so a good photo matters:

- Front-facing, eyes to camera, face clearly visible (no sunglasses)
- Even, soft light; a crisp picture, not a thumbnail

Never "improve" the person: no beautifying, no changed clothes unless the user asks for a new look.

## Reuse across videos

- zebracat-video reads `Picture` and `Voice ID` from `AVATAR-<NAME>.md` and casts the person as an
  upload of kind `person`.
- One file per character: `AVATAR-CLEO.md`, `AVATAR-BRAND.md`, …
- Update the file (new look, new voice) rather than making duplicates.

## When no character is needed

Many videos (ads, stories, b-roll explainers) need no recurring person: the plan casts people from
the brief. Set up a character only when the user wants the same face across videos.
