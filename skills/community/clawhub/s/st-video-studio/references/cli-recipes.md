# Рецепты команд: 3D-ролик за 4 шага

Готовые команды, которые агент может выполнить. Проверено в этом проекте — копируй и меняй пути.

## Шаг 1. Рендер сцены в Blender (headless)

```bash
blender -b scene.blend -o //render/frame_#### -F PNG -f 1
# ключи: -b фон, -o шаблон имени, -F формат, -f кадр
# быстрый превью-рендер: Cycles samples=32, финал: 128–256
blender -b scene.blend -o //render/frame_#### -F PNG -f 1 \
  --python-expr "import bpy; bpy.context.scene.cycles.samples=128; bpy.context.scene.cycles.use_denoising=True"
```

## Шаг 2. Сборка кадров в вертикальный ролик (ffmpeg, xfade)

```bash
# список кадров 1.png,2.png… → цепочка xfade 0.5s со смещением
ffmpeg -y \
 -i 1.png -i 2.png -i 3.png -i 4.png -i 5.png -i 6.png \
 -filter_complex "
 [0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v0];
 [1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v1];
 [2:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v2];
 [3:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v3];
 [4:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v4];
 [5:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v5];
 [v0][v1]xfade=transition=fade:duration=0.5:offset=2.5[x1];
 [x1][v2]xfade=transition=fade:duration=0.5:offset=5.0[x2];
 [x2][v3]xfade=transition=fade:duration=0.5:offset=7.5[x3];
 [x3][v4]xfade=transition=fade:duration=0.5:offset=10.0[x4];
 [x4][v5]xfade=transition=fade:duration=0.5:offset=12.5[x5];
 [x5]format=yuv420p[v]" -map "[v]" -r 30 -c:v libx264 -crf 20 -preset medium out.mp4
```
- каждый кадр держим 3 с → offset = 2.5 + 2.5×(n−1)
- вместо `fade` можно `smoothleft`, `wipeleft` — для «живого» монтажа
- прогрессия кадра: добавить `zoompan=z='min(zoom+0.002,1.08)':d=1` или `scale` по времени

## Шаг 3. Звук: музыка + голос, с приглушением музыки

```bash
# голос из TTS (файл voice.wav), музыка music.mp3
ffmpeg -y -i voice.wav -i music.mp3 \
 -filter_complex "[1:a]volume=-12dB,afade=t=out:st=17:d=2[m];
                  [m][0:a]sidechaincompress=threshold=0.05:ratio=8[out]" \
 -map "[out]" -c:a aac -b:a 160k -ar 48000 out_audio.m4a
```
- громкость итога под -18 LUFS, проверка: `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`

## Шаг 4. Бейдж S.T. и текст на экране

```bash
# жёлтый круглый бейдж в правый верхний угол
ffmpeg -y -i in.mp4 -i logo-st.png \
 -filter_complex "[0:v][1:v]overlay=W-w-40:30[v]" -map "[v]" -c:a copy out.mp4
# текст появляется по словам — проще: наложить отдельный прозрачный PNG с текстом
ffmpeg -y -i in.mp4 -i text_card.png \
 -filter_complex "[0:v][1:v]overlay=0:0:enable='between(t,3,7)'[v]" -map "[v]" -c:a copy out.mp4
```

## Обязательный QC перед выдачей

```bash
ffprobe -v error -show_entries format=duration,size,bit_rate \
 -show_entries stream=width,height,codec_name,r_frame_rate,nb_frames -of default=noprint_wrappers=1 out.mp4

# средняя яркость и насыщенность по кадрам (цель: YAVG 105–135, SATAVG ≥30)
ffmpeg -i out.mp4 -vf "scale=160:-1,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=yavg.txt" -f null -
ffmpeg -i out.mp4 -vf "scale=160:-1,signalstats,metadata=print:key=lavfi.signalstats.SATAVG:file=satavg.txt" -f null -
```
- если YAVG < 100 — сцена тёмная, поднять key light или добавить fill;
- если YAVG > 140 или есть clipping — пересвет, снизить экспозицию;
- если SATAVG < 25 — «вымыто», усилить насыщенность или заменить кадр, а не крутить кривые.

## Частые ошибки в командах

| Ошибка | Симптом | Фикс |
|---|---|---|
| два `-map` без `[v]` | «Output file does not contain any stream» | именовать фильтры и маппить `[v]` |
| `crop` без `force_original_aspect_ratio=increase` | чёрные поля | увеличить → crop |
| `xfade` offset меньше длины предыдущего | наложение/заикание | offset = длительность − 0.5 |
| отсутствие `-pix_fmt yuv420p` | файл не играет на телефоне | добавить `format=yuv420p` |
| `-crf 30` | мыло | crf 18–22 |
| музыка без duck | голос пропадает | sidechaincompress |
