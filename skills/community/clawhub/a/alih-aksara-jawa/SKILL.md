---
name: alih-aksara-jawa
description: "Alih aksara dua arah antara tulisan Latin dan Aksara Jawa (Unicode U+A980–U+A9DF) untuk agen: Latin ke Aksara Jawa dengan sandhangan, pasangan, cecak, layar, wignyan, cakra, keret, pengkal, aksara rekan, angka Jawa, serta opsi aksara murda dan swara; Aksara Jawa kembali ke Latin. Pakai saat pengguna meminta mengubah teks Latin, nama, atau kalimat ke Aksara Jawa/Hanacaraka, membaca atau mengalihkan teks Aksara Jawa ke huruf Latin, atau menanyakan kode Unicode karakter Aksara Jawa."
version: 1.0.0
metadata:
  openclaw:
    emoji: "🪶"
    homepage: https://alihaksarajawa.id/
---

# Alih Aksara Jawa: Latin ↔ Aksara Jawa untuk agen

Skill ini membantu mengubah teks Latin menjadi Aksara Jawa dan sebaliknya. Berkas `lib/alih.js` adalah pustaka alih aksara tanpa dependensi (Node.js, CommonJS) yang sama dengan pustaka npm `alih-aksara-jawa`. Jalankan hanya bila Node.js tersedia dan pengguna mengizinkan menjalankan skrip lokal; jika tidak, ikuti aturan di bawah secara manual. Skill tidak mengakses jaringan. Jawab dalam bahasa pengguna (bawaan: bahasa Indonesia).

## Kapan dipakai

- "Tulis 'matur nuwun' dalam Aksara Jawa." / "Bagaimana Aksara Jawa untuk nama saya?"
- "ꦩꦠꦸꦂ ꦤꦸꦮꦸꦤ꧀ dibaca apa?" / "Alihkan teks Aksara Jawa ini ke Latin."
- "Ubah kalimat ini ke Aksara Jawa dengan aksara murda."
- "Apa kode Unicode aksara ꦏ?"

## Menjalankan pustaka (bila Node.js tersedia)

```bash
node -e "const a=require('./lib/alih.js'); console.log(a.keAksara('matur nuwun'))"
# ꦩꦠꦸꦂ ꦤꦸꦮꦸꦤ꧀
node -e "const a=require('./lib/alih.js'); console.log(a.keAksara('Surabaya', {murda: true}))"
# ꦯꦸꦫꦧꦪ
node -e "const a=require('./lib/alih.js'); console.log(a.keLatin('ꦩꦠꦸꦂ ꦤꦸꦮꦸꦤ꧀'))"
# matur nuwun
```

API: `keAksara(teks, { murda = false, swara = false })` (Latin → Aksara Jawa) dan `keLatin(teks)` (Aksara Jawa → Latin).

## Aturan Latin → Aksara Jawa

| Bagian | Aturan | Contoh |
|---|---|---|
| Aksara dasar (nglegena) | ha ꦲ, na ꦤ, ca ꦕ, ra ꦫ, ka ꦏ, da ꦢ, ta ꦠ, sa ꦱ, wa ꦮ, la ꦭ, pa ꦥ, dha ꦝ, ja ꦗ, ya ꦪ, nya ꦚ, ma ꦩ, ga ꦒ, ba ꦧ, tha ꦛ, nga ꦔ | hanacaraka → ꦲꦤꦕꦫꦏ |
| Sandhangan vokal | i wulu ꦶ, u suku ꦸ, é/è taling ꦺ, o taling tarung ꦺꦴ, e/ê pepet ꦼ | sugeng → ꦱꦸꦒꦼꦁ |
| Huruf e | e tanpa tanda = pepet; tulis é atau è untuk taling | kréta → ꦏꦿꦺꦠ |
| Penutup suku kata | ng cecak ꦁ, r layar ꦂ, h wignyan ꦃ; konsonan lain + pangkon ꧀ | mangkat → ꦩꦁꦏꦠ꧀, sampun → ꦱꦩ꧀ꦥꦸꦤ꧀ |
| Gugus | Cr + vokal → cakra ꦿ; Cre → keret ꦽ; Cy → pengkal ꦾ | kraton → ꦏꦿꦠꦺꦴꦤ꧀, yogyakarta → ꦪꦺꦴꦒꦾꦏꦂꦠ |
| Vokal awal kata | ditulis dengan ha: a ꦲ, e ꦲꦼ, dst. Opsi `swara` memakai aksara swara (a ꦄ, i ꦆ, u ꦈ, é ꦌ, o ꦎ) | ibu → ꦲꦶꦧꦸ; dengan swara → ꦆꦧꦸ |
| Huruf kapital | opsi `murda` memakai aksara murda untuk N ꦟ, K ꦑ, T ꦡ, S ꦯ, P ꦦ, G ꦓ, B ꦨ, NY ꦘ | Surabaya + murda → ꦯꦸꦫꦧꦪ |
| Rekan | kh, f, z, v, sy, dz, gh memakai aksara dasar + cecak telu ꦳ | fatwa → ꦥ꦳ꦠ꧀ꦮ |
| Angka dan tanda baca | 0–9 → ꧐–꧙; koma → ꧈; titik → ꧉ | 2026 → ꧒꧐꧒꧖ |

## Aturan Aksara Jawa → Latin

- Setiap aksara dasar dibaca dengan vokal *a*, kecuali ada sandhangan vokal atau pangkon.
- Pangkon ꧀ mematikan vokal; cecak ꦁ = -ng, layar ꦂ = -r, wignyan ꦃ = -h.
- Taling ꦺ dibaca *é*; taling tarung ꦺꦴ dibaca *o*; pepet ꦼ dibaca *e*.
- Cakra/keret menambah *r*, pengkal menambah *y* setelah konsonan.
- Vokal di awal kata yang ditulis dengan ha dibaca `ha…` (misalnya ꦲꦼꦤ꧀ꦗꦁ → *henjang*), karena tulisan untuk vokal awal dan suku *ha* tidak dapat dibedakan tanpa konteks.

## Contoh

| Latin | Aksara Jawa |
|---|---|
| hanacaraka | ꦲꦤꦕꦫꦏ |
| matur nuwun | ꦩꦠꦸꦂ ꦤꦸꦮꦸꦤ꧀ |
| sugeng enjang | ꦱꦸꦒꦼꦁ ꦲꦼꦤ꧀ꦗꦁ |
| putra | ꦥꦸꦠꦿ |

## Cara menjawab

1. Tanyakan arah bila tidak jelas (Latin → Aksara Jawa atau sebaliknya).
2. Tanyakan apakah huruf kapital perlu ditulis dengan aksara murda, dan apakah vokal awal kata perlu aksara swara.
3. Tampilkan hasil dalam blok kode agar mudah disalin. Bila berguna, tambahkan kode Unicode tiap karakter.
4. Jika aksara tampil sebagai kotak, beri tahu pengguna bahwa perangkatnya perlu font Aksara Jawa (misalnya Noto Sans Javanese).

## Batasan

Alih aksara hanya mengubah sistem tulisan, bukan menerjemahkan makna. Pilihan ejaan untuk nama, kata serapan, dan bunyi e dapat berbeda menurut kata dan pedoman; sebutkan bahwa hasil adalah saran dan perlu diperiksa kembali untuk keperluan penting.

## Referensi

Panduan dan alat [Aksara Jawa](https://alihaksarajawa.id/) berbahasa Indonesia.
