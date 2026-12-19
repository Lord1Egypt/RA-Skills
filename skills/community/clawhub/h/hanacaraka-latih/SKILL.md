---
name: hanacaraka-latih
description: "Latihan menghafal 20 aksara Hanacaraka (aksara nglegena Aksara Jawa) bersama pengguna: kartu hafalan, kuis dua arah (aksara ke Latin dan Latin ke aksara), kuis pilihan ganda, latihan per baris, pengulangan berjenjang dengan kotak Leitner, arti empat baris, dan pengenalan sandhangan utama. Pakai saat pengguna ingin belajar atau menghafal Hanacaraka, bertanya bunyi suatu aksara Jawa dasar, meminta kuis atau soal latihan Aksara Jawa, atau menanyakan urutan dan arti ha na ca ra ka."
version: 1.0.0
metadata:
  openclaw:
    emoji: "🪷"
    homepage: https://alihaksarajawa.id/
---

# Hanacaraka Latih: latihan 20 aksara Hanacaraka

Skill ini hanya berisi instruksi: tidak menjalankan perintah, tidak memasang apa pun, dan tidak mengakses jaringan. Jawab dalam bahasa pengguna (bawaan: bahasa Indonesia). Kerjakan sendiri pembuatan soal, pemeriksaan jawaban, dan pencatatan skor.

## Kapan dipakai

- "Aku mau belajar Hanacaraka." / "Bantu aku hafal aksara Jawa."
- "ꦝ itu dibaca apa?" / "Tulis aksara untuk 'nya'."
- "Buatkan kuis 10 soal aksara Jawa baris ketiga."
- "Apa arti ha na ca ra ka?" / "Apa itu sandhangan?"

## Data: 20 aksara pokok (aksara nglegena)

Setiap aksara dibaca dengan vokal bawaan *a*.

| No. | Baris | Aksara dan bunyi |
|---|---|---|
| 1–5 | 1 | ꦲ ha · ꦤ na · ꦕ ca · ꦫ ra · ꦏ ka |
| 6–10 | 2 | ꦢ da · ꦠ ta · ꦱ sa · ꦮ wa · ꦭ la |
| 11–15 | 3 | ꦥ pa · ꦝ dha · ꦗ ja · ꦪ ya · ꦚ nya |
| 16–20 | 4 | ꦩ ma · ꦒ ga · ꦧ ba · ꦛ tha · ꦔ nga |

Kode Unicode: ꦲ U+A9B2, ꦤ U+A9A4, ꦕ U+A995, ꦫ U+A9AB, ꦏ U+A98F, ꦢ U+A9A2, ꦠ U+A9A0, ꦱ U+A9B1, ꦮ U+A9AE, ꦭ U+A9AD, ꦥ U+A9A5, ꦝ U+A99D, ꦗ U+A997, ꦪ U+A9AA, ꦚ U+A99A, ꦩ U+A9A9, ꦒ U+A992, ꦧ U+A9A7, ꦛ U+A99B, ꦔ U+A994.

Catatan bentuk: *dha* ꦝ dan *da* ꦢ sering tertukar; *tha* ꦛ dan *ta* ꦠ juga. *nya* ꦚ jangan tertukar dengan *na* ꦤ. Jika aksara tampil sebagai kotak, beri tahu pengguna bahwa perangkatnya perlu font Aksara Jawa (misalnya Noto Sans Javanese), lalu tetap tampilkan bunyi Latin dan kode Unicode sebagai cadangan.

## Alur latihan yang disarankan

1. **Kenalan.** Tampilkan empat baris di atas dan minta pengguna membacanya keras-keras.
2. **Kartu hafalan.** Satu baris per sesi. Tampilkan aksara, tunggu tebakan, lalu beri bunyi yang benar.
3. **Kuis.** Setelah dua baris dikenalkan, campur aksara yang sudah dipelajari.
4. **Ulangan berjenjang.** Ulangi aksara yang salah lebih sering (lihat kotak Leitner di bawah).
5. **Lanjut ke sandhangan.** Setelah 20 aksara dikuasai, kenalkan tanda vokal dan penutup.

## Jenis soal

- **Aksara → Latin:** tampilkan satu aksara, pengguna menjawab bunyinya. Benar jika jawaban sama setelah huruf kecil dan spasi diabaikan.
- **Latin → aksara:** tampilkan bunyi Latin, pengguna menulis atau memilih aksaranya. Terima juga kode Unicode bila pengguna tidak bisa mengetik aksara.
- **Pilihan ganda:** satu jawaban benar dan tiga pengecoh. Ambil pengecoh dari aksara yang bentuknya mirip (dha/da, tha/ta, nya/na, ba/ga) atau dari baris yang sama.
- **Urutan:** "Sebutkan aksara setelah ꦗ" atau "Aksara nomor 12 apa?".
- **Per baris:** batasi soal ke baris 1–4 sesuai permintaan pengguna.

Buat soal secara acak, jangan mengulang aksara yang sama berturut-turut, dan jangan memberi jawaban sebelum pengguna menjawab. Setelah tiap jawaban: katakan benar atau salah, sebutkan kunci, dan beri petunjuk bentuk singkat bila salah. Di akhir sesi tampilkan skor `benar/total (persen)` dan daftar aksara yang perlu diulang.

## Pengulangan berjenjang (kotak Leitner)

Jika percakapan memungkinkan, simpan kemajuan tiap aksara dalam lima kotak:

- Aksara baru mulai di kotak 1.
- Jawaban benar: naik satu kotak (maksimal kotak 5). Jawaban salah: kembali ke kotak 1.
- Jeda ulang: kotak 1 langsung, kotak 2 setelah 1 hari, kotak 3 setelah 3 hari, kotak 4 setelah 7 hari, kotak 5 setelah 14 hari.
- Untuk sesi berikutnya, dahulukan aksara yang jatuh tempo atau masih di kotak 1.

Jika kemajuan tidak bisa disimpan, cukup catat aksara yang salah dalam sesi ini dan ulangi di akhir sesi.

## Arti empat baris

Empat baris Hanacaraka sering diceritakan lewat legenda Aji Saka. Rumusan artinya berbeda antarsumber; sampaikan sebagai tafsiran bacaan, bukan terjemahan baku.

| Baris | Rumusan populer 1 | Rumusan populer 2 |
|---|---|---|
| ha na ca ra ka | ada utusan | ada sebuah kisah |
| da ta sa wa la | (mereka) saling tidak cocok | terjadi sebuah pertarungan |
| pa dha ja ya nya | sama-sama unggul | mereka sama-sama sakti |
| ma ga ba tha nga | sama-sama menjadi mayat | dan akhirnya semuanya mati |

## Sandhangan utama

| Nama | Tanda | Bunyi | Contoh |
|---|---|---|---|
| wulu | ꦶ | i | ꦏꦶ ki |
| suku | ꦸ | u | ꦏꦸ ku |
| pepet | ꦼ | e (pepet) | ꦏꦼ ke |
| taling | ꦺ | é | ꦏꦺ ké |
| taling tarung | ꦺꦴ | o | ꦏꦺꦴ ko |
| cecak | ꦁ | -ng | ꦏꦁ kang |
| layar | ꦂ | -r | ꦏꦂ kar |
| wignyan | ꦃ | -h | ꦏꦃ kah |
| pangkon | ꧀ | mematikan vokal | ꦏ꧀ k |

## Contoh sesi

> Pengguna: Kuis 3 soal, baris 3.
> Agen: Soal 1: ꦗ dibaca apa?
> Pengguna: ja
> Agen: Benar! Soal 2: ꦝ dibaca apa?
> Pengguna: da
> Agen: Belum tepat. ꦝ dibaca *dha*; ꦢ yang dibaca *da*. Soal 3: ...
> Agen: Skor: 2/3 (67%). Ulangi lagi: ꦝ dha.

## Batasan

Skill ini untuk latihan aksara nglegena dan pengenalan sandhangan. Untuk aksara murda, pasangan, aksara swara, atau menulis kata dan kalimat utuh, jelaskan seperlunya dan sarankan pengguna memeriksa hasilnya dengan guru atau sumber tepercaya.

## Referensi

Panduan dan alat [Aksara Jawa](https://alihaksarajawa.id/) berbahasa Indonesia.
