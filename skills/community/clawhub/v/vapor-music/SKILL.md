---
name: vapor-music
description: Compose or edit Vapor Music scores, answer clip requests, share selected bars, or prepare DJ handoffs.
---

# Vapor Music

For a song, return one URL-safe ASCII link and a listening cue. For a clip request, return JSON alone.

Use the style library below. Audition several seeds. Keep the groove and vary the return.

```sh
vapor-music new --seed 4 > song.txt
vapor-music render - --out song.wav < song.txt
```

Listen through a change of section. Can you sing the hook back over the bass? If a bright attack masks the pitch, compare the phrase on a softer patch before rewriting the notes. Say when you could only check the score.

With shell access, run this command and fix warnings before sending.

```sh
npx -y https://github.com/vaportown/vapor-music/releases/download/v2.10.1/vapor-music-2.10.1.tgz check "<link>"
```

In these examples, replace `vapor-music` with the part of the line above from `npx` through `.tgz`.

Use `inspect "<link>" --offset N` for JSON diagnostics and UTF-16 completions. Pipe multiline text into `inspect -`.

## Propose or share a clip

From a source checkout, count bars and scenes from 1, including repeats. Edit one non-kit part.

```sh
node bin/vapor-music.mjs brief - --section 2 --part lead --instruction "Answer the held notes" < song.txt > request.json
```

Copy `example` to `take.json`. Change `clip` and set `model` to your model ID if known, or omit it. Preserve every other field.

```sh
node bin/vapor-music.mjs propose - --context request.json --response take.json < song.txt > proposed.txt
node bin/vapor-music.mjs excerpt - --start 5 --end 8 --part lead < proposed.txt
```

The proposal URL contains the whole score. Share the excerpt URL for the lead in bars 5 through 8. Omit `--part` for a mix when the bars have no overlapping transition. Briefs include production notes when the bus settings match one library mix. Refresh stale briefs.

## Use local vocals and samples

For a sung request, deliver rendered audio. The score URL alone plays the guide. Follow [the local singer](https://github.com/vaportown/vapor-music/blob/v2.10.1/docs/vocals.md#record-a-connected-line) to make a time-aligned `bf_emma` WAV, or use the supplied recording. Keep audio outside the score. For chops, add a second `emma` part whose `words` select syllables from the lead.

```sh
vapor-music pack - --take lead=line.wav --chop bits=lead < song.txt > pack.json
vapor-music check - --samples pack.json < song.txt
vapor-music render - --samples pack.json --stems mix < song.txt
```

Keep the [sample pack](https://github.com/vaportown/vapor-music/blob/v2.10.1/docs/samples.md) beside the WAVs. Use a fresh output directory. Omit `--chop` for the whole take alone.

For offline instructions, open `docs/vocals.md` and `docs/samples.md` in the package.

## Write the next track for a listening session

Save the copied DJ context as `brief.json`. Read `score`, `scene`, `bar`, `chord`, `tempo`, `key`, `meter`, `energy`, and `parts`. Match the downbeat for a blend or shift the feel for an echo-out.

Write a score or run `vapor-music new --context brief.json --style lofi --seed 29`. Check it, then run `vapor-music submit "<score or URL>" --context brief.json --id take-29`. Open the printed link in the listener's browser profile. Reuse the ID on retry and use a new one per take. Bare score links preview without queuing. Only the listening tab supplies `sessionId`.

## The format

Separate lines with `/`. Start with `v19.Title-Words`, followed by settings, parts, scenes, and `form=Intro.A.A.B`. A scene can repeat. Add `auto=off` to end at the written form.

- **Settings** include `tempo=120` (20–300), `key=C`, `key=Cm`, `key=D.dor`, `meter=3.4` (default 4.4), `swing=62` for eighths or `shuffle=58` for sixteenths (50–80), and `human=0` for exact timing (0–100).
- **Buses** include `space=hall.decay34`, `echo=8d.fb40` (time `4 8 8d 8t 16`), and `master=tape25.glue40`. `master=pump55.recover130` lets the first 8 ms of each kick through, then ducks the mix. The mix returns to full level 130 ms after the kick starts. Use `pump` 0–100 and `recover` 45–1600 ms.
- **Parts** begin with a lowercase letter. Declare `keys:epiano.cho30.rev20` once before the scenes. `drums:kimpact.human0` keeps the kit tight even with loose keys.
- **Scenes** begin with a capital letter. `A=chords:Am9,Fmaj7,C,G;keys:x-x-` plays one chord per bar. `C.G` splits a bar, `i9,bVII13` uses Roman numerals, and `C_E` puts E in the bass.
- **Fields** include `part:clip`, `drums.k:x---x---`, `bars:8` (repeat to length), `key:Fm`, `tempo:140`, `energy:60`, and `into:fill`. Sweep a scene effect with `pad.lp:400~9000` or the whole track with `bass:acid.lp400~9000`.
- **Inheritance** copies every field, including the ending. `B=A;chords:F,G,Am,Am;keys:.;into:.` changes chords, silences keys, and clears the ending.

### Clips

Separate bars with `,`. Short clips repeat. Each bar divides evenly into steps. In 4/4, eight steps give eighths, 16 give sixteenths, and 12 give triplets. `-` holds and `.` rests. `x-x-_xxx_x-x-_x---` divides the beats separately with a triplet on beat two.

- **Chords** read digits from the bottom of a voicing, then continue an octave higher. `x` plays the whole chord on any pitched part. On `rain` or `vinyl`, `x` plays the texture.
- **Bass** reads degrees above the chord root (`1` root, `5` fifth, `8` octave).
- **Melody** reads scale degrees. In minor, `3` is the minor third.
- Prefix a clip with `K` for key degrees, `R` for root degrees, or `V` for chord notes.
- Prefix a note with `u`/`d` for octave up/down, `s`/`b` sharp/flat, `a` accent, `g` ghost, `q` short, `p` glide, or `n` next chord. Write `Eb4` for a named note and `1+5` for simultaneous notes.
- Drums use `x` for a hit, `X` accent, `o` ghost, `1`–`9` loudness, `r` double, `t` triple, and `f` flam.
- Use `~name` for a pattern, as in `drums:~house`, `bass:~walk`, and `arp:~phase5`.

Chords join root and quality (`C`, `Dm9`, `G13sus`, `Bbmaj7s11`). Qualities include `m 7 maj7 m7 6 69 9 maj9 m9 11 13 dim dim7 m7b5 aug sus sus2 5 add9 alt`. Append `b5 s5 b9 s9 s11 b13` for alterations. Sharps use `s` as in `Fs`.

## The palette

<!-- palette:start -->
**Instruments** (family: how they read digits, then ids)

- keys: chords `piano` `upright` `epiano` `wurli` `dx` `clav` `harpsi` `organ` `church` `accordion`; melody `celesta` `toypiano`
- mallets: melody `vibes` `marimba` `xylo` `glock` `kalimba` `musicbox` `bells` `steelpan` `bowls` `gamelan`
- plucked: chords `nylon` `steel` `clean` `jazzgtr` `muted` `crunch` `shoegaze` `harp` `banjo` `pizz`; melody `koto` `sitar`
- bass: bass `ubass` `fingerbass` `pickbass` `fretless` `slap` `sub` `fuse` `b808` `reese` `acid` `moog` `fmbass` `pluckbass` `contour`
- bowed: melody `violin` `viola` `cello`; bass `contrabass`; chords `strings` `trem`
- brass: melody `trumpet` `mutetrumpet` `trombone` `horn`; bass `tuba`; chords `brass`
- winds: melody `flute` `clarinet` `oboe` `bassoon` `sax` `altosax` `panflute` `shakuhachi` `ocarina` `whistle` `harmonica`
- voice: chords `choir` `oohs` `hum` `vocoder`; melody `voice` `emma` `chop`
- lead: melody `shard` `filament` `saw` `square` `pulse` `sine` `tri` `sync` `fmlead` `chip` `glide`; chords `supersaw`
- pad: chords `prism` `warm` `stringpad` `glass` `choirpad` `sweep` `airpad` `shimmer` `poly`; bass `drone`
- pluck: chords `pluck` `sinepluck` `pulsepluck` `bell` `glasspluck` `stab` `celestial` `blip`
- drums: lanes `kit` `brushes` `kimpact` `k808` `k909` `k80s` `klofi` `perc`
- field: texture `surf` `rain` `wind` `brook` `birds` `insects` `fire` `vinyl` `hiss`

**Effects on a part** (number after the word): `hp` `lp` `lo` `mid` `hi` `tone` `ring` `drive` `fold` `crush` `disp` `comp` `lift` `cho` `pha` `fla` `rotary` `wow` `trem` `stut` `apan` `duck` `wide` `pan` `vol` `rev` `dly` `grain`. The common ones: `lp`/`hp` filter Hz, `drive`, `crush`, `cho` chorus, `pha` phaser, `trem`, `duck` (pump with the kick), `pan` -100..100, `vol` dB, and the sends `rev` (room), `dly` (echo), `grain` (cloud).

**Sound design** (varies by instrument) `cut` `res` `env` `atk` `dec` `sus` `rel` `det` `uni` `sub` `nz` `vib` `port` `pw` `bright` `fmx` `warp` `formant` `flip` `bend` `vowel`

**Playing** `words` `human` `vel` `oct` `reg` `gate` `vo` `n` `strum` `lag` `frame` (`oct1` up an octave, `vo=` close open shell rootless quartal power triad full cluster).

**Rooms** (`space=`) `room` `studio` `plate` `hall` `cathedral` `dark` `shimmer` `bloom`

**Scene endings** (`into:`) `chop` `brake` `cut` `crash` `fill` `build` `rise` `drop` `stop` `fall` `fade`

**Drum lanes**: `k` kick, `s` snare, `c` clap, `r` rim, `h` closed hat, `o` open hat, `p` pedal hat, `lt` low tom, `mt` mid tom, `ht` high tom, `rd` ride, `rb` ride bell, `cr` crash, `sh` shaker, `tb` tambourine, `cb` cowbell, `cl` clave, `wb` woodblock, `tr` triangle, `cgl` low conga, `cgh` high conga, `bgl` low bongo, `bgh` high bongo, `gu` guiro, `sn` finger snap, `tk` taiko.

**Drum idioms**: `~four` `~house` `~deep` `~techno` `~disco` `~synthpop` `~motorik` `~trance` `~rock` `~pop` `~citypop` `~funk` `~boombap` `~lofi` `~breaks` `~ballad` `~strut` `~bap` `~indie` `~anthem` `~postrock` `~half` `~trap` `~drill` `~hyperpop` `~digicore` `~industrial` `~hardtechno` `~overrun` `~dnb` `~jungle` `~garage` `~footwork` `~bossa` `~samba` `~son` `~dembow` `~afro` `~onedrop` `~steppers` `~salsa` `~cascara` `~cumbia` `~merengue` `~afrobeat` `~amapiano` `~rockers` `~ska` `~bodhran` `~swing` `~brush` `~shuffle` `~sixeight` `~waltz` `~pulse` `~heartbeat` `~ticks` `~taiko`

**Part idioms** (they follow the chords): `~hold` `~whole` `~halves` `~roots` `~eighths` `~pump` `~octaves` `~fifths` `~walk` `~two` `~bossa` `~tumbao` `~dub` `~synth` `~drive` `~slide` `~sprint` `~piston` `~gallop` `~relay` `~reply` `~coil` `~spring` `~sigh` `~hocket` `~upcut` `~order` `~stabs` `~offbeat` `~skank` `~charleston` `~push` `~clave` `~tresillo` `~chop` `~strum` `~folk` `~ballad` `~up` `~down` `~updown` `~alberti` `~broken` `~roll` `~cascade` `~ostinato` `~phase3` `~phase5` `~phase7` `~pedal` `~drone`

**Scales**: `maj` `dor` `phr` `lyd` `mix` `min` `loc` `hm` `mm` `hmaj` `phd` `dh` `lydd` `alt` `pent` `mpent` `blues` `whole` `oct` `hira` `insen` `yo` `ryukyu` `pelog` `chrom` (`key=D.dor`; bare `D` is major, `Dm` minor).
<!-- palette:end -->

## Composing structure

1. Choose a tempo and key. Give each part a job.
2. Repeat a two- to five-note motif over four bars. Change its ending and leave space for a reply.
3. Inherit the loop. Thin the intro, change chords for B, or lift the arp with `arp.oct:1`.
4. Try a gap before a return. `into:build2` rolls over two bars. `into:chop6` repeats the first sixth of the last beat six times, `into:brake` slows the last beat, and `into:cut` mutes the last half beat.
5. Set `form=Intro.A.A.B.A.Break.Peak.Peak.B.Out` and end with `into:fade`. At 120 bpm in 4/4, these 10 four-bar scenes last 80 seconds. A longer form with 16 four-bar scenes lasts 128 seconds.

Match loudness. Mute kick and bass in turn. Shorten the bass tail or high-pass its double if the hook disappears. Check the verse and the drop.

### Pass a hook between two plucks

Write `l:pulsepluck.pan-40.vol-3` and `r:pluck.pan40.warp55`. In the verse use `l:~relay;r:~reply`. In the chorus use `l:~coil;r:~spring`. Each player fills the other’s rests. Try `r:~upcut` over a two-bar drum break with `r.disp:80_210~900` to sweep the attack. Push `r.fold:45` on the last return. Keep the sub centred. Write instrumental scores for the browser. It plays `emma` as a sine guide.

## Starting points

| Style | Tempo | Time | Bottom | Accompaniment |
|---|---|---|---|---|
| deep house | 119 | `shuffle=57` | `contour` pickups | late `wurli` ninths, `organ` answers, and congas |
| disco | 120 | `~disco` | `fingerbass` octaves | clip the guitar chords and answer horns with piano thirds |
| industrial | 146 | `kimpact` | gated `fuse` | low `reese` riff, filtered noise, and sparse low toms |
| techno | 132 | `k909` `~techno` | `acid` `~synth` | one chord; `sweep` pad with `lp` sweep |
| hyperpop | 164 | `kimpact` `~digicore` | `fuse` `~sprint` | `filament` over `~relay` and `~reply` |
| drum and bass | 172 | layer `kimpact` and `kit.hp180` | `reese` over `sub` | slide the synth hook, ghost the snare, and delay one backbeat an eighth |
| rage trap | 158 | clap on three, rolling hats | sliding `b808` under `fuse.hp160` | stutter `supersaw`, then switch to double time |
| lo-fi | 78 | `klofi` `~lofi` | `ubass` | `wurli`, `nylon`, and `vinyl`; `shuffle=58`, `master=tape25` |
| funk | 104 | `kit` `~funk` | `slap` | `clav`, `muted` `~chop`, 9th chords, and `space=room` |
| city pop | 94 | `k80s` | descending `fretless` | hold a soft `pulse` over `epiano` ninths and `stringpad` |
| synthwave | 96 | `k80s` `~synthpop` | `fmbass` `~eighths` | `warm` pad, `pulse` lead, and `blip` arp |
| rock | 128 | `kit` `~rock` | `pickbass` `~eighths` | `crunch.vo=power` and `organ` |
| bossa nova | 132 | `brushes` `~bossa` | `ubass` `~bossa` | `nylon` `~bossa` and `flute`; maj7 and 69 |
| dub | 74 | one drop | `fingerbass` pickups | trade offbeats between guitar and organ, then leave space for a snare echo |
| piano waltz | 79 | `meter=3.4` | descending bass | move an inner voice under a melody that crosses the bar line |
| reggae | 74 | `kit` `~onedrop` | late `fingerbass` | split guitar and organ, pair sax and trumpet, and echo the flute |
| jazz | 140 | `brushes` `~swing` | `ubass` `~walk` | `piano.vo=rootless` `~charleston`; `swing=66` |
| ambient | 66 | None | None | `airpad`, `bowls`, `celestial`, and `surf`; `space=shimmer` |
| minimal | 120 | None | None | `marimba` `~phase3`, `vibes` `~phase5`, and `piano` `~phase7` |

## Use the style library

In a source checkout, run `node bin/vapor-music.mjs demo` for numbered cues and style IDs. Read `demo trap notes` for the production choices, passage bars, and edit request. Use `demo 1 source` for the generated sketch, `demo 1 a` for the published mix, and `demo 1 b` for a phrase edit. Use the same number or style ID throughout a comparison.

Run `node bin/vapor-music.mjs produce --style trap --seed 7` for a new instrumental with that style’s mix. Compare seeds at similar loudness. Keep one and rewrite the weak passage. Render the approach, the change, and the return.

Give the title, take, and time. Isolate a dry click by muting drums, then keys. Darken a harsh solo before adding reverb. For a stiff groove, vary the kick against the bass. If the tune feels mechanical alone, delay an entrance or change where the answer lands. Save the winning change in the style’s production notes.

## Complete example

The organ answers the piano over a swung house beat.

```text
https://vapor.town/music/v19.Glass-Hours/tempo=119/key=Fm/shuffle=57/space=dark/echo=8d.fb38/d:k909/b:contour.gate76.vol-4/keys:wurli.vo=rootless.n3.lag15.cho39/p:warm.hp280.duck50/l:organ.rotary60.dly24.rev48/Intro=chords:i9,i9,bVIImaj9,bVIImaj9;keys:...x--....x-....,......x--..o..x-;p:x;p.lp:500~2100/A=Intro;d:~house;b:..1--..g1..5--.3.,..1--.1....3--5.;p.lp:./B=A;chords:bVImaj9,bVImaj9,iv9,V7sus;l:K.,..5-3-2-,1---.3-2,1-----../Break=Intro;p.lp:1700~500/Peak=B;d.sh:..57..35..64..56;l:K.5-3-.2-,1---.5-3,1---.3-2,1-----../Out=A;b:.;into:fade/form=Intro.A.A.B.A.Break.Peak.Peak.B.Out
```

## Changing a score

Preserve unrelated text. Extend a scene by inheritance and append it to `form=`, or run `evolve "<link>" --steps 3`.

## Mistakes to avoid

- Wrong case for parts (`keys`) or scenes (`A`).
- An extra step (`1--5-1--` has eight steps).
- Spaces, `#`, `|`, quotes, or line breaks inside the score.
- Writing every scene out in full instead of inheriting.
- A melody that never rests, or six parts playing continuously without dynamics.
- Documentation: https://vapor.town/music/docs
