"""Extract a timed caption track or explicitly transcribe local speech."""
import argparse
from html import unescape
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlparse

TOOL = "youtube-transcript"


def timestamp(t):
    minutes, ms = divmod(round(t * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms//1000:02},{ms%1000:03}"


def transcribe(a, source):
    from faster_whisper import WhisperModel
    model = WhisperModel(a.model_dir or a.model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(source), language=a.lang.split("-")[0] if a.lang else None, vad_filter=True)
    return "".join(f"{i}\n{timestamp(s.start)} --> {timestamp(s.end)}\n{s.text.strip()}\n\n"
                   for i, s in enumerate(segments, 1) if s.text.strip())


def extract(a, folder):
    if TOOL.startswith(("youtube-", "tiktok-")):
        url = urlparse(a.input)
        domains = ("youtube.com", "youtu.be") if TOOL.startswith("youtube-") else ("tiktok.com",)
        if (url.scheme != "https" or not url.hostname or url.username or
                not any(url.hostname == d or url.hostname.endswith("." + d) for d in domains)):
            raise ValueError("Expected a public HTTPS link for " + TOOL.split("-")[0])
        if not re.fullmatch(r"[a-zA-Z0-9-]+", a.lang):
            raise ValueError("Specify a single caption language")
        if a.asr:
            subprocess.run(["yt-dlp", "--ignore-config", "--no-playlist", "-f", "ba/b",
                            "-P", folder, "-o", "speech.%(ext)s", "--", a.input], check=True)
            files = list(folder.glob("speech.*"))
            if len(files) != 1:
                raise ValueError("Expected one authorized audio source")
            return transcribe(a, files[0])
        option = "--write-auto-subs" if a.auto else "--write-subs"
        subprocess.run(["yt-dlp", "--ignore-config", "--no-playlist", "--skip-download",
                        option, "--sub-langs", a.lang, "--sub-format", "srt/vtt/best",
                        "--convert-subs", "srt", "-P", folder, "-o", "caption.%(ext)s",
                        "--", a.input], check=True)
        files = list(folder.glob("*.srt"))
        if len(files) != 1:
            raise ValueError("No matching SRT. Inspect available tracks with yt-dlp --list-subs")
        return files[0].read_text(encoding="utf-8-sig")
    source = Path(a.input).resolve(strict=True)
    if a.asr:
        return transcribe(a, source)
    result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", source,
                             "-map", f"0:s:{a.track}", "-f", "srt", "-"],
                            stdout=subprocess.PIPE, check=True)
    return result.stdout.decode("utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description=TOOL)
    parser.add_argument("input")
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", choices=["tiny", "base", "small", "medium"], default="small")
    parser.add_argument("--model-dir", help="Local faster-whisper model directory")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--asr", action="store_true")
    if TOOL.startswith(("youtube-", "tiktok-")):
        parser.add_argument("--lang", required=True)
        modes.add_argument("--auto", action="store_true")
    else:
        parser.add_argument("--track", type=int, default=0)
        parser.add_argument("--lang")
    a = parser.parse_args()
    if a.model_dir and not Path(a.model_dir).is_dir():
        parser.error("--model-dir must be a local model directory")
    if a.output.exists() or a.output.suffix.lower() not in (".txt", ".srt"):
        parser.error("Choose an unused .txt or .srt path")
    with tempfile.TemporaryDirectory() as folder:
        srt = extract(a, Path(folder)).replace("\r\n", "\n")
    if " --> " not in srt:
        raise ValueError("No timed speech or captions found")
    text = []
    for block in re.split(r"\n\s*\n", srt.strip()):
        lines = block.splitlines()
        if len(lines) >= 3 and " --> " in lines[1]:
            line = unescape(re.sub(r"<[^>]+>", "", " ".join(lines[2:]))).strip()
            if line:
                text.append(line)
    if not text:
        raise ValueError("Caption track contains no text")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("x", encoding="utf8") as file:
        file.write(srt if a.output.suffix.lower() == ".srt" else "\n".join(text) + "\n")
    print(f"{a.output} ({len(text)} cues)")


if __name__ == "__main__":
    main()
