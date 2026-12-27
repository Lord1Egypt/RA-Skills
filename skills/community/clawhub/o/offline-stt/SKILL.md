---
name: offline-stt
description: "Turns audio or video into text or subtitles offline with local speech models, and keeps a dictation dictionary accurate. Use when someone wants to transcribe a recording, make .srt subtitles, search past dictations, or fix recurring dictation mishearings."
license: MIT
compatibility: "Needs an assistant that runs commands on the person's computer (a terminal agent). Best on a Mac with STT (stt-cli); works on macOS, Linux and Windows through whisper.cpp (whisper-cli) or faster-whisper. The dictation dictionary, history and live dictation need STT. Chat sandboxes have no local audio models."
---

# Offline STT

Turns audio or video files into plain text or `.srt` subtitles offline on the
person's computer, and keeps a speech-to-text dictionary and dictation history
up to date. Answer in the language of the person's message, briefly.

Transcription happens only by running a local speech recognition tool on the
person's computer. If you cannot run commands here, say in one sentence that
this skill needs an assistant that runs commands on the person's computer, and
stop. Never invent, guess, or paraphrase a transcript from a file name or
context, and never claim a file was written unless you verified it exists and
is non-empty.

## Before the first job

A clear request runs at once without questions. Ask together, once, only when a
choice is genuinely missing:

1. Output: plain text in the reply, a `.txt` file beside the media, or `.srt`
   subtitles. Default: plain text in the reply for short clips (under ~3
   minutes), or `.txt` beside the source file for longer recordings.
2. Language: automatic detection, or a specific ISO code (`en`, `ru`, `uk`,
   `de`…). Default: automatic. One chosen here is
   for whisper-cli and faster-whisper; STT uses the language set in STT
   (`STT --status` names it). When the recording is in another one (the
   person named it, or the talk or the file's name shows it), say so before the
   job and ask them to change it in STT.

The recording is read on this computer, but text put in the reply goes where
the conversation goes. When the person calls a recording confidential, write
the text to a file, do not open or quote it, and say so.

A long recording (over about 10 minutes) can take longer than one command is
allowed to: run it in the background and wait for its end. No engine here
tells speakers apart: do not invent who is speaking.

Never overwrite an existing file: if `Name.txt` exists, write `Name (2).txt`.
Write into `Name.txt.part` and give it its name only when the command has ended
without an error: half a transcript must not look like a whole one. A `.part`
that is there already may belong to a run still going, such as one your tool
stopped waiting for: look for it among the running programs, and never start a second one into the same file.
With none running it is a leftover: delete it and begin. Delete the
`.part` of a failed run (the script below names it `Name.txt.NUMBER.part`).

## Engines

Find the best engine installed on this computer once per conversation, in this
order:

### 1. macOS with `STT` / `stt-cli` (best)

`STT` is a free open-source macOS dictation and transcription app (MIT,
github.com/geragarazagh/stt) running Whisper and Parakeet locally via
`transcribe.cpp` with Silero VAD and an iCloud-synced dictionary.

Find it in this order, using the first that exits 0 (`--help`, not `--version`:
STT 0.5-0.10 know only `--help`, and before 0.9 an unknown flag opens a second
copy of the app):

```sh
stt-cli --help
/Applications/STT.app/Contents/MacOS/STT --help
```

Below, `STT` stands for the full path that worked. If its help does not list
`--status`, this STT is older than 0.11: transcription, `--add-word` and
`--add-pair` work, the other commands below do not. Tell the person once that
STT's menu has Check for Updates, and use what works meanwhile.

- **Check status** (active model, downloaded models, language, dictionary and
  history counts, running state):
  ```sh
  STT --status
  STT --status --json
  ```
  If `downloaded: none`, tell the person to pick and download a model once in
  STT's Settings window, and stop. If the help lists `model [NAME]`, this is STT's
  edition with no window: the person runs `stt-cli model whisper` once
  themselves, and `STT start` starts it.
- **Transcribe files** (uses the model, language, and dictionary set in STT):
  ```sh
  STT "INPUT.m4a"
  STT --srt "INPUT.mp4"
  ```
  One file per call: with several, each text starts with a line `==> path <==`.
  Capture stdout to a `.txt` or `.srt` file when saving beside the source.
- **Maintain the dictation dictionary** (updates the running app live and syncs
  to other devices via iCloud; if STT is not running, start it in the
  background with `open -g -a STT --args --background`, the edition with no
  window with `stt-cli start`):
  ```sh
  STT --list-words
  STT --list-pairs
  STT --add-word "ExactName"
  STT --add-pair "misheard form" "ExactName"
  STT --remove-word "OldName"
  STT --remove-pair "old misheard form"
  ```
- **Search or read dictation history**:
  ```sh
  STT --history 20
  STT --history 50 --search "keyword" --json
  ```
- **Toggle live microphone dictation**:
  ```sh
  STT --toggle
  ```
  Requires Microphone permission for the terminal or host app running the
  command.

#### Keeping the dictionary clean

- **Words (`--add-word`)** feed Whisper's initial prompt.
  Keep personal words concise (roughly 10–30 high-frequency names or terms);
  stuffing hundreds of words dilutes Whisper's prompt. Parakeet ignores the
  word list and uses replacement pairs only.
- **Replacement pairs (`--add-pair HEARD WRITTEN`)** run after recognition on
  every model. Cyrillic heard forms automatically match Russian and Ukrainian
  case endings (adding `гитхаб → GitHub` also fixes `гитхаба`, `гитхабу`).
- Never add a heard form that is also an ordinary word in the person's language
  (for example `тему` or `сигнал`), or it will corrupt normal sentences.
- Check `--list-words` or `--list-pairs` before adding so you do not duplicate
  existing rules. When you notice a recurring unambiguous dictation slip in the
  person's messages, offer or apply the pair once; ask first if the heard form
  could be an ordinary word.

### 2. macOS without `STT`, Linux, or Windows: `whisper-cli` (`whisper.cpp`)

Check whether `whisper-cli` is installed:

```sh
whisper-cli --help
```

Look for a whisper.cpp model, `ggml-*.bin`, for example in `~/.local/share/whisper/`
(STT's own `.gguf` files and openai-whisper's `.pt` files do not fit). If there is none, see «No engine installed».

- Convert non-WAV inputs (or any format `whisper-cli` cannot decode directly)
  to 16 kHz mono WAV first, in a new temporary folder of this one job (`mktemp -d`;
  on Windows a new folder in `%TEMP%`), TEMP below:
  ```sh
  ffmpeg -i "INPUT.m4a" -ar 16000 -ac 1 -c:a pcm_s16le "TEMP/in.wav"
  ```
- Transcribe to text or `.srt` (use `-l auto` unless a language was chosen):
  ```sh
  whisper-cli -m "/path/to/ggml-large-v3-turbo.bin" -l auto -nt "TEMP/in.wav"
  whisper-cli -m "/path/to/ggml-large-v3-turbo.bin" -l auto -osrt -of "TEMP/out" "TEMP/in.wav"
  ```
  The subtitles are `TEMP/out.srt`: move them to their name when it is done.
Delete the temporary folder at the end, after a failure too.

### 3. Python fallback: `faster-whisper`

If `whisper-cli` is absent, look for `faster-whisper` in its own virtual
environment, `~/.local/share/faster-whisper`. PY below is its Python:
`bin/python3` in that folder, on Windows `Scripts\python.exe`. Check with
`PY -c "import faster_whisper"`. The model is the folder `model` beside it; if
there is none, see «No engine installed»: the program must not fetch one.

Write this to `fw.py` in a temporary folder and run
`PY fw.py ~/.local/share/faster-whisper/model "INPUT" "OUTPUT.srt"` (or
`"OUTPUT.txt"`; a language code after it if one was chosen). It reads audio
and video by itself and never writes over a file.

```python
import os, sys
from faster_whisper import WhisperModel
model, media, out = sys.argv[1:4]
lang = sys.argv[4] if len(sys.argv) > 4 else None
if os.path.exists(out): sys.exit("exists already: " + out)
def t(s): return "%02d:%02d:%02d,%03d" % (s // 3600, s % 3600 // 60, s % 60, s * 1000 % 1000)
parts, info = WhisperModel(model, compute_type="int8", local_files_only=True).transcribe(media, language=lang, vad_filter=True)
part = "%s.%d.part" % (out, os.getpid())  # its own: two runs must not write into one file
with open(part, "x", encoding="utf-8") as f:
    for n, p in enumerate(parts, 1):
        f.write("%d\n%s --> %s\n%s\n\n" % (n, t(p.start), t(p.end), p.text.strip()) if out.endswith(".srt") else p.text.strip() + "\n")
(base, ext), n = os.path.splitext(out), 2
while os.path.exists(out): out, n = "%s (%d)%s" % (base, n, ext), n + 1
os.rename(part, out)
print(out, info.language)
```

## Check

- Confirm the command exited 0 and output text is non-empty (if empty, check
  that the file has sound: `ffprobe`, on a Mac without it `afinfo`).
- For `.srt` files, verify valid sequential cue indices and `HH:MM:SS,mmm --> HH:MM:SS,mmm`
  timestamps.
- Report in one or two lines: output path (if saved), duration or word count,
  and engine/model used.

## No engine installed

Install nothing and download no model yourself. Say in one sentence that this
computer has no speech engine yet, point to «Set up a speech engine» in the
README of this skill (github.com/geragarazagh/offline-stt), which the person
does once, and stop. Go on when they say it is done.

## Known mistakes

- Do not pass a flag the found STT's `--help` does not list: before 0.9 an
  unknown flag launches a second copy of the app that takes the running one's
  socket.
- `--add-word`, `--add-pair`, `--remove-word`, and `--remove-pair` require the
  STT app to be running so changes sync via iCloud and reload live. If `STT is
  not running.` appears, start it (`open -g -a STT --args --background`, or
  `stt-cli start` for the edition with no window), wait 1
  second, and retry once.
- Passing an `.mp4` or `.m4a` straight to a `whisper-cli` build compiled
  without FFmpeg fails silently or prints a header error: convert to 16 kHz
  mono PCM WAV with `ffmpeg` first.
- Never retry a failing command more than twice. Report the exact error and
  what the person can do next.
- `faster-whisper` 1.2.1 stops with `unexpected keyword argument
  'metadata_errors'`: its audio library is too new. The person sets it up as the
  README says, with `"av<18"`.
