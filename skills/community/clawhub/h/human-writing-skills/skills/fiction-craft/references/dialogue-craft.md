# Dialogue Craft

Make spoken lines sound like live human speech shaped by immediate stakes, register, and emotional shift — not essay prose or subtitle translations.

## 1. Emotion-Driven Spoken Markers (8 Languages)
Do not strip all spoken particles out of fear of overfitting; use markers matched to the speaker's live emotion and relationship:
- **ZH (中文)**: 敷衍让步用 `行呗 / 随你吧 / 得得得 / 那算了`；急躁反呛用 `凭啥呀 / 咋的 / 合着 / 等会儿——`；犹豫改口用 `那个……算了 / 倒也不是……`。禁止对白里出现 `并未 / 缺乏有效沟通 / 恐怕没有 / 综上所述`。
- **EN**: Use natural contractions (`don't`, `I'm`, `wouldn't`) and motivated openers (`Look,`, `Wait—`, `Fine,`, `Come on,`, `Honestly?`), not stiff essay diction (`I am unable to`, `furthermore`, `effective communication`).
- **ES / FR / PT**: ES (`oye`, `mira`, `venga`, `pues`, `bueno`, `qué va`); FR (`bon`, `ben`, `dis donc`, `attends`, `bof`, `quand même`, `hein`); PT (`olha`, `pois é`, `tá bom`, `ué`, `sei lá`, `peraí`, `né`). Avoid formal connectors (`no obstante`, `néanmoins`, `todavia`) inside everyday speech.
- **JA / KO / TR**: JA sentence endings & cues (`ね / よ / かな / ってば / ちょっと / いや`); KO (`야 / 지 / 잖아 / 글쎄 / 아니 / 잠깐`); TR (`ya / yani / bak / hadi / boş ver / aman`).

## 2. Three-Beat Emotional Shift (4+ Turns)
- Any spoken exchange of 4+ turns needs **at least one posture or pitch turn**: probe/restraint -> sting, interruption, or evasion (`——` / `…`) -> drop in tone, refusal, or physical redirect. Never keep every line at equal sentence length and declarative periods.

## 3. Speech-Tag Diet & Anti-Shell Cleanup
- **Break `"adverb + said"` loops**: In every 3 dialogue turns, replace at least 1 `轻声道 / 淡淡地说 / said softly / dit doucement / 静かに言った` tag with a concrete physical action or let the line stand bare.
- **Cut AI narrative shells**: Never cluster abstract wrappers (`某种 / 一丝 / 泛起 / 眼底闪过 / 空气仿佛 / a hint of / a flicker of / une lueur de / 胸に込み上げ`). Show what a hand, gaze, or object does instead.

## 4. Two-Pass Read-Aloud Polish (Especially Smaller Models)
When drafting with fast or compact models (e.g., DeepSeek / Kimi), write plot/beats cleanly in Pass 1, then run Pass 2 specifically on spoken lines + action beats (`check_dialogue_voice` + `lint_text` if available):
- **ZH Bad**: `他眉头微皱，缓缓开口道：“我并未责怪你，只是觉得我们之间缺乏有效沟通。”`
  **ZH Good**: `他把烟往缸里摁灭，抬眼瞅我：“我哪儿怪你了？就是觉得吧，咱俩现在连话都说不到一块儿去。”`
- **EN Bad**: `"I am unable to accept this arrangement, nevertheless we must remain calm," he said softly.`
  **EN Good**: `He shut the folder with one thumb. "Look, I can't sign off on that. Not today."`
- **FR / ES Bad**: `« Néanmoins, il convient de rester calme », dit-elle doucement.` -> **FR Good**: `« Écoute, arrête deux secondes — on n'avance pas comme ça ! »`
- **JA / KO Bad**: `「しかしながら、効果的なコミュニケーションが必要です」と彼は静かに言った。` -> **JA Good**: `「いや、ちょっと待ってよ。そんな言い方ないでしょ」`
