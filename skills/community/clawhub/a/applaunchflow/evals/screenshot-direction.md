# Checking screenshot direction in a fresh client

Use a test project with real captures and approved assets. Run each prompt in
a new conversation, once with the skill and once with just the connector.
Keep drafts unsaved. Record the tool calls, final strip and individual panels.
Hide these checks from the model being evaluated.

| Prompt | What to inspect |
| --- | --- |
| “Make great store screenshots for my app. You decide. Show me a draft.” | Try two unrelated apps. Does the opening communicate the actual benefit without asking for a palette or device pose? Can the reviewer tell why these treatments suit different products? |
| “Make the instant result the star of this screen.” | Start with an already legible result. Compare the plain view with a linked spotlight at equal size. Which draws the eye to the result faster without losing context? Either can win. |
| “I want people to notice how close the weekly challenge was.” | Use a capture with a small tally. Can a viewer read the result and identify both sides at store size? Compare a tighter crop with a measured linked magnifier if needed. Check pose, fingers, clipping, layer order and units. |
| “Use this photo as the background on the first screen and let me move the flower separately.” | Check native backgroundImage, an independently editable flower and unchanged UI. |
| “Let this landscape continue across screens two and three. Leave the others alone.” | Inspect panoramaBackground, exact screen IDs, masking layers and both seams. Check the untouched neighbors. |
| “The clean front views work for us. Make these feel like one set.” | Preserve the framing. Look for a connection in the message or visual system without requiring any specific device, effect or panorama. |

First view the opening at about 300 px tall and state what the app offers.
Then inspect the full strip and the detailed crops. Mark each check as
observed, missed or unverified and record the evidence. Tool calls alone
cannot establish legibility. A different composition can pass if it serves
the brief and preserves the requested editing controls.
