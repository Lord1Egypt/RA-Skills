# Francis — I Am the System

The first brief was simple. A two-minute track had the right vocal, the right breaks and a finish worth keeping. Could it last another minute and a half without sounding like somebody hit repeat? And could the same recording open a DJ set?

| Arrangement | Runtime | Integrated loudness | WAV true peak |
|---|---:|---:|---:|
| Original stereo take | 1:59.92 | — | — |
| [Extended mix](../examples/system/extended.json) | 3:40.96 | −16 LUFS | −2.9 dBTP |
| [Club mix](../examples/system/club.json) | 5:28.37 | −16 LUFS | −2.8 dBTP |

The recipes contain the actual edits. The recording, lyrics and extracted stems stay with the artist. For a different edit with both sources included, try [The last hairpin](../README.md#setup).

## First, find the pulse

The analysis returned 152 and 76 BPM. Both describe the same pulse at different scales. The arrangement uses **152.025 BPM**, four beats per bar, with the grid anchored at **0.560 seconds** just before an attack. At roughly 1:07 the broken drums settle into a straight kick. Keeping the same grid through that change preserves the shift in feel. Neither mix needs a tempo or pitch change.

## Extended mix · keep the song in front

| Time | Edit | Why |
|---|---|---|
| 0:00 | Play the opening and first drop from the stereo take. | Let the listener recognize the track before changing it. |
| 0:38 | Pull the bass down over eight bars, then loop a two-bar drum bed with vocal fragments. | The original lead would give away the loop. The vocal answers change while the percussion repeats. |
| 1:29 | Answer the breakbeat with a short vocal, then repeat smaller slices. | The accelerating rhythm sets up the return to the original take. |
| 2:32 | Bring the first vocal idea back through a filtered break. | Give the straight kick somewhere to return from. |
| 2:51 | Alternate the straight kick and broken rhythm across four short phrases. | A familiar hook can support a different bass part on its return. |
| 3:29 | Return to the original final drive and decay. | Keep the ending the artist liked. |

## Club mix · give a DJ room

The club arrangement runs **208 bars**. The first 32 bars introduce the kick, then bass, then a short vocal tease. The first full breakbeat drop lands at **1:03.15**. Around **4:00** a straight kick holds the pulse under high-passed broken drums. A filtered drop in level clears space before the last peak.

At **5:03.11**, sixteen bars remain. The bass goes first. At **5:15.74**, the last eight bars leave kick and hats for the next track. The arrangement labels count bars from 1. Recipe source positions count from 0.

## Read the recipe like an edit sheet

Start with `clips` and follow the `name` fields. Each entry consumes timeline time. Its `layers` play inside that time. The expanding vocal answers use different offsets, gain, pan and filtering on short pieces of the isolated vocal. The reverse lifts reuse the accompaniment. The stereo master comes back for the moments where separation would cost too much detail.

The project files expect `master.wav` beside each recipe and `stems/{drums,bass,other,vocals}.wav` beneath it. The public recipes were rendered against the original private sources and compared byte for byte with the four reference exports on the original machine. For another track, map its own phrases and change the grid and duration guard. Only the arrangement ideas carry over automatically.
