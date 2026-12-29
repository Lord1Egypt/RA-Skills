// Rules for Indonesian. The shape is described in shared.mjs.
// They are written from Indonesian text, not translated from the English rules. Passive verbs with "di-", "tidak hanya ... tetapi juga"
// and formal letter phrases are normal Indonesian, so they are not flagged by themselves.
import { after, at, colons, dense } from "./shared.mjs";

const REPORT = /(?<!\p{L})(?:penting(?:nya)?|meningkatkan|peningkatan|efektif|efektivitas|efisien(?:si)?|optimal|kualitas|berkualitas|dukungan|mendukung|berkelanjutan|keberlanjutan|menciptakan|mendorong|memperkuat|strategis|strategi|inovasi|inovatif|solusi|tantangan|peluang|potensi|kolaborasi|kontribusi|berkontribusi|signifikan|positif|komitmen|berkomitmen|upaya|memastikan|relevan|menyeluruh|komprehensif|terintegrasi|transformasi|pengembangan|pemberdayaan|memberdayakan|membangun|kesadaran|memberikan|menghadirkan|mewujudkan|menunjukkan|mencerminkan|kesejahteraan|beragam|dinamika|fokus|peran|berperan|dampak|berdampak|manfaat|bermanfaat|konsisten|menjaga|nilai-nilai|mampu)(?!\p{L})/giu;
const NOUNS = /(?<!\p{L})(?!kemudian|kebanyakan|perempuan|kendaraan)(?:pe[nm]|per|ke)\p{Ll}{4,}an(?!\p{L})/giu, PAIRS = /(?<![\p{L}-])[\p{Ll}]{5,} dan [\p{Ll}]{5,}(?![\p{L}-])/gu;
const casual = (doc) => new Set((doc.text.toLowerCase().match(/(?<!\p{L})(?:nggak|enggak|gak|banget|sih|gue|gw|udah|aja|kok|dong)(?!\p{L})/gu) ?? [])).size >= 3;
const LESSON_START = /(?:\n|[.!?]\s+)/gu, LESSON = /[ \t*#]*(?:pelajaran(?:nya| (?:yang (?:gue|gw|aku|saya) (?:dapet|dapat|ambil|petik)|hari ini|dari [^:.\n]{3,40}))|moral (?:cerita|of the story)(?:nya)?|kesimpulan(?:nya)?|intinya)[*\s]*:/iuy;
const lessons = (doc) => {
  const hits = [], starts = [0];
  for (const b of doc.body.matchAll(LESSON_START)) starts.push(b.index + b[0].length);
  for (const start of starts) { LESSON.lastIndex = start; const m = LESSON.exec(doc.body); if (m) hits.push({ index: m.index, quote: m[0] }); }
  return hits;
};
const rules = [
  {
    id: "id-leftover-chat", strength: 3,
    why: "A chatbot's reply to its user is still in the text.", fix: "Delete it.",
    find: /(?<!\p{L})(?:tentu|baik|siap)(?: saja)?[!,] (?:berikut|ini|mari)\b|(?<!\p{L})berikut (?:adalah |ini )?(?:versi|draf|contoh|revisi|hasil revisi)(?: \p{L}+){0,4} (?:yang (?:lebih|telah|sudah)|untuk anda|anda)|(?<!\p{L})semoga (?:ini|jawaban ini|penjelasan ini|draf(?:t)? ini) (?:dapat |bisa )?membantu\b|(?<!\p{L})sebagai (?:model bahasa|asisten ai|sebuah ai)\b|(?<!\p{L})(?:silakan )?(?:beri tahu|kabari) saya jika\b|(?<!\p{L})apakah (?:anda|kamu) ingin saya\b|(?<!\p{L})silakan (?:sesuaikan|disesuaikan|ganti) (?:bagian|dengan kebutuhan|sesuai kebutuhan)\b/giu,
    examples: [["Tentu! Berikut adalah versi email yang lebih ramah.", "Bu Ana, suku cadangnya sudah sampai hari Selasa."], ["Semoga ini membantu! Beri tahu saya jika ada yang ingin diubah.", "Revisi kedua saya kirim besok pagi."]],
    fine: ["Berikut daftar harga bulan Mei.", "Baik, saya tunggu di lobi."],
  },
  {
    id: "id-contrast-frame", strength: 3,
    why: "It knocks down something nobody claimed in order to praise something else.", fix: "Say what it is. Keep the contrast only if a real person holds the first view.",
    find: /(?<!\p{L})bukan (?:lagi )?(?:hanya )?(?:sekadar|sekedar|cuma|semata(?:-mata)?|melulu)(?: soal| tentang)? [^.\n]{2,90}?(?:,? ?(?:tapi|tetapi|melainkan|namun)|, (?:ini|itu|ia|dia)|\. (?:ini|itu|ia|dia|tapi|tetapi|melainkan))(?!\p{L})|(?<!\p{L})(?:ini|itu) bukan (?:tentang|soal|masalah) [^.\n]{2,60}[.,;] ?(?:ini|itu|tapi|tetapi|melainkan)(?!\p{L})|(?<!\p{L})lebih dari sekadar (?!\d)|(?<!\p{L})(?:adalah|ini|itu) soal [^.,\n]{2,40}, bukan(?!\p{L})/giu,
    examples: [["Networking bukan sekadar bertukar kartu nama, tapi membangun hubungan.", "Dari dua belas orang yang gue temui di acara itu, cuma dua yang masih ngobrol sama gue."], ["Ini bukan tentang kecepatan. Ini tentang kepercayaan.", "Pelanggan bertahan karena pesannya dibalas di hari yang sama."], ["Kopi lebih dari sekadar minuman.", "Warung kopi ini buka sejak 1978."]],
    fine: ["Rapatnya bukan hari Senin, tetapi hari Selasa.", "Program ini tidak hanya untuk guru, tetapi juga untuk staf."],
  },
  {
    id: "id-not-only", strength: 1, allow: 1,
    why: "\"Tidak hanya ... tetapi juga\" is normal once, and a machine habit when it returns.", fix: "Join the two halves with \"dan\", or drop the weaker one.",
    find: /(?<!\p{L})(?:bukan|tidak|tak) (?:hanya|saja) [^.!?\n]{3,160}?(?<!\p{L})(?:tetapi|tapi|namun|melainkan)(?!\p{L})/giu,
    examples: [["Kopi ini tidak hanya enak, tetapi juga sehat. Petaninya bukan hanya terampil, tetapi juga peduli.", "Kopi ini dipetik petani yang sama sejak 2015."]],
    fine: ["Program ini tidak hanya untuk guru, tetapi juga untuk staf."],
  },
  // Bloggers say goodbye with "semoga bermanfaat", so casual text is left out
  {
    id: "id-hopeful-ending", strength: 2, notIn: ["career", "code"],
    why: "The text ends on a hope or a lesson for everyone. In our news sample 31% of machine texts did, against 2% of human ones.", fix: "End on the last fact, or on what happens next and when.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && !casual(doc) && /(?<!\p{L})(?:diharapkan|harapan(?:nya)?|berharap|semoga|pelajaran bagi|(?:bagi|untuk) kita semua|masa (?:depan|mendatang)|masa yang akan datang)(?!\p{L})/iu.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["Jalannya selesai diaspal hari Rabu. Diharapkan perbaikan ini dapat meningkatkan kenyamanan warga di masa mendatang.", "Jalannya selesai diaspal hari Rabu. Jembatan di ujungnya baru dikerjakan bulan Maret."]],
    fine: ["Warga berharap jalannya cepat selesai. Pengaspalan dimulai hari Rabu."],
  },
  {
    id: "id-self-answer", strength: 3,
    why: "It asks a question only to answer it in the next breath.", fix: "Give the answer as a statement.",
    find: /(?<=^|[.!?\n]\s*)(?:lalu,? |dan )?(?:hasilnya|kuncinya|intinya|solusinya|masalahnya|alasannya|jawabannya|rahasianya|pelajarannya|faktanya|kabar baiknya|mengapa (?:ini|hal ini) penting|kenapa (?:ini|hal ini) penting|terdengar familiar)\s?\?/giu,
    examples: [["Formulirnya kami pangkas jadi tiga isian. Hasilnya? Pendaftar naik.", "Setelah formulirnya dipangkas jadi tiga isian, pendaftar naik dari 40 menjadi 65 per hari."]],
    fine: ["Hasilnya sudah keluar?", "Kenapa pompanya mati tiap malam? Sampai sekarang belum ketahuan."],
  },
  {
    id: "id-stock-opening", strength: 3,
    why: "An opening that would fit any text on any topic.", fix: "Start with the first sentence that could only be in this text.",
    find: /(?<!\p{L})(?:di|pada|dalam) (?:era|zaman|dunia)(?: yang)? (?:serba |penuh |semakin |makin |terus |kian )?(?:digital|modern|globalisasi|informasi|cepat|canggih|berubah|kompetitif|dinamis|terhubung|teknologi)(?!\p{L})|(?<!\p{L})di era (?:sekarang|saat ini|ini)(?!\p{L})|(?<!\p{L})di tengah (?:pesatnya|derasnya|maraknya|gempuran|dunia|arus|hiruk[- ]pikuk|dinamika|persaingan)(?!\p{L})|(?<!\p{L})(?:seiring|sejalan) (?:dengan )?(?:perkembangan|berkembangnya|kemajuan|pesatnya|berjalannya|meningkatnya)(?!\p{L})|(?<!\p{L})(?:tahukah|pernahkah|bayangkan jika) (?:kamu|anda|kalian)?(?!\p{L})|(?<!\p{L})mari (?:kita )?(?:bahas|kupas|selami|telusuri|simak|jelajahi)(?!\p{L})|(?<!\p{L})perkembangan (?:teknologi|zaman|dunia digital)[^.\n]{0,40} (?:telah|sudah) (?:mengubah|membawa|mendorong)(?!\p{L})/giu,
    examples: [["Di era digital yang serba cepat ini, bisnis harus beradaptasi.", "Tim kami menghabiskan enam jam seminggu untuk menyalin angka dari satu tabel ke tabel lain."], ["Seiring dengan perkembangan teknologi, cara belajar ikut berubah.", "Sejak 2023, murid kelas 7 mengerjakan ulangan di tablet."]],
    fine: ["Di zaman Belanda, gedung ini dipakai sebagai kantor pos.", "Mari makan."],
  },
  {
    id: "id-aphorism", strength: 3,
    why: "A closing line that sounds wise and says nothing new.", fix: "Stop at the last real point.",
    find: /(?<!\p{L})(?:karena )?pada akhirnya,|(?<!\p{L})karena sejatinya(?!\p{L})|(?<!\p{L})masa depan [^.\n]{0,40}(?:ada di (?:tangan|sini)|dimulai|dibangun (?:hari|dari)|yang lebih (?:baik|cerah|hijau|inklusif|berkelanjutan))|(?<!\p{L})(?:perjalanan|langkah) (?:ini )?(?:baru saja|masih) (?:dimulai|panjang)|(?<!\p{L})(?:aset|investasi|modal|kunci|pelajaran) (?:yang )?paling (?:berharga|penting|utama)(?!\p{L})|(?<!\p{L})perubahan besar (?:selalu )?(?:dimulai|berawal) dari(?!\p{L})|(?<!\p{L})setiap langkah kecil(?!\p{L})/giu,
    examples: [["Karena pada akhirnya, relasi adalah aset paling berharga.", "Dua proyek terakhir saya datang dari teman kuliah."], ["Mari bersama membangun masa depan yang lebih baik.", "Pendaftaran relawan dibuka sampai 12 Januari."]],
    fine: ["Akhirnya bus datang jam sembilan."],
  },
  {
    id: "id-inflated-words", strength: 2,
    why: "Words that machines overuse and that add no information.", fix: "Use the plain word, or give the detail that makes the praise unnecessary.",
    find: /(?<!\p{L})(?:revolusioner|transformatif|holistik|mumpuni|lanskap (?:digital|bisnis|industri|teknologi|pendidikan|persaingan)|potensi penuh|(?:membuka|menggali|memaksimalkan) potensi|level berikutnya|tak terlupakan|memukau|menakjubkan|tak tertandingi|tiada duanya|tak ternilai|memberdayakan|pemberdayaan diri|merevolusi|mentransformasi|sinergi(?:s|tas)?|bersinergi|dinamika yang|permata tersembunyi|kaya akan|perpaduan (?:sempurna|harmonis|unik)|harmoni antara|(?:benar-benar|sungguh) (?:luar biasa|istimewa))(?!\p{L})/giu,
    examples: [["Museum ini menawarkan perpaduan harmonis sejarah dan pengalaman tak terlupakan.", "Museum ini menyimpan 4.000 benda dari pelabuhan, sebagian besar sumbangan buruh kapal."]],
    fine: ["Lanskap taman itu dirancang tahun 1984."],
  },
  {
    id: "id-inflated-business", strength: 2, notIn: ["academic"],
    why: "Business filler that says nothing about what happens.", fix: "Say what it does, for whom, and by how much.",
    find: /(?<!\p{L})(?:inovatif|mengoptimalkan|optimalisasi|(?:solusi|hasil|layanan) (?:yang )?optimal|berkomitmen untuk|senantiasa|solusi (?:tepat|terbaik|cerdas|inovatif|terintegrasi)|ekosistem yang|berkelanjutan dan|efisien dan efektif|efektif dan efisien|dampak (?:nyata|positif|signifikan|besar)|nilai tambah|daya saing|secara (?:signifikan|menyeluruh|maksimal|optimal|efektif|berkelanjutan|konsisten))(?!\p{L})/giu,
    allow: 0.5,
    examples: [["Kami berkomitmen untuk memberikan solusi inovatif yang komprehensif dan berdampak nyata secara berkelanjutan.", "Teknisi kami datang paling lambat 4 jam setelah laporan masuk."]],
    fine: ["Suhu optimal untuk ragi adalah 35 derajat."],
  },
  {
    id: "id-report-words", strength: 2, notIn: ["code"],
    why: "Report vocabulary stands where people and things should be.", fix: "Name who does what. \"Upaya peningkatan kualitas layanan\" becomes \"dua orang memeriksa tiap pesanan\".",
    measure: dense(REPORT, 3, 3),
    examples: [["Upaya peningkatan kualitas layanan terus dilakukan untuk memastikan dampak positif bagi masyarakat. Kolaborasi yang konsisten mampu menciptakan solusi inovatif dan memperkuat potensi daerah. Dukungan berbagai pihak berperan mendorong transformasi yang berkelanjutan. Komitmen bersama memberikan manfaat dan membangun kesadaran warga tentang strategi pengembangan yang relevan dengan tantangan saat ini dan peluang yang terbuka di wilayah tersebut.", "Dua orang memeriksa tiap pesanan sebelum keluar gudang. Kalau hitungannya beda, kepala sif membuka kardusnya dan menghitung lagi. Itu terjadi kira-kira empat kali seminggu, paling sering pada sekrup, karena bungkusnya mirip dan labelnya kecil. Bulan Juni labelnya diganti yang lebih besar. Sejak itu barang tertukar turun dari sebelas menjadi tiga per bulan, dan belum ada yang minta label lama dipakai lagi."]],
  },
  {
    id: "id-noun-pile", strength: 1, notIn: ["code", "academic"],
    why: "Actions are packed into nouns with pe-an, per-an and ke-an.", fix: "Turn them back into verbs with someone doing them: \"penyelenggaraan pelatihan\" becomes \"kami melatih\".",
    measure: dense(NOUNS, 8, 6),
    examples: [["Penyelenggaraan kegiatan pelatihan bertujuan untuk peningkatan kemampuan peserta dalam pengelolaan keuangan. Pelaksanaan pendampingan mencakup penyusunan laporan, pencatatan pengeluaran, dan pengawasan persediaan. Keberhasilan program bergantung pada keterlibatan pengurus, ketersediaan perlengkapan, serta penyesuaian jadwal pertemuan dengan kebutuhan anggota koperasi di setiap wilayah yang menjadi sasaran program tahun ini.", "Kami melatih 24 anggota koperasi mencatat uang masuk dan keluar. Tiap Kamis malam mereka datang membawa buku masing-masing, lalu kami cocokkan satu per satu. Bulan pertama hampir semua bukunya selisih. Bulan ketiga tinggal lima yang salah, dan salahnya kecil, biasanya karena nota parkir lupa ditulis atau uang kembalian dihitung dua kali."]],
  },
  {
    id: "id-word-pairs", strength: 1, notIn: ["code"],
    why: "Words come in pairs joined by \"dan\" again and again: \"aman dan nyaman\", \"hangat dan ramah\".", fix: "Keep the word that is true and most exact.",
    measure: dense(PAIRS, 2.5, 3),
    examples: [["Tempatnya nyaman dan bersih, pelayanannya cepat dan ramah, dan menunya lengkap dan terjangkau. Suasananya hangat dan tenang, sangat cocok untuk bekerja dan bersantai. Bahan yang kami pakai segar dan pilihan. Kami selalu menjaga kebersihan dan kenyamanan supaya setiap pengunjung merasa senang dan betah sepanjang hari di tempat kami yang baru ini.", "Ada dua belas meja, enam di antaranya dekat colokan. Kopi susu 15 ribu, nasi goreng 22 ribu. Dapurnya terbuka, jadi pengunjung bisa lihat sendiri masaknya. Kami buka jam tujuh pagi karena banyak yang mampir sebelum naik kereta, dan tutup jam sepuluh malam. Hari Minggu libur, soalnya yang masak cuma ibu saya sendiri dan beliau juga butuh istirahat."]],
  },
  {
    id: "id-lebih", strength: 1, allow: 1, notIn: ["code"],
    why: "\"Yang lebih baik\", \"yang lebih luas\", \"yang lebih efisien\": a comparison with nothing to compare to.", fix: "Say better than what, and by how much, or drop it.",
    find: /(?<!\p{L})yang lebih (?!dari\b|dulu\b|tua\b|muda\b)\p{Ll}+/giu,
    examples: [["Kami ingin layanan yang lebih baik, jangkauan yang lebih luas, dan proses yang lebih cepat.", "Sekarang antreannya 10 menit, dulu 45 menit."]],
    fine: ["Anak yang lebih tua sudah kuliah."],
  },
  {
    id: "id-anonymous-quote", strength: 2, notIn: ["code"],
    why: "A quotation from somebody without a name. Machines invent these.", fix: "Name the speaker, or take the quotation out. Never make up a name.",
    find: /["”],? (?:ujar|kata|ungkap|tutur|jelas|tegas|ucap) (?:seorang|salah satu|salah seorang|sejumlah|beberapa)(?!\p{L})[^.\n]{0,60}/giu,
    examples: [["\"Kami sangat terbantu,\" ujar salah seorang warga.", "\"Airnya baru surut jam empat pagi,\" kata Suryani, yang rumahnya di RT 03."]],
  },
  {
    id: "id-importance-claim", strength: 2,
    why: "It announces importance instead of showing it.", fix: "Give the fact that makes it important, or cut the sentence.",
    find: /(?<!\p{L})(?:memainkan|memegang|memiliki|berperan) (?:peran|peranan)?(?: yang)?(?: sangat)? ?(?:penting|krusial|vital|sentral|kunci|strategis)(?: dalam| bagi| untuk)(?!\p{L})|(?<!\p{L})(?:menggarisbawahi|menegaskan|menyoroti|menekankan) (?:akan )?(?:pentingnya|perlunya|betapa|urgensi|kebutuhan)(?!\p{L})|(?<!\p{L})menjadi (?:bukti|cerminan|simbol|pengingat|tonggak|fondasi|jembatan|pondasi|kunci)(?: nyata| penting| utama| kuat)?(?!\p{L})|(?<!\p{L})(?:sangat|begitu|sangatlah|semakin|makin) (?:penting|krusial|berharga|dibutuhkan|diperlukan)(?!\p{L})|(?<!\p{L})pentingnya(?!\p{L})|(?<!\p{L})di sinilah (?:peran|letak|pentingnya)(?!\p{L})|(?<!\p{L})inilah (?:mengapa|sebabnya|alasan)(?!\p{L})|(?<!\p{L})menandai (?:babak|era|awal|langkah|tonggak)(?!\p{L})|(?<!\p{L})(?:tidak|tak) (?:dapat|bisa) (?:dipungkiri|dimungkiri|disangkal|diabaikan)(?!\p{L})/giu,
    examples: [["Tidur memainkan peran penting dalam kesehatan, menegaskan pentingnya pola hidup teratur.", "Orang yang tidur kurang dari lima jam empat kali lebih sering terkena flu."]],
    fine: ["Ia memegang peran Hamlet di pementasan itu."],
  },
  {
    id: "id-tail-clause", strength: 2,
    why: "The sentence ends in a loose clause that tells the reader what to think of it, a habit carried over from English -ing clauses.", fix: "Cut the tail, or make it a sentence with its own evidence.",
    find: /, (?:sehingga |sekaligus |serta |yang (?:pada gilirannya|turut) |dan )?(?:menjadikan(?:nya)?|menciptakan|mencerminkan|menunjukkan|menegaskan|memastikan|memungkinkan|memperkuat|menyoroti|menggambarkan|menandakan|menghadirkan|mendorong terciptanya|memberikan (?:pengalaman|kesan|wawasan|dampak|kontribusi|rasa)|menambah kesan)(?!\p{L})[^.\n]{8,}/giu,
    examples: [["Jembatan itu dibuka tahun 1932, mencerminkan komitmen kota terhadap kemajuan.", "Jembatan itu dibuka tahun 1932, terlambat dua tahun."]],
    fine: ["Hasil uji menunjukkan kadar garam 3%."],
  },
  {
    id: "id-stiff-translation", strength: 2,
    why: "English sentence building in Indonesian words.", fix: "Say it the way it would be said aloud: \"mengecek\", not \"melakukan pengecekan\".",
    find: /(?<!\p{L})ini adalah tentang(?!\p{L})|(?<!\p{L})(?:memiliki|memberikan|membawa) dampak (?:yang )?(?:signifikan|besar|positif|negatif|mendalam|nyata) (?:terhadap|pada|bagi|dalam)(?!\p{L})|(?<!\p{L})melakukan (?:pengecekan|pembelian|pembayaran|evaluasi|analisis|analisa|perubahan|perbaikan|peningkatan|pengiriman|pemeriksaan|pengembangan|penyesuaian)(?!\p{L})|(?<!\p{L})dalam rangka (?:untuk )?|(?<!\p{L})(?:adalah|merupakan) (?:sebuah|suatu) (?:perjalanan|proses|pengingat|kesempatan|langkah|bukti|investasi|keharusan|tantangan|seni|pengalaman)(?!\p{L})|(?<!\p{L}), di mana (?:kita|anda|kamu|para|setiap|hal|mereka|semua)(?!\p{L})/giu,
    allow: 0.5,
    examples: [["Kami melakukan pengecekan dalam rangka untuk memastikan kualitas, di mana hal ini memiliki dampak yang signifikan terhadap pelanggan.", "Setiap barang kami cek dua kali sebelum dikirim."]],
    fine: ["Rumah tempat ia lahir sudah dijual."],
  },
  {
    id: "id-vague-authority", strength: 2, notIn: ["career", "code"],
    why: "An unnamed authority. The reader cannot check it.", fix: "Name the study or person and link it, or drop the claim.",
    find: /(?<!\p{L})(?:(?:para|banyak) (?:ahli|pakar|peneliti|orang)|(?:berbagai|sejumlah|banyak|beberapa) (?:studi|penelitian|riset|pakar|ahli)|(?:studi|penelitian|riset)(?: terbaru)?) (?:telah |juga )?(?:mengatakan|menyatakan|menyebutkan|berpendapat|sepakat|percaya|meyakini|menunjukkan|membuktikan|mengungkapkan)(?!\p{L})(?! ?[([])(?![^.\n]{0,160}(?:\(\p{Lu}|\[\d))/giu,
    examples: [["Berbagai studi menunjukkan bahwa bekerja dari rumah meningkatkan semangat.", "Dalam survei 2022 terhadap 1.200 pegawai, 61% memilih bekerja dari rumah (Adisti, 2022)."]],
    fine: ["Peneliti itu menunjukkan ruang kerjanya."],
  },
  {
    id: "id-generic-cta", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A call for comments that fits any post.", fix: "Ask one thing that only a reader with real experience could answer, or end without a question.",
    find: /(?<!\p{L})(?:bagaimana|gimana) (?:menurut|pendapat|pengalaman) ?(?:mu|kamu|anda|kalian|lo)?\b[^.\n]{0,40}\?|(?<!\p{L})setuju(?: (?:nggak|gak|tidak))?\?|(?<!\p{L})(?:yuk|ayo|mari),? (?:diskusi|share|bagikan|sharing|berbagi|ceritakan|mulai|wujudkan|bergabung)(?!\p{L})|(?<!\p{L})(?:tulis|share|bagikan|cerita(?:kan)?|jawab)[^.\n]{0,40}(?:kolom )?komentar(?!\p{L})|(?<!\p{L})di kolom komentar(?!\p{L})|(?<!\p{L})follow (?:saya|aku|gue|untuk)(?!\p{L})/giu,
    examples: [["Kerja jarak jauh terus berubah. Bagaimana menurut kamu?", "Yang pernah pegang sif malam: serah terima tiket yang belum selesai biasanya lewat apa?"]],
    fine: ["Dia nanya apakah gue setuju."],
  },
  {
    id: "id-negation-list", strength: 2,
    why: "A drumroll of things it is not.", fix: "Say what it is or does.",
    find: /(?<!\p{L})tanpa [^.,\n]{2,25}[.,] ?tanpa [^.,\n]{2,25}(?:[.,]|$)|(?<!\p{L})bukan [^.,\n]{2,25}\. bukan [^.,\n]{2,25}\./gimu,
    examples: [["Tanpa ribet. Tanpa drama. Tanpa batas.", "Unggah berkasnya, laporannya dikirim lewat email."]],
    fine: ["Ia pulang tanpa pamit."],
  },
  {
    id: "id-vague-amount", strength: 1, allow: 1,
    why: "A large amount that commits to nothing.", fix: "Give the number, or name the items.",
    find: /(?<!\p{L})(?:berbagai (?:macam|jenis|kalangan|aspek|kebutuhan|fitur|kemudahan)|beragam (?:pilihan|fitur|kebutuhan|manfaat)|sejumlah besar|segudang|tak terhitung|serangkaian (?:fitur|layanan|manfaat))(?!\p{L})/giu,
    examples: [["Nikmati berbagai macam fitur dan beragam manfaat.", "Isinya tiga hal: jadwal, stok, dan laporan."]],
    fine: ["Toko itu menjual berbagai jenis paku."],
  },
  {
    id: "id-staged-reveal", strength: 2,
    why: "An ordinary point is held back and presented as a reveal, or the reader's mind is read.", fix: "State the point in the first half of the sentence.",
    find: /(?<!\p{L})(?:tapi|tetapi|dan|namun)? ?(?:itu|ini) (?:belum|bukan) (?:semuanya|semua)(?!\p{L})|(?<!\p{L})ada satu hal yang[^.\n]{3,60}[:.]|(?<!\p{L})(?:mungkin )?(?:kamu|anda|kalian|lo) (?:mungkin )?(?:bertanya-tanya|berpikir|penasaran)(?!\p{L})|(?<!\p{L})(?:banyak|kebanyakan) orang (?:mengira|berpikir|menganggap|percaya)(?!\p{L})|(?<!\p{L})plot twist(?!\p{L})|(?<!\p{L})kita semua pernah(?!\p{L})/giu,
    examples: [["Banyak orang mengira onboarding itu soal tutorial.", "Pengguna yang menyelesaikan satu tugas di hari pertama lebih sering kembali."], ["Ada satu hal yang bikin rilis lambat: tes manual.", "Tes manual makan empat dari sepuluh hari rilis."]],
    fine: ["Ada satu bus tiap jam di hari Minggu."],
  },
  {
    id: "id-filler", strength: 1,
    why: "A run-up before the point.", fix: "Delete it and start with the point.",
    find: /(?<!\p{L})(?:perlu|penting untuk|patut) (?:diingat|dicatat|dipahami|diketahui|disadari|digarisbawahi|diperhatikan)(?! oleh)(?!\p{L})|(?<!\p{L})yang menarik adalah(?!\p{L})|(?<!\p{L})(?:jujur saja|sejujurnya|faktanya|kenyataannya),|(?<!\p{L})(?:ketika|saat) berbicara (?:tentang|mengenai|soal)(?!\p{L})|(?<!\p{L})dalam hal (?:ini|tersebut),/giu,
    examples: [["Perlu diingat bahwa toko tutup jam lima.", "Toko tutup jam lima."]],
    fine: ["Hal ini perlu diketahui oleh dokter jaga."],
  },
  {
    id: "id-connectors", strength: 1, allow: 1.5, notIn: ["academic", "code"],
    why: "Sentence after sentence opens with a formal connector or with \"Hal ini\".", fix: "Drop them where the order already makes the link clear, and name the thing instead of \"hal ini\".",
    find: /(?<=^|[.!?]\s|\n)(?:selain itu|lebih lanjut|lebih dari itu|tak hanya itu|tidak hanya itu|oleh (?:karena|sebab) itu|dengan demikian|dengan begitu|sebagai kesimpulan|kesimpulannya|secara keseluruhan|namun|hal (?:ini|tersebut)),?(?!\p{L})/giu,
    examples: [["Selain itu, harganya murah. Lebih lanjut, bobotnya ringan. Dengan demikian, mudah dibawa. Oleh karena itu, banyak yang suka.", "Harganya murah dan bobotnya ringan, jadi gampang dibawa."]],
    fine: ["Selain itu, ada dua kamar lagi di belakang."],
  },
  {
    id: "id-false-balance", strength: 1,
    why: "A both-sides sentence that takes no position.", fix: "Say which side wins in this case, or name the condition that decides.",
    find: /(?<!\p{L})(?:meskipun|walaupun|meski|kendati)(?: demikian| begitu)?,? [^.\n]{0,60}(?:tantangan|kekurangan|keterbatasan|hambatan)[^.\n]{0,40}, |(?<!\p{L})(?:peluang (?:dan|sekaligus) tantangan|tantangan (?:dan|sekaligus) peluang)(?!\p{L})|(?<!\p{L})keseimbangan (?:antara|yang tepat)(?!\p{L})/giu,
    examples: [["Meskipun memiliki tantangan, AI juga menawarkan peluang.", "Modelnya lancar membaca struk, tetapi sering salah membaca tulisan tangan."]],
  },
  {
    id: "id-product-cliche", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A sales line that any product could use.", fix: "Replace it with what the customer can do after buying.",
    find: /(?<!\p{L})tunggu apa lagi(?!\p{L})|(?<!\p{L})ucapkan selamat tinggal(?!\p{L})|(?<!\p{L})ke (?:level|tingkat) (?:berikutnya|selanjutnya|yang lebih tinggi)(?!\p{L})|(?<!\p{L})(?:kini )?hadir (?:untuk|sebagai solusi|dengan)(?!\p{L})|(?<!\p{L})(?:apakah|entah) (?:kamu|anda) (?:seorang )?[^.\n]{3,50} (?:atau|maupun) [^.\n]{3,50}, |(?<!\p{L})tanpa (?:mengorbankan|mengurangi kualitas|perlu (?:repot|khawatir|ribet)|harus (?:repot|khawatir|ribet)|ribet)(?!\p{L})|(?<!\p{L})dirancang (?:khusus )?untuk (?:memenuhi|membantu|memberikan)(?!\p{L})|(?<!\p{L})(?:jawaban|solusi) (?:atas|dari|untuk) (?:semua|segala|setiap) (?:kebutuhan|masalah)/giu,
    examples: [["Tunggu apa lagi? Bawa bisnismu ke level berikutnya!", "Timbangannya membaca sampai 0,1 gram, cukup untuk menakar ragi."]],
    fine: ["Rapat dihadiri 40 orang."],
  },
  {
    id: "id-colon-turn", strength: 1, allow: 2, notIn: ["code", "academic"],
    why: "Sentence after sentence turns on a colon.", fix: "Use a full stop, or say the second half first.",
    measure: colons,
    examples: [["Kami mengubah satu hal: formulirnya. Hasilnya jelas: pendaftar naik. Alasannya sederhana: isiannya lebih sedikit.", "Formulirnya kami pangkas jadi tiga isian, dan pendaftar naik karena mengisinya cepat."]],
    fine: ["Bawa tiga barang: pulpen, kertas, dan kartu."],
  },
  {
    id: "id-career-cliche", strength: 2, onlyIn: ["career"],
    why: "A line recruiters see in almost every application.", fix: "Replace it with one thing you did, with its size or result. Keep the customary opening and closing of a formal letter.",
    find: /(?<!\p{L})dengan (?:penuh )?antusias(?:me)?(?: yang tinggi)?(?!\p{L})|(?<!\p{L})(?:saya )?(?:sangat )?(?:yakin|percaya) (?:bahwa )?(?:saya |dapat |mampu |pengalaman |kemampuan |keterampilan )[^.\n]{0,60}(?:kontribusi|nilai tambah|berkontribusi|aset)|(?<!\p{L})(?:memberikan|berikan) kontribusi (?:terbaik|positif|nyata|maksimal|yang signifikan)(?!\p{L})|(?<!\p{L})rekam jejak (?:yang )?(?:terbukti|kuat|solid)(?!\p{L})|(?<!\p{L})(?:berdedikasi tinggi|senantiasa berdedikasi|berorientasi pada (?:hasil|detail))(?!\p{L})|(?<!\p{L})sejalan dengan (?:visi|nilai|misi)(?!\p{L})|(?<!\p{L})tim yang dinamis(?!\p{L})|(?<!\p{L})(?:pribadi|individu|orang|sosok)(?: yang)? pekerja keras(?!\p{L})|(?<!\p{L})(?:mampu|bisa|sanggup|dapat|terbiasa) bekerja (?:di bawah|dalam) tekanan(?!\p{L})/giu,
    examples: [["Dengan antusiasme yang tinggi, saya yakin mampu memberikan kontribusi terbaik.", "Selama dua tahun di gudang Sinar Laut, saya mencatat 300 barang masuk per hari."]],
    fine: ["Dengan ini saya mengajukan lamaran untuk posisi staf gudang."],
  },
  {
    id: "id-academic-cliche", strength: 2, onlyIn: ["academic"],
    why: "A phrase that promises insight without stating it.", fix: "State the finding, or what exactly the study adds.",
    find: /(?<!\p{L})(?:memberikan|menawarkan) (?:wawasan|pemahaman|kontribusi) (?:yang )?(?:berharga|mendalam|baru|komprehensif|signifikan|penting)(?!\p{L})|(?<!\p{L})membuka jalan (?:bagi|untuk)(?!\p{L})|(?<!\p{L})(?:menganalisis|mengkaji|mengeksplorasi|menelaah) secara (?:mendalam|komprehensif|menyeluruh|holistik)(?!\p{L})|(?<!\p{L})interaksi (?:yang )?(?:kompleks|rumit|dinamis) antara(?!\p{L})|(?<!\p{L})pemahaman yang (?:lebih )?(?:komprehensif|holistik|mendalam|bernuansa)(?!\p{L})|(?<!\p{L})di era (?:modern|digital|globalisasi)(?!\p{L})/giu,
    examples: [["Penelitian ini mengkaji secara mendalam media sosial dan memberikan wawasan yang berharga.", "Semakin lama siswa memakai media sosial, semakin rendah nilainya (r = -0,31)."]],
    fine: ["Penelitian ini bertujuan mengukur pengaruh kafein terhadap waktu reaksi."],
  },
  {
    id: "id-comment-narration", strength: 1, onlyIn: ["code"],
    why: "The comment repeats what the next line already says.", fix: "Delete it, or explain why the code is the way it is.",
    measure: (doc) => at({ source: doc.text }, /(?<=^|\n)[ \t]*(?:(?:fungsi|kelas|metode|komponen|modul|skrip|kode|file) ini (?:untuk|akan|digunakan|berfungsi|bertugas|menangani)|(?:impor|inisialisasi|definisikan|deklarasi(?:kan)?|buat|ulangi|panggil|kembalikan|ambil|cek (?:apakah|jika)|periksa (?:apakah|jika)|tambahkan|perbarui|tampilkan)(?!\p{L}))[^\n]{0,60}(?=\n|$)/giu).filter((h) => !/^\s*(?:\/\*|\*)/.test(doc.source.slice(doc.source.lastIndexOf("\n", h.index - 1) + 1))), // doc comments may say what a function does
    examples: [["// Fungsi ini digunakan untuk menghitung total\nconst total = sum(a);", "// Pajak sudah termasuk di harga, jadi tidak ditambah lagi\nconst total = sum(a);"]],
  },
  {
    id: "id-jujur-opener", strength: 2, onlyIn: ["general", "content", "product"],
    why: "\"Jujur,\" as a run-up promises a confession that does not come.", fix: "Delete it and start with what follows.",
    measure: (doc) => after(doc, /jujur(?:ly)?(?: (?:aja|ya|sih|nih|deh))*,(?= )/giu, /(?:^|[.!?]["”)*]*\s+|\n[\s*"“]*)$/),
    examples: [["Jujur ya, awalnya gue cuma niat hemat.", "Awalnya gue cuma niat hemat."], ["Dua bulan jalan. Jujur aja, gue nyesel.", "Dua bulan jalan, dan gue nyesel."]],
    fine: ["Orangnya jujur, makanya gue percaya.", "Jujur itu susah."],
  },
  {
    id: "id-casual-lesson", strength: 2, onlyIn: ["general", "content"],
    why: "A story ends in a labelled lesson.", fix: "Let the story make the point, or say the one thing you do differently now.",
    measure: lessons,
    examples: [["Pelajaran yang gue dapet:\n- Cek kamar siang dan malam", "Kosan berikutnya gue datengin dulu malem-malem."]],
    fine: ["Intinya gue males.", "Pelajaran matematika hari ini kosong."],
  },
  {
    id: "id-quick-question", strength: 1,
    why: "A two-word question gets a two-word answer, for rhythm.", fix: "Say it in one sentence: \"Malu dikit.\"",
    measure: (doc) => after(doc, /\p{Lu}[\p{L}'-]+(?: [\p{L}'-]+){0,3}\? \p{Lu}[\p{L}'-]*(?:,? [\p{L}'-]+){0,2}[.!](?=\s|$)/gu, /(?:[.!?]["”)*]*\s+|\n)$/),
    examples: [["Akhirnya gue stop langganan. Malu? Dikit. Tapi lega.", "Akhirnya gue stop langganan, agak malu tapi lega."]],
    fine: ["Kok bisa? Sampe sekarang gue juga nggak tau kenapa listriknya mati tiap malem.", "Jadi ikut nggak? Kabarin ya sebelum Jumat."],
  },
  {
    id: "id-casual-cta", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A friendly call for comments that fits any post.", fix: "Stop at the last real point, or ask for something you need to know.",
    find: /(?<=(?:^|[.!?,:"\n*]) *)(?:share|spill|bagi(?:in)?|cerita(?:in)?|komen)(?: (?:tips|cerita|pengalaman|ceritanya|di (?:sini|bawah|komen(?:tar)?|kolom komentar)))*(?: dong| yuk|,? biar)(?!\p{L})|(?<!\p{L})spill di komen(?:tar)?(?!\p{L})|(?<!\p{L})biar (?:gue|gw|aku|saya) (?:nggak|gak|ga|ngerasa|merasa) [^.!?\n]{0,25}(?:sendirian|ada temen(?:nya)?)|(?<!\p{L})ada yang (?:pernah )?(?:senasib|ngalamin|relate)[^.!?\n]{0,40}\?/giu,
    examples: [["Ada yang pernah senasib? Spill di komentar, biar aku nggak merasa sendirian!", "Bengkel yang buka jam 9 malem di Depok ada nggak ya?"]],
    fine: ["Dia cerita dong ke ibunya.", "Bagi dua aja ongkosnya."],
  },
  {
    id: "id-chat-wrapper", strength: 3,
    why: "A chatbot's words to its user stand around the text.", fix: "Delete them. If they say that details are made up, replace those details first.",
    find: /(?<=^|\n)[*#\s]*(?:ini|nih|berikut)(?: ada)?,? (?:beberapa |adalah )?(?:draf|draft|opsi|pilihan|versi|contoh)(?!\p{L})[^\n]{0,80}[:.]|(?<!\p{L})(?:sesuaikan|sesuaiin) (?:detail|dengan (?:pengalaman|merek|kejadian|kebutuhan))[^.\n]{0,60}|(?<!\p{L})(?:masih|itu|cuma) (?:karangan|contoh umum)(?!\p{L})[^.\n]{0,40}|(?<!\p{L})mau (?:saya|aku|gue|gw) (?:sesuaikan|sesuaiin|bikinin|buatkan|bikin versi)[^.\n]{0,60}\?|(?<!\p{L})(?:kalau|kalo) mau,? (?:kasih (?:tau|tahu)|sebutin|aku|gue|saya)[^.\n]{0,40}(?:nanti |biar |bisa )[^.\n]{0,60}/giu,
    examples: [["Ini beberapa opsi chat santai untuk grup alumni:\nWoy, reuni jadi nggak?", "Woy, reuni jadi nggak?"], ["Enak banget.\n---\nDetailnya masih karangan gue, ya.", "Enak banget."]],
    fine: ["Mau gue jemput jam berapa?", "Harganya masih sama."],
  },
];
export default rules.map((r) => ({ lang: "id", ...r }));
