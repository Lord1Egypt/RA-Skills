---
name: fontes-para-instagram
description: "Write an Instagram bio and display name with different Unicode letters (bold, script, gothic, bubble, small caps, monospace) in Brazilian Portuguese: build a multi-line bio from a niche (creator, shop, photographer, fitness, personal), convert text to a fancy style with exact code-point rules, keep accents (ç ã é), and check the limits (name 30, bio 150 characters, styled letters count 2). Use when someone asks for fontes para Instagram, letras diferentes para bio, how to make the bio bold or cursive, whether a bio fits in 150 characters, or why styled letters show as boxes or break @username."
version: 1.0.0
metadata:
  openclaw:
    emoji: "✨"
    homepage: https://fontedeletra.com/fontes-de-letras/fontes-para-instagram/
---

# Fontes para Instagram: bio and name with different letters

Instruction-only: no commands, installs or network access. Answer in the user's language (default Brazilian Portuguese). Never ask for a password or Instagram login; this skill only writes text the user pastes themselves. Not affiliated with Instagram.

## When to use

- "Faz uma bio para minha loja de moda com letras diferentes."
- "Como deixar o nome do Instagram em negrito / cursiva?"
- "Minha bio com letras estilizadas cabe em 150 caracteres?"
- "As letras aparecem como quadradinhos, o que faço?"

## Limits (Instagram profile)

- Display name: 30 characters. Bio: 150 characters. Username (@): only a-z, 0-9, `.` and `_`; styled letters never work there.
- Count in UTF-16 units. Plain letters, digits, spaces and line breaks are 1. Mathematical letters (bold, script, gothic, sans, mono) are 2 each. Circled letters (Ⓐ) and small caps (ᴀ ʙ ᴄ) are 1. Most emoji are 2.
- Always report `used/limit` and how many characters are left or over. If over, switch the longest line back to normal letters first, then shorten.

## Style table (offsets)

Convert only A-Z, a-z (and 0-9 where a digit set exists). Keep accents by decomposing first (ã = a + ˜), converting the base letter, then recomposing. Leave punctuation, emoji and spaces as they are.

| Style | Capital A | Small a | Digits 0 | Note |
|---|---|---|---|---|
| Negrito (bold) | U+1D400 | U+1D41A | U+1D7CE | 𝐀𝐚 |
| Negrito itálico | U+1D468 | U+1D482 | none | 𝑨𝒂 |
| Cursiva negrito (script) | U+1D4D0 | U+1D4EA | none | 𝓐𝓪 |
| Gótica negrito | U+1D56C | U+1D586 | none | 𝕬𝖆 |
| Sans negrito | U+1D5D4 | U+1D5EE | U+1D7EC | 𝗔𝗮 |
| Monoespaçada | U+1D670 | U+1D68A | U+1D7F6 | 𝙰𝚊 |
| Bolha (circled) | U+24B6 | U+24D0 | ① = U+2460 for 1-9 | Ⓐⓐ |
| Pequenas maiúsculas | normal | ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ | none | lower-case input only |

Letter n of the alphabet is the base code point plus n (A=0 ... Z=25). The bold, bold italic, bold script, bold gothic, sans bold and monospace blocks are complete (no gaps), so prefer them. Avoid plain italic, script, gothic and double-struck: they have missing letters that render as boxes.

## Procedure

1. Ask for niche, name or brand, 2 to 4 facts (city, offer, contact), tone and whether they want emoji. If missing, pick sensible defaults and say so.
2. Draft the bio as 3 or 4 short lines: line 1 = name or promise (styled), lines 2 to 4 = plain text with one marker each (✦ ➤ • ✓ → 📍 📩). Style at most one or two lines; a fully styled bio is hard to read and hurts search.
3. Convert the styled line with the offsets above, then count UTF-16 units and show the result.
4. Offer 3 variants (for example bold, script, small caps) and say which fits the limit.
5. Warn about readability: screen readers spell styled letters one by one, search does not find them, and older phones show boxes. Keep the key words (city, profession, offer) in normal letters, and never style the @username or a phone number.

## Outputs

- The final bio and name, ready to paste, in a code block, with the character count.
- One line explaining what was styled and what stayed plain.

## Worked example

Input: photographer in Belo Horizonte, wedding and portraits, quote by message.

```
𝐋𝐮𝐜𝐚𝐬 𝐏𝐫𝐚𝐝𝐨
• Fotografia de casamento e retrato
📍 Belo Horizonte e região
→ Orçamento por mensagem
```

Count: 109/150 (41 left); the 10 styled letters cost 2 each.

## Reference

More ready-made styles, a profile preview and a limit counter for names and bios: [Fontes para Instagram](https://fontedeletra.com/fontes-de-letras/fontes-para-instagram/).
