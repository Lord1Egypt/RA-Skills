---
name: vapor-music
description: Compose or edit Vapor Music scores, answer clip requests, direct a DJ set, or transcribe recordings.
---

# Vapor Music

Return one URL-safe ASCII link and a listening cue for a song, JSON alone for a clip request.

Compare seeds using a `source.style` ID from `vapor-music demo`.

```sh
vapor-music produce --style synthwave --seed 4 > song.txt
vapor-music render - --out song.wav < song.txt
```

Can you sing the hook over the bass across a section change? Say if you only read the score. Fix warnings.

```sh
npx -y https://github.com/vaportown/vapor-music/releases/download/v2.17.0/vapor-music-2.17.0.tgz check "<link>"
```

In these examples, replace `vapor-music` with the part of the line above from `npx` through `.tgz`.

Use `inspect "<link>" --offset N` for JSON diagnostics and UTF-16 completions. Pipe multiline text into `inspect -`.

## Propose or share a clip

Count bars and scenes from 1, including repeats. Add `--start 5 --end 8` to edit only those four bars. Kits need a lane, e.g. `--lane s` for snare.

```sh
vapor-music brief - --section 2 --part lead --instruction "Answer the held notes" < song.txt > request.json
```

Copy `example` to `take.json`. Edit `clip` or `voices` clips in order. Keep bar counts. Set `model` to your ID or omit it. Keep other fields.

`--also bass,drums.k` adds bass and kick. `--with-parts` adds read-only context. For `--sound` use one part, whole scene. Edit only `sound` with 1 to 8 listed controls.

```sh
vapor-music propose - --context request.json --response take.json < song.txt > proposed.txt
vapor-music excerpt - --start 5 --end 8 --part lead < proposed.txt
```

The proposal URL contains the whole score. Share the excerpt for bars 5 through 8. Omit `--part` for a mix away from transitions. Briefs include production notes when the buses match one library mix. Refresh stale briefs.

## Use local vocals and samples

For a sung request, deliver rendered audio. The score URL alone plays the guide. Follow [the local singer](https://github.com/vaportown/vapor-music/blob/v2.17.0/docs/vocals.md#record-a-connected-line) to make a time-aligned `bf_emma` WAV, or use the supplied recording. Keep audio outside the score. For chops, add a second `emma` part whose `words` select syllables from the lead.

```sh
vapor-music pack - --take lead=line.wav --chop bits=lead < song.txt > pack.json
vapor-music check - --samples pack.json < song.txt
vapor-music render - --samples pack.json --stems mix < song.txt
```

Keep the [sample pack](https://github.com/vaportown/vapor-music/blob/v2.17.0/docs/samples.md) beside the WAVs. Use a fresh output directory. Omit `--chop` for the whole take alone.

Split with `vapor-music media stems mix.wav --out layers`. Run `vapor-music media notes bass.wav --out a`. Compare `a/notes.mid` with the recording. Combine parts with `vapor-music media arrange a/notes.json b/notes.json --out band`. Supply `--key Dm --chords 'Dm,Gm,A7,Dm'` or treat C as a placeholder. See [models](https://github.com/vaportown/vapor-music/blob/v2.17.0/docs/media.md).

## Continue a listening session

In Studio DJ, read `deck.json` for marks and the queue. Respect pins and skips. Try `vapor-music set --deck deck.json --count 3`. Write a higher revision to `take.tmp`, then rename to `take.json`.

In the web player, save the copied DJ context as `brief.json`. Check the chord, key, tempo, meter, energy, and parts. Match the downbeat for a blend.

Check a score from `vapor-music new --context brief.json --style lofi --seed 29`. Run `vapor-music submit "<score or URL>" --context brief.json --id take-29`. Open the printed link in the listener's browser profile. Reuse the ID on retry and use a new one per take. Bare score links preview without queuing. Only the listening tab supplies `sessionId`.

## The format

Separate lines with `/`. Start with `v19.Title-Words`, followed by settings, parts, scenes, and `form=Intro.A.A.B`. A scene can repeat. Add `auto=off` to end at the written form.

- **Settings** include `tempo=120` (20–300), `key=C`, `key=Cm`, `key=D.dor`, `meter=3.4` (default 4.4), `swing=62` for eighths or `shuffle=58` for sixteenths (50–80), and `human=0` for exact timing (0–100).
- **Buses** include `space=hall.decay34`, `echo=8d.fb40` (time `4 8 8d 8t 16`), and `master=tape25.glue40`. `master=pump55.recover130` lets the first 8 ms of each kick through, then ducks the mix. The mix returns to full level 130 ms after the kick starts. Use `pump` 0–100 and `recover` 45–1600 ms.
- **Parts** begin with a lowercase letter. Declare `keys:epiano.cho30.rev20` once before the scenes. `drums:kimpact.human0` keeps the kit tight even with loose keys.
- **Scenes** begin with a capital letter. `A=chords:Am9,Fmaj7,C,G;keys:x-x-` plays one chord per bar. `C.G` splits a bar, `i9,bVII13` uses Roman numerals, and `C_E` puts E in the bass.
- **Fields** include `part:clip`, `drums.k:x---x---`, `bars:8` (repeat to length), `key:Fm`, `tempo:140`, `bars.meter:6.8`, `energy:60`, and `into:fill`. Sweep a scene effect with `pad.lp:400~9000` or the whole track with `bass:acid.lp400~9000`.
- **Inheritance** copies every field, including the ending. `B=A;chords:F,G,Am,Am;keys:.;into:.` changes chords, silences keys, and clears the ending.

### Clips

Separate bars with `,`. Short clips repeat. Each bar divides evenly into steps. In 4/4, eight steps give eighths, 16 give sixteenths, and 12 give triplets. `-` holds and `.` rests. `x-x-_xxx_x-x-_x---` divides the beats separately with a triplet on beat two.

- **Chords** read digits from the bottom of a voicing, then continue an octave higher. `x` plays the whole chord on any pitched part. On `rain` or `vinyl`, `x` plays the texture.
- **Bass** reads degrees above the chord root (`1` root, `5` fifth, `8` octave).
- **Melody** reads scale degrees. In minor, `3` is the minor third.
- Prefix a clip with `K` for key degrees, `R` for root degrees, or `V` for chord notes.
- Prefix a note with `u`/`d` for octave up/down, `s`/`b` sharp/flat, `a` accent, `g` ghost, `q` short, `p` glide, or `n` next chord. Write `Eb4` for a named note and `1+5` for simultaneous notes.
- Drums use `x` for a hit, `X` accent, `o` ghost, `1`–`9` loudness, `r` double, `t` triple, and `f` flam.
- Write `v086l12E4` for velocity 86 and 12 ms late or `e09v071x` for a snare 9 ms early.
- In 4/4, `tempo.rubato:-24_16_7` moves beats 2–4 for everyone. `keys.pedal:9900,9990` holds a piano for two beats, then three in the next bar.
- Use `~name` for a pattern, as in `drums:~house`, `bass:~walk`, and `arp:~phase5`.

Chords join root and quality (`C`, `Dm9`, `G13sus`, `Bbmaj7s11`). Qualities include `m 7 maj7 m7 6 69 9 maj9 m9 11 13 dim dim7 m7b5 aug sus sus2 5 add9 alt`. Append `b5 s5 b9 s9 s11 b13` for alterations. Sharps use `s` as in `Fs`.

## The palette

<!-- palette:start -->
**Instruments** (family: how they read digits, then ids)

- keys: chords `piano` `upright` `epiano` `wurli` `dx` `clav` `harpsi` `organ` `church` `accordion`; melody `bandoneon` `celesta` `toypiano`
- mallets: melody `vibes` `marimba` `xylo` `glock` `kalimba` `musicbox` `bells` `steelpan` `bowls` `gong` `gamelan` `tabla` `balafon`
- plucked: chords `nylon` `steel` `clean` `jazzgtr` `muted` `crunch` `shoegaze` `harp` `banjo` `pizz` `kora` `charango`; melody `koto` `sitar` `mandolin` `oud` `pipa` `tanpura`; bass `heavy`
- bass: bass `ubass` `fingerbass` `pickbass` `fretless` `slap` `sub` `fuse` `b808` `logdrum` `reese` `acid` `moog` `fmbass` `pluckbass` `contour`
- bowed: melody `violin` `erhu` `viola` `cello`; bass `contrabass`; chords `strings` `trem`
- brass: melody `trumpet` `mutetrumpet` `trombone` `horn`; bass `tuba`; chords `brass`
- winds: melody `flute` `clarinet` `oboe` `coranglais` `dizi` `bansuri` `quena` `bassoon` `barisax` `sax` `altosax` `panflute` `shakuhachi` `ocarina` `whistle` `harmonica`
- voice: chords `choir` `oohs` `hum` `vocoder`; melody `voice` `emma` `chop`
- lead: melody `shard` `filament` `saw` `square` `pulse` `sine` `tri` `sync` `fmlead` `chip` `glide`; chords `supersaw`
- pad: chords `prism` `warm` `stringpad` `glass` `choirpad` `sweep` `airpad` `shimmer` `poly`; bass `drone`
- pluck: chords `pluck` `sinepluck` `pulsepluck` `bell` `glasspluck` `stab` `celestial` `blip`
- drums: lanes `kit` `brushes` `kimpact` `k808` `k909` `k80s` `chipkit` `klofi` `perc` `skins`
- field: texture `surf` `rain` `wind` `brook` `birds` `insects` `fire` `vinyl` `hiss`

**Effects on a part** (number after the word): `hp` `lp` `lo` `mid` `hi` `tone` `ring` `swell` `tape` `drive` `fold` `crush` `disp` `comp` `lift` `double` `cho` `pha` `fla` `rotary` `wow` `trem` `stut` `apan` `duck` `wide` `pan` `vol` `rev` `dly` `grain`. The common ones: `lp`/`hp` filter Hz, `drive`, `crush`, `cho` chorus, `pha` phaser, `trem`, `duck` (pump with the kick), `pan` -100..100, `vol` dB, and the sends `rev` (room), `dly` (echo), `grain` (cloud).

**Sound design** (varies by instrument) `tune` `pick` `action` `palm` `pressure` `body` `cut` `res` `env` `atk` `dec` `sus` `rel` `det` `uni` `sub` `nz` `vib` `port` `pw` `bright` `fmx` `warp` `formant` `flip` `bend` `melisma` `vowel`

**Playing** `words` `pedal` `human` `vel` `oct` `reg` `gate` `vo` `n` `strum` `lag` `frame` (`oct1` up an octave, `vo=` close open shell rootless quartal power triad full cluster guitar).

**Rooms** (`space=`) `room` `studio` `plate` `hall` `cathedral` `dark` `shimmer` `bloom` `booth` `chamber` `scoring` `courtyard` `spring`

**Scene endings** (`into:`) `chop` `brake` `cut` `crash` `fill` `build` `rise` `drop` `stop` `fall` `fade`

**Drum lanes**: `k` kick, `s` snare, `c` clap, `r` rim, `h` closed hat, `o` open hat, `p` pedal hat, `lt` low tom, `mt` mid tom, `ht` high tom, `rd` ride, `rb` ride bell, `cr` crash, `sh` shaker, `tb` tambourine, `cb` cowbell, `cl` clave, `wb` woodblock, `tr` triangle, `cgl` low conga, `cgh` high conga, `bgl` low bongo, `bgh` high bongo, `gu` guiro, `sn` finger snap, `tk` taiko.

**Drum idioms**: `~four` `~house` `~deep` `~techno` `~disco` `~synthpop` `~motorik` `~trance` `~rock` `~pop` `~citypop` `~funk` `~boombap` `~lofi` `~breaks` `~ballad` `~strut` `~bap` `~indie` `~anthem` `~postrock` `~half` `~trap` `~drill` `~hyperpop` `~digicore` `~industrial` `~hardtechno` `~overrun` `~dnb` `~jungle` `~garage` `~footwork` `~bossa` `~samba` `~son` `~dembow` `~afro` `~onedrop` `~steppers` `~salsa` `~cascara` `~cumbia` `~merengue` `~afrobeat` `~amapiano` `~rockers` `~ska` `~bodhran` `~bodhranreel` `~bodhranhornpipe` `~skipbeat` `~sweep` `~swing` `~brush` `~shuffle` `~sixeight` `~waltz` `~pulse` `~heartbeat` `~ticks` `~taiko`

**Part idioms** (they follow the chords): `~hold` `~whole` `~halves` `~roots` `~eighths` `~pump` `~octaves` `~fifths` `~walk` `~two` `~bossa` `~tumbao` `~dub` `~synth` `~drive` `~slide` `~sprint` `~piston` `~gallop` `~relay` `~reply` `~coil` `~spring` `~sigh` `~hocket` `~upcut` `~order` `~stabs` `~offbeat` `~skank` `~charleston` `~push` `~clave` `~tresillo` `~chop` `~strum` `~folk` `~ballad` `~up` `~down` `~updown` `~alberti` `~broken` `~roll` `~cascade` `~ostinato` `~phase3` `~phase5` `~phase7` `~pedal` `~drone`

**Scales**: `maj` `dor` `phr` `lyd` `mix` `min` `loc` `hm` `mm` `hmaj` `phd` `dh` `lydd` `alt` `pent` `mpent` `blues` `whole` `oct` `hira` `insen` `yo` `ryukyu` `pelog` `chrom` (`key=D.dor`; bare `D` is major, `Dm` minor).
<!-- palette:end -->

## Shape the performance

From source, try `node bin/vapor-music.mjs new --style club --seed 7`. Compare `--opening together` for an earlier pad, `--contrast 0` for even dynamics, and `--contour rise` for a rising lead.

1. Repeat a two- to five-note motif over four bars. Delay one entrance. Leave room for an answer, then vary the ending.
2. Write bass and drums together. Mute each in turn. Shorten a bass tail if it hides the kick.
3. Give a second player the rests. Try `V.,....3-2-` over a line that stops at beat three in bar two. Move an inner voice against a held top note.
4. Try a gap before a return. `into:build2` rolls over two bars. `into:chop6` repeats the first sixth of the last beat six times, `into:brake` slows the last beat, and `into:cut` mutes the last half beat.
5. Set `form=Intro.A.A.B.A.Break.Peak.Peak.B.Out` and end with `into:fade`. At 120 bpm in 4/4, these 10 four-bar scenes last 80 seconds. A longer form with 16 four-bar scenes lasts 128 seconds.

Change register or rhythm before adding parts. Match loudness across takes. Try a softer patch, then vary phrasing. Pan different attacks or voicings apart. Centre the bass. Leave rests for breath. `drums.fx.rev:12~30` raises the room send. `drums.rev:.4` plays a reverse cymbal.

### Rework a sound

Save the score. Keep the notes, seed, and tempo fixed. Solo the phrase to check pitch, attack, and release. Judge level and space in the mix.

- For a guitar, alternate short pairs with ringing notes on adjacent strings. Try `nylon.strum8.gate84` and `V1+3--24-g32`. Strum down with `D` and up with `U`. Keep time with the thumb.
- For bowed strings, trade a tune between desks. Keep the cello low as the viola climbs. Vary `gate`, `vel`, and `atk` with phrase length. Save high notes for the peak.
- Keep one dry pulse. Open the filter on the return. If the tune disappears in mono, change register or leave a gap before raising the level.

### Pass a hook between two plucks

Set `l:pulsepluck.pan-40.vol-3` and `r:pluck.pan40.warp55`. Alternate `l:~relay;r:~reply` in the verse and `l:~coil;r:~spring` in the chorus. Try `r:~upcut` over a two-bar drum break with `r.disp:80_210~900`. Write instrumental scores for the browser. It plays `emma` as a sine guide.

## Starting points

| Style | BPM | Gesture |
|---|---|---|
| deep house | 119 | `shuffle=57`, late `wurli` ninths, `organ.rotary27.rel156` |
| shoegaze | 115 | `clean.swell81.drive61` opposite a low `shoegaze.wow38` |
| Amapiano | 111 | `logdrum.port65`, swung shakers, offbeat piano |
| Celtic reel | 102 | open fifth, flute and fiddle, turn on one beat `1-2-_343_5-3-_1---` |
| jazz | 140 | `~swing`, `ubass`, `~walk`, rootless `~charleston` |
| ambient | 66 | `airpad`, `bowls`, `surf`, `space=shimmer` |

## Use the style library

Use the numbered cues or style IDs from `vapor-music demo`. Read `demo trap notes` for `study.writing`, `study.sound`, sources, and an exercise. Start at `highlight.bar` to hear the cue. Edit the bars in `passage`. Use `demo 1` for the published mix and `demo 1 source` for the sketch.

Import `listeningSet` and `studies` from `vapor-music/examples`. For each song, read `studies[song.source.style]` with `song.a`.

Use `vapor-music produce --style trap --seed 7` for a new instrumental with that style’s mix. Use `new --style trap --with ambient` for a blend.

For a stiff groove, vary the kick against the bass. Darken a harsh solo before adding reverb. Render the approach, change, and return. Give title, take, and time.

## Complete example

The organ answers the piano over a swung house beat.

```text
https://vapor.town/music/v19.Glass-Hours/tempo=119/key=Fm/shuffle=57/space=dark/echo=8d.fb38/d:k909/b:contour.gate76.vol-4/keys:wurli.vo=rootless.n3.lag15.cho39/p:warm.hp280.duck50/l:organ.rotary27.rel156.dly19.rev38/Intro=chords:i9,i9,bVIImaj9,bVIImaj9;keys:...x--....x-....,......x--..o..x-;p:x;p.lp:500~2100/A=Intro;d:~house;b:..1--..g1..5--.3.,..1--.1....3--5.;p.lp:./B=A;chords:bVImaj9,bVImaj9,iv9,V7sus;l:K.,..5-3-2-,1---.3-2,1-----../Break=Intro;p.lp:1700~500/Peak=B;d.sh:..57..35..64..56;l:K.5-3-.2-,1---.5-3,1---.3-2,1-----../Out=A;b:.;into:fade/form=Intro.A.A.B.A.Break.Peak.Peak.B.Out
```

## Changing a score

Preserve unrelated text. Extend a scene by inheritance and append it to `form=`, or run `evolve "<link>" --steps 3`.

Check case, step counts, and bar lengths. Omit spaces, `#`, `|`, quotes, and line breaks from the score.

[Language guide](https://vapor.town/music/docs)
