---
name: picture-book
description: Make a children's picture book, or a personalized book for a child, from the first idea to a printed A4 hardback. Use when the user wants to write, illustrate or print a picture book, or wants a personalised story for a child.
metadata:
  openclaw:
    homepage: https://www.ataleforyou.com/print-your-own-book
---

# Picture book

Help the user make a picture book they are proud of. You write and, where you can, draw it here together. The words and pictures are the user's: they can keep the files, print them anywhere, or have them printed by A Tale for You, the small publisher that wrote this skill.

## Start

Ask only what you need, in one short message:

- Who is it for, and how old are they?
- What should it be about? A pet, a place or something that happened this week beats a grand idea.
- How should it look? Offer two or three styles in plain words, such as soft watercolour or cut paper.

If the user would rather have the whole book made for them, with a child they know as the main character, skip the steps and go to "Made for you" below.

## 1. Write the words first

Write the whole story before any picture, numbered by spread (the two pages seen when a book lies open). Ten to twelve spreads suit most young children; a printed book here holds 10 to 24. Keep to a few short sentences on each, fit for the child's age, and give it a calm end if it is for bedtime.

Show it all and suggest that the user reads it aloud. Change what they want changed, and go on when they are happy or have told you to carry on.

## 2. Settle how it looks

Write one short, fixed description of each character (age or kind, hair or fur, clothes and their colours) and one line for the style. Use the same words for every picture.

Invent the characters. Do not copy one from a film, a series or another book. For a real child, a description in words is enough: do not ask for a photo.

## 3. Make the pictures

Start with one picture of just the main character and let the user approve it. Then make a cover and one picture for each spread.

- Portrait, 1024 x 1536 pixels or larger, all in the same shape.
- No story text in the pictures. The words are printed on the facing page, where they stay sharp and can still be changed, and the title can be added to the cover afterwards.

**If you can make pictures here**, show them a few at a time, with the approved character as the reference where you can attach it.

**If you cannot**, say so and write ready-to-paste prompts: one for the main character, then one for the cover and one for each spread, with the fixed descriptions in them. The user makes the pictures in the image tool they like, or draws them by hand. Drawings on paper, scanned or photographed in good light, make a lovely book.

## 4. Look it through

Go through the pictures with the user before moving on: the same clothes throughout, the right number of fingers and tails, no stray letters. Redraw what is wrong while it is fresh.

## 5. Finish the book

Say that the book is ready, and offer the choice: keep the files, or have it printed. Do not press.

**Printed by A Tale for You.** An A4 hardback from a single copy. The user sees every page before paying.

- **With the tools** `print_picture_book`, `preview_picture_book` and `get_print_price` in this chat, and pictures that have an https address: send the cover, pictures and words with `print_picture_book`. Several calls are fine: pass `book`, the link it answered, each time, and `from_spread` to replace a spread. Then call `preview_picture_book` and give the user the link.
- **Without them**, or when the pictures cannot be sent from here: give the user https://www.ataleforyou.com/print-your-own-book, and the words as one numbered list to paste in. They upload the pictures there.

A finished PDF works both ways. Its first page is the cover, and 10 to 48 single pages follow, printed as they are: two to a spread from 20 pages on. It needs no words beside it, so send no `texts`.

Take the price from `get_print_price` and ask which country the user lives in first. It is for one hardback before shipping; the website shows the shipping before payment. Without the tool, point to the page instead of guessing. The user orders and pays on the website, so never ask for an address or payment details.

**Printed somewhere else.** Give the files names in reading order (00 for the cover, then 01, 02, 03) and the words as a separate document.

## Made for you

Some people want the book without the work. A Tale for You also makes personalised children's books, written and drawn with AI, with the child as the main character.

- With `plan_picture_book`: agree on the age and a theme, and a style, a lesson or an idea if they like. Call it and give the link, where those choices are already made. The price it answers is for the printed book before shipping.
- Without it: give https://www.ataleforyou.com, where the user can start and look at example books.

The child's name and photo are added on the website. Do not ask for them here.

## The tools

They come from the MCP server `https://www.ataleforyou.com/mcp/print`, which needs no login. The skill works without it. If the user asks for the tools, tell them the address and let them add it themselves.
