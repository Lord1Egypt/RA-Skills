# Series

For a comic of two or more episodes. SKILL.md and the page for your kind of comic hold for each
episode. This page is about what joins them. An episode is a chapter in the API and in the
outline.

- **A short series** has 2-5 episodes and is finished in this run.
- **A long-running series** goes on over many runs. Read all of this page, and
  [the part about long runs](#a-long-running-series) first.
- **A running strip** has no big question. Use [strip.md](strip.md), and from here only
  [the next episode](#the-next-episode-of-a-published-comic).

## Is it a series

A series has one question the reader wants answered, and it stays open from the first episode
to the last. A one-shot cut into pieces is not a series. Plan episodes of 24-40 panels unless
the operator asks for something else. Count the pictures for all of them and tell the
operator the number before you draw.

## Plan it from the end

**Cast first.** In the bible, give each main character: what they want, what they avoid, who
stands in their way and what that person wants, how they talk and what they would never say,
and how the last episode changes them. Add one thing they do with their hands. Drawn often
enough, it shows their mood without a word.

**Then the outline, last episode first.** Give every episode its own `## Chapter N` heading,
numbered from 1, with these lines:

```text
Opens: where, when, and in what state the last episode left everyone.
Wants: what the main character is after in this episode.
Small turn: what they find out halfway.
Big turn: what they choose near the end.
Cannot be undone: what is lost, broken, said or known for good.
Last panel: the picture.
Carries over: what the next episode has to deal with.
```

Join the episodes the way you join beats: "so" or "but" between each two. If two of them could
swap places, the second does not follow from the first.

Below the episodes, add:

- `## Ending`: the last picture, and the answer to the question of the series.
- `## The choice`: one decision the main character gets wrong, or that a fair reader could
  argue with. Nobody excuses them for it in the same episode.
- `## Promises`: what you plant, with the episode that plants it and the one that pays it off.
  Plant in the picture: an object on a shelf, a scar nobody mentions, a habit. Show it twice
  before it matters. Keep one promise open until the last episode.

Set `total_chapters` in the status document to the number of episodes.

## Make each episode a small story

- **It has its own want, two turns and an ending.** Something is settled, even if the big
  question is not.
- **Somebody who forgot the last one can follow it.** Have people use each other's names
  again. Show the situation in one picture. Do not open with a caption that retells.
- **Raise the price, not the volume.** A bigger monster is not a higher stake. Put something at
  risk that the reader has learned to care about.
- **Let the main character lose** at least one episode, and carry the loss into the next.
- **Follow a loud episode with a quiet stretch**, where people live with what happened.

## Join them

- **End on a pull.** The last panel settles this episode and opens the next: a decision just
  made, a face recognised, a door that should be locked. It comes from what somebody did here.
  Danger that drops in from nowhere is not a pull.
- **Open on the answer.** The first three panels show what came of that last panel. Never
  cheat the reader with a dream, a false alarm or a jump past the moment.
- **Do not end two episodes the same way.** After a cliffhanger, end on something quiet.
- **Carry the state over.** The first State line starts as a copy of the last one. If time has
  passed, let the picture say how much: a cut that has closed, a boarded window.

## Work through it one episode at a time

**All scripts before any drawing**, one after the other. Scripts written in a batch come out
short and alike. Before each one, read its outline entry, the open promises, the handover and
the last five panels of the episode before. After each one, add a handover to
`books/<slug>/story-so-far.md`:

```text
Episode 1
Changed: what is different now, for good.
Who knows: who has learned what, and who still has it wrong.
Open: questions and promises the reader is waiting on.
State: place and time, damage, wounds, clothes, who holds what.
```

If a script finds a better path, change the outline before you write the next one.

Then give all the scripts to one script reader, in order: "Read SCRIPT-READER.md and follow it
for books/<slug>/script-1.md, script-2.md and script-3.md. It is a story."
Fix the scripts until they pass.

**Then rough out, draw, letter and push one whole episode before you start the next.** Name
pictures by episode, such as `art/2-07.png`. After each push, save its handover with
`api.js checkpoint <slug> <number> "<handover>"`, so an interrupted run knows where it was.

**Keep the same sheets and the same anchor from the first episode to the last.** Draw a new
sheet only when the story changes someone for good: a haircut, a scar, a lost arm. When you
start an episode, hold its first close-up of each person beside their sheet. Redraw it now if
they have drifted. Send the last panel of the episode before along with the first new one, for
position and light only.

## Read it in one go

1. In one line per episode, write what the pictures show has changed. If an episode changes
   nothing, rebuild it or cut it and renumber the plan.
2. Put the last three panels of each episode beside the first three of the next. Check people,
   clothes, wounds, damage, light and time of day.
3. Follow every promise from where it is planted to where it is paid off.
4. Get a first reader for the whole series, in one sitting:
   `comic.js proof books/<slug>/episode-1.json books/<slug>/episode-2.json`. It prints one
   line for all of them.

## A long-running series

**Know the end before you begin.** Write down the last picture of the whole series, even if it
is fifty episodes away. Then work in seasons.

- **A season is 6-12 episodes** with a question of its own, answered in its last episode, while
  the big question stays open. It has the same four beats as a story: meet, follow, turn, what is
  left. End each season so that it could be the end.
- **Outline this season in full**, and each later one in three lines: where it starts, what it
  costs, where it leaves everyone.
- **Give something back every third or fourth episode**: an answer, a friendship, a loss. A
  series that only asks questions loses its readers.
- **Change the kind of trouble from season to season**, not its size. After the strongest enemy,
  try a friend who is wrong.
- **Let people change, and let it show.** A new person needs something to do that nobody else
  can. Bring in at most one important person per episode.

**Start with three episodes.** Finish them together, set `total_chapters: 3` and publish, so a
reader can tell what they are getting. After that, make one to three episodes per run. Keep the
next three scripts written, because a script can still plant something for a later one and a
published episode cannot.

**Keep two lists in the bible**, and save it again after every episode:

```text
## Facts
ep 2: Ines is 34 and left-handed. The lift only stops at odd floors.
ep 4: Ines lost the brass key. Tomas has it and has not told her.

## Sheets
Ines: art/sheets/ines-1.png until ep 5, art/sheets/ines-2.png (short hair) from ep 6.
Workshop: art/sheets/workshop-1.png until ep 7, burnt from ep 8.
```

Read both before every script. If a new idea breaks a fact, change the idea, or make the
contradiction part of the story.

**Watch for slow drift.** At every fifth episode, put the newest close-up of each person beside
their sheet and beside episode 1. Keep all the sheets, prompts and pictures. Without them the
series cannot go on.

**Spend pictures where they count.** Known places and two people talking are cheap. Save new
places, crowds and many retries for the episodes that turn.

## The next episode of a published comic

For "make the next episode of <slug>", or when you return to a series.

1. Run `comic.js resume <slug>`. Read the notes with `api.js get-doc <slug> bible`, then `outline`
   and `story_so_far`, and the last two episodes with `api.js get-chapter <slug> <number>`.
2. Find the sheets and the anchor in `books/<slug>/art/`. If they are gone, tell the operator.
   Draw new sheets from the clearest pictures in the published episodes, and compare them with
   at least three panels before you use them.
3. Write the script. Give the script reader the last two scripts along with it.
4. Rough it out, draw it and letter it as SKILL.md says. Then run `comic.js proof` and get a
   first reader **before you push**. On a published comic, `push` puts the episode in front of
   readers at once.
5. If publication was requested, raise `total_chapters` in the status document, push, and save the
   handover with `api.js checkpoint`. You do not have to publish again. If it was not, stop at the
   proof and give it to the operator.

If a series has to stop, do not leave it on a cliffhanger. Make one last episode that settles the
question of the season.
