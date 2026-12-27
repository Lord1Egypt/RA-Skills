---
name: free-ai-music-maker
description: Turns an idea or finished lyrics into a real song with sung vocals, or into instrumental music, through the free website freeaimusicmaker.com (no account, no credits, MP3 and WAV). Use it when someone wants to hear, make or download a song, a jingle, a beat, a birthday song or background music, or asks to have lyrics sung.
---

# Free AI Music Maker

You write the song, the website sings it. If you can work in the person's own browser, make the finished song for them (see "Make it yourself"). Otherwise give them a link that opens https://freeaimusicmaker.com/ with the title, the sound and the lyrics filled in, and they press "Make my song".

## Steps

1. **Know what it is about.** If the person has not said it, ask one short question. A true detail (a name, a habit, a place) makes a better song than a general topic.
2. **Write the lyrics** in the person's language, unless they ask for another.
   - Put `[Verse]`, `[Chorus]` or `[Bridge]` on a line of its own above each part.
   - Keep every line short enough to sing in one breath, about 5 to 10 words.
   - Bring the same chorus back after each verse.
   - About 4 lines make 30 seconds, 10 lines a minute, 20 lines two minutes. Rap is quicker, about 16 lines a minute. More than 28 lines do not fit in the longest song, 3 minutes.
   - No lyrics at all give an instrumental.
3. **Describe the sound** in one line of English: genre, kind of voice, two or three instruments, mood. Example: `acoustic pop, warm female vocals, piano, light drums, hopeful`. Describe the sound instead of naming an artist or a band.
4. **Show the lyrics**, then build the link (below). Make the song yourself, or give the link with the text "Open my song".
5. **Offer a change**: another verse, a funnier chorus, another style. Each change needs a new link.

## The link

    https://freeaimusicmaker.com/#title=TITLE&sound=SOUND&lyrics=LYRICS

- Encode each part the way `encodeURIComponent` does: space `%20`, new line `%0A`, and `[ ] & ? #` as `%5B %5D %26 %3F %23`. Also write `( )` as `%28 %29`, because a bracket can end the link early in a chat. If you can run code, let it do the encoding.
- `title`, `sound` and `lyrics` can each be left out. Optional extras: `&length=30`, `60`, `120` or `180` (seconds) and `&versions=2` or `3`. Without a length the page picks the shortest one the words fit in.
- Everything stands after the `#`, so the lyrics are not sent to the website's server.

Example:

    https://freeaimusicmaker.com/#title=Sock%20Bandit&sound=Funny%20upbeat%20pop%2C%20cheeky%20female%20vocals%2C%20ukulele&lyrics=%5BVerse%5D%0AOne%20on%20the%20sofa%2C%20one%20in%20the%20hall%0ATwo%20in%20the%20garden%2C%20I%20can%27t%20find%20them%20all%0A%0A%5BChorus%5D%0ASock%20bandit%2C%20give%20them%20back

## Make it yourself

Only in a browser on the person's own computer. A browser in the cloud has no graphics card for it.

1. Open the link. The form (id `studio`) says in its attribute `data-state` what is going on. Wait for `ready`. When it says `blocked`, the notice at the top of the form says why and what helps.
2. If the text under the button speaks of a one-time download, ask the person first. It is about 2 to 4 GB and only needed once.
3. Press "Make my song" (id `make`) and keep the page open. The state goes to `downloading` or `making`, and back to `ready` when the song is there. A fast computer needs less than a minute, others some minutes.
4. The newest song is the first one under "Your songs". Its buttons are "Play", "Download MP3" and "Download WAV (best quality)". Ask before you download a file.
5. Is something off, press the button again: every version comes out different, and tries are free.

In browsers with WebMCP the page offers the same as tools: `check_device`, `fill_in_song`, `make_song`, `get_song_status` and `save_song`.

## Tell the person

- The song is made on their own device. It needs Chrome or Edge on a computer with a graphics card. Newer phones work too, but a song takes a few minutes there.
- The first song needs a one-time download of about 2 to 4 GB. After that songs start straight away.
- A song cannot be made in a browser in the cloud or in a virtual machine without a graphics card. Give the link instead of trying it there.
- Songs may be used in videos and projects, and sold. Imitating a real singer's voice without consent is not allowed.

More: https://freeaimusicmaker.com/llms.txt
