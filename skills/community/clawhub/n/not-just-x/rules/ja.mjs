// Rules for Japanese (beta), written from Japanese usage. Keigo, single ordinary polite requests (such as
// ご確認いただければ幸いです), ordinary conjunctions and other real politeness are not flagged by themselves.
// The pack is beta until it has a measured corpus and native review.
const rules = [
  {
    id: "ja-leftover-chat", strength: 3,
    why: "A chatbot's reply to its user is still in the text.", fix: "Delete it and start with the answer.",
    find: /(?:AI|人工知能|言語モデル)(?:として|なので)[^。\n]{0,30}|お役に立て(?:れば|ると)[^。\n]{0,20}|(?:ほかに|他に)(?:ご質問|質問|お手伝い)[^。\n]{0,20}|以下(?:に|が)(?:まとめ|説明|ご案内)|承知しました[、。！!]?(?=以下|下記|この)/gu,
    examples: [["AIとして、最新の情報は把握していません。お役に立てれば幸いです。", "最新の在庫は店舗に電話で確認してください。"], ["承知しました。以下に手順をまとめます。", "手順は三つです。"]],
    fine: ["在庫は毎朝更新しています。", "詳しくは店頭でご確認ください。"],
  },
  {
    id: "ja-contrast-frame", strength: 3,
    why: "It knocks down something nobody claimed in order to praise something else.", fix: "Say what it is. Keep the contrast only if a real person holds the first view.",
    find: /(?:単なる|ただの)[^。\n]{1,20}ではなく|(?:ではなく|ではない)[、]?[^。\n]{1,20}(?:そのもの|本質|鍵|重要)[^。\n]{0,10}/gu,
    examples: [["これは単なる機能追加ではなく、働き方を変えるものだ。", "この更新で一括出力と自動保存が増え、月額は据え置きだ。"], ["大事なのは見た目ではなく、中身の速さが重要だ。", "大事なのは、ページが2秒以内に開くことだ。"]],
    fine: ["このボタンは削除ではなく、非表示にするだけです。", "誤字ではなく、意味が変わっている。"],
  },
  {
    id: "ja-stock-opening", strength: 3,
    why: "An opening that would fit any article on any topic.", fix: "Start with the first sentence that could only be in this text.",
    find: /現代社会(?:において|では)|今日の(?:急速|目まぐるしい|情報化)[^。\n]{0,10}(?:時代|社会)|(?:急速|目まぐるしく|大きく)(?:に)?変化する(?:時代|社会|ビジネス環境)|インターネットの普及に伴い|(?:DX|デジタル化)の(?:推進|波)[^。\n]{0,15}(?:不可欠|重要|求められ)/gu,
    examples: [["現代社会において、DXは企業にとって不可欠なものとなっています。", "3月から経費精算をオンラインに切り替え、処理日数を5日から2日に短縮した。"], ["急速に変化するビジネス環境の中で、企業は変革を求められています。", "取引先が3社増えたので、請求書の締め日を毎月20日に早めることにした。"]],
    fine: ["最近、駅前にパン屋ができた。", "来月から倉庫の棚番号を変えます。"],
  },
  {
    id: "ja-meta-opening", strength: 2,
    why: "It announces what the text will cover instead of starting with the point.", fix: "Start with the first fact, step or argument.",
    find: /(?:本|この)(?:記事|投稿|ブログ)(?:では|で)[^。\n]{0,30}(?:解説|紹介|説明|まとめ|お伝え|見ていき|触れ)|(?:さっそく|早速|まずは|ここでは)[、]?[^。\n]{0,20}(?:見ていきましょう|解説していきます|紹介していきます|確認していきましょう|説明していきます)|(?:以下|下記)(?:で|に)[^。\n]{0,15}(?:解説|紹介|説明)(?:します|していきます|いたします)|(?:最後|さいご)まで(?:ご覧|お読み)(?:ください|いただければ幸いです)/gu,
    examples: [["本記事では、経費精算のやり方を5つのステップで解説します。", "経費精算は、領収書を撮影してアプリに上げ、上長の承認を待つだけです。"], ["さっそく見ていきましょう。まずは設定画面を開きます。", "設定画面を開き、通知をオンにしてください。"]],
    fine: ["この記事の著者は駅前のパン屋の店主です。", "紹介した3店舗は、いずれも駅から徒歩5分以内にあります。"],
  },
  {
    id: "ja-buzzword", strength: 2,
    why: "Big borrowed nouns promise transformation without saying who does what.", fix: "Name the action, the number or the person.",
    find: /(?:革新的|画期的|次世代)な[^。、\n]{1,18}|シームレスな(?:体験|ソリューション|連携)|全方位(?:的な)?サポート|持続可能な(?:未来|社会)を(?:実現|創造|目指)|未来を(?:切り開く|創造する)|新たな価値を(?:創造|提供|生み出す)|(?:課題|問題)を(?:解決|克服)し[^。\n]{0,20}未来|エコシステムを(?:構築|形成)|シナジー(?:効果)?を(?:生む|発揮|創出)/gu,
    examples: [["革新的なテクノロジーでシームレスなソリューションを提供し、持続可能な未来を実現します。", "申請書をオンラインにして、窓口の待ち時間を30分から10分に短縮しました。"], ["新たな価値を創造し、課題を解決して未来を切り開くエコシステムを構築します。", "来月から注文データを毎晩集計し、欠品を翌朝までに発注します。"], ["画期的な在庫管理システムで、作業時間を最大で約40%削減できます。", "在庫管理システムの導入で、作業時間が最大で約40%削減される可能性があります。"]],
    fine: ["このシステムは在庫を毎日1回集計します。", "駅前の再開発について市の担当者に聞いた。"],
  },
  {
    id: "ja-popularity-claim", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A crowd or a ranking does the arguing, with no source or count.", fix: "Name the source, the count or the measure; cut the claim if there is none.",
    find: /(?:多くの|たくさんの|大勢の)(?:企業|会社|店舗|人|ユーザー|お客様|方)(?:が|に)[^。\n]{0,25}(?:利用|導入|支持|選ばれ|愛用|信頼|選んで)|(?:業界|国内|日本|世界)(?:No\.?\s*1|ナンバーワン)|(?:業界|国内|日本|世界)(?:初|唯一)の[^。\n]{0,15}(?:サービス|技術|製品|取り組み)|(?:絶大な|圧倒的な)(?:信頼|人気|支持)を(?:集め|得|受けて)|選ばれ続け(?:て|る)/gu,
    examples: [["多くの企業が導入しており、絶大な信頼を得ています。", "現在、取引先は関東の12社です。"], ["業界No.1のサポート体制で、選ばれ続けています。", "問い合わせは平日9時から18時まで、電話で受け付けています。"]],
    fine: ["取引先は関東の12社です。", "この店は駅前で30年営業しています。"],
  },
  {
    id: "ja-formal-pile", strength: 2,
    why: "Stacked report-style verbs and double politeness bury a plain action; one ordinary polite request is normal Japanese.", fix: "Use the plain verb where it fits, or say who does what by when; keep normal keigo when the register needs it.",
    measure: (doc) => {
      const out = [];
      for (const s of doc.sentences) {
        const all = [...s.text.matchAll(/[\p{Script=Han}\p{Script=Hiragana}ー]{1,10}することが(?:可能です|できます)|させていただく形になります|(?:検討|確認|伺|拝見)させていただきます|ご(?:確認|検討)いただければ幸いです|(?:ご確認|ご検討)いただけますと幸いです|(?:ご検討|ご確認|ご理解)のほど(?:よろしくお願いいたします|お願い申し上げます)/gu)];
        const hard = [...s.text.matchAll(/[\p{Script=Han}\p{Script=Hiragana}ー]{1,10}することが(?:可能です|できます)|させていただく形になります/gu)];
        const chosen = hard.length ? hard : all.length >= 2 ? all : [];
        for (const m of chosen) out.push({ index: s.index + m.index, quote: m[0] });
      }
      return out;
    },
    examples: [["システムを導入することで、業務を効率化することが可能です。ぜひご検討いただければ幸いです。", "システムを入れると、伝票処理の時間が半分になります。"], ["資料を確認させていただきますので、ご確認のほどよろしくお願いいたします。", "資料を見て、金曜までに返事をください。"]],
    fine: ["明日の会議に出席できる人は教えてください。", "経費の締め日は毎月25日です。", "ご確認いただければ幸いです。", "ご確認のほどよろしくお願いいたします。", "資料を確認させていただきます。"],
  },
  {
    id: "ja-hype-hook", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A save-it-now hook promises a shortcut or a secret instead of saying what the text covers.", fix: "Say what the reader gets, with the steps, numbers or limits.",
    find: /完全保存版|永久保存版|保存必須|見逃し厳禁|知らないと損|9割の人が知らない|誰でも簡単に|一生モノ|神(?:対応|テク|技)|プロが教える|驚きの(?:方法|裏技)|衝撃の(?:事実|結果)|今すぐチェック|チャンネル登録(?:も)?お忘れなく|フォローしてね/gu,
    examples: [["保存必須！知らないと損する神テクニックをプロが教えます。チャンネル登録もお忘れなく！", "経費精算の締め切りは毎月25日です。"], ["誰でも簡単にできる驚きの方法を今すぐチェック！", "申し込みは店頭または電話で受け付けています。"]],
    fine: ["この店の営業時間は10時から19時です。", "手順は3つで、所要時間は10分です。"],
  },
  {
    id: "ja-hope-ending", strength: 2,
    why: "The text ends on a cheer or a wish for everyone rather than a fact or next step.", fix: "End on the last fact, or what happens next and when; a single ordinary polite request is not a cheer.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && /(?:できることを|成長を|幸せを|ご多幸を)願(?:っています|っております|います)|(?:一緒に|共に)(?:頑張りましょう|成長していきましょう|歩んでいきましょう)/u.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["資料は金曜日までに共有します。皆さんの成長を願っています。一緒に頑張りましょう！", "資料は金曜日までに共有します。"], ["申込書は今週中に送ってください。一緒に頑張りましょう！", "申込書は今週中に送ってください。"]],
    fine: ["明日は雨が降るでしょう。", "来週の打ち合わせは水曜10時です。", "ご確認いただければ幸いです。"],
  },
  {
    id: "ja-thanks-closer", strength: 2,
    why: "The text ends with a stock thank-you for reading.", fix: "End on the last fact, or what happens next and when.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && /(?:最後|さいご)まで(?:お読み|ご覧|読んで)(?:いただき|くださり|頂き)?(?:、)?(?:ありがとうございます|ありがとうございました)|(?:ご覧|お読み)いただき(?:、)?ありがとうございます|ご愛読(?:いただき|くださり)?ありがとうございます|(?:最後|さいご)まで(?:お付き合い|おつきあい)(?:いただき|くださり)(?:ありがとうございます|ありがとうございました)/u.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["記事は金曜日に公開します。最後までお読みいただきありがとうございました。", "記事は金曜日に公開します。"], ["手順は3つで、所要時間は10分です。ご覧いただきありがとうございます。", "手順は3つで、所要時間は10分です。"]],
    fine: ["最後まで残った課題は2つです。", "資料をお読みいただければ、担当者が確認します。", "引き続きよろしくお願いいたします。"],
  },
  {
    id: "ja-connector-pile", strength: 2,
    why: "The same formal signposts (まず, 次に, 最後に, さらに, 以上のように) open line after line.", fix: "Let the order carry itself, or keep one connector that the reader needs.",
    measure: (doc) => { const hits = [...doc.body.matchAll(/(?:^|[。！？\n])\s*(まず|次に|最後に|さらに|また|一方で|以上のように|以上より|結論として|まとめると)[、]?/gu)].map((m) => ({ index: m.index + m[0].indexOf(m[1]), quote: m[1] })); return hits.length >= 3 && new Set(hits.map((h) => h.quote)).size >= 3 ? hits : []; },
    examples: [["まず、現状を確認しましょう。次に、課題を整理します。最後に、改善策を検討します。", "現状を確認してから、課題を3つに分けて改善策を金曜までに決めます。"], ["まず売上を見ます。次に在庫を見ます。最後に広告を見ます。", "売上と在庫を見てから、広告の予算を決めます。"]],
    fine: ["まず駅まで歩いて、それから電車に乗ります。", "次に予約する人は受付に名前を書いてください。"],
  },
  {
    id: "ja-vague-source", strength: 2,
    why: "An unnamed study or expert sounds like evidence but cannot be checked.", fix: "Name the source, or cut the claim; do not invent a report.",
    find: /(?:調査|研究|データ|統計)(?:によると|では|から)[^。\n]{0,25}(?:そうです|と言われ|判明|分かり|わかり)|専門家(?:は|たちは)[^。\n]{0,20}(?:言う|述べ|指摘|話す)|多くの人が[^。\n]{0,15}(?:言う|感じ|思う|指摘)|業界では[^。\n]{0,15}(?:言われ|常識|定説)/gu,
    examples: [["調査によると、多くの人が朝の運動は効果的だと感じているそうです。", "朝の運動会には32人が参加しました。"], ["専門家は、睡眠不足が集中力を下げると指摘しています。", "昨日は4時間しか寝られず、午後の会議で集中できなかった。"]],
    fine: ["この調査は駅前の3店舗で実施しました。", "お客様アンケートの回答は42件でした。"],
  },
  {
    id: "ja-overpromise", strength: 2,
    why: "A promise with no limit or condition oversells the result.", fix: "Give the number, the condition and the limit.",
    find: /必ず(?:成功|効果|結果)|100%|絶対(?:に)?(?:できる|成功|治る)|誰でも簡単|一瞬で|魔法のように|失敗しない|リスクゼロ|完全(?:に)?解決|永遠に|今だけ無料/gu,
    examples: [["この方法なら誰でも簡単に、一瞬で英語が話せるようになります。失敗しません。", "この教材には、1日15分の会話練習が30回分入っています。"], ["リスクゼロで必ず成功する投資術を今だけ無料で公開します。", "この投資の手数料は年0.2%で、元本は保証されません。"]],
    fine: ["必ずしも全員が参加する必要はありません。", "100円ショップでノートを買った。"],
  },
  {
    id: "ja-empty-cta", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A comment or follow prompt that fits any post.", fix: "Stop at the last real point, or ask for one thing you really need.",
    find: /いかがでした(?:か|でしょうか)|ぜひコメント(?:で|欄で)?(?:教えて|お聞かせ)(?:ください|ね)|コメント欄で教えてね|フォローお願いします|拡散希望|いいね(?:と|&|＆)保存|参考になったら保存|チャンネル登録(?:を)?お願いします|ぜひ(?:この機会に)?ご検討(?:ください|いただければ幸いです)|ぜひお早めに(?:お問い合わせ|ご注文)ください/gu,
    examples: [["いかがでしたか？ぜひコメントで教えてください。参考になったら保存してください！", "店の住所は駅前通り3-2-1です。"], ["フォローお願いします！拡散希望です！", "次回の開催は11月8日です。"], ["無料トライアルは4月15日までです。ぜひこの機会にご検討ください。", "無料トライアルは4月15日までです。"]],
    fine: ["この件について意見があれば、明日の会議で言ってください。", "住所は駅前通り3-2-1です。"],
  },
  {
    id: "ja-dash-pile", strength: 2,
    why: "Two or more dramatic em dashes turn a paragraph into a stage whisper.", fix: "Use full stops and commas; keep one dash only if a real interruption needs it.",
    measure: (doc) => { const hits = [...doc.source.matchAll(/——|――/gu)].map((m) => ({ index: m.index, quote: m[0] })); return hits.length >= 2 ? hits : []; },
    examples: [["価格は安い——機能も多い——サポートも十分だ。", "価格は月額980円で、機能には自動保存と検索があります。"]],
    fine: ["「ちょっと待って——今行く」と彼は言った。"],
  },
  {
    id: "ja-hedge-stack", strength: 2,
    why: "Hedges pile up until the sentence says nothing checkable.", fix: "Keep one hedge or give the number and the limit.",
    find: /(?:かもしれません|可能性があります|と思われます)[^。\n]{0,20}(?:かもしれません|可能性があります|と思われます)|もしかすると[^。\n]{0,25}(?:かもしれません|可能性があります)|おそらく[^。\n]{0,25}(?:でしょう|可能性が高い)/gu,
    examples: [["この変更は、もしかすると売上に影響を与える可能性があるかもしれません。", "この変更で先週の売上は3%下がりました。"], ["おそらく来週には回復するでしょう。", "来週の金曜に在庫が200個届きます。"]],
    fine: ["明日は雨が降るかもしれません。", "担当者が確認してから折り返します。"],
  },
  {
    id: "ja-pseudo-insight", strength: 2,
    why: "A claim is dressed up as deeper or more certain than the facts show.", fix: "Say what changed and by how much; drop the claim of depth.",
    find: /にほかならない|に他ならない|と言っても過言では(?:ない|ありません)|と言わざるを得ません|(?:に|には)疑いの余地は(?:ない|ありません)|疑う余地は(?:ない|ありません)|間違いなく[^。\n]{0,20}(?:効果|結果|成功|重要)|まさに[^。\n]{0,15}(?:そのもの|象徴|結晶)/gu,
    examples: [["この方法こそが生産性を上げる鍵にほかならない。", "この方法で、1件あたりの入力時間が10分から6分に短くなりました。"], ["この変化は業界の常識を覆すと言っても過言ではありません。", "在宅勤務を選ぶ社員が、昨年の12人から28人に増えました。"]],
    fine: ["この計算は合っているはずです。", "間違いなく来週届きます。"],
  },
  {
    id: "ja-reader-prelude", strength: 2,
    why: "A stock prelude about organizing or explaining things for the reader delays the point.", fix: "Start with the fact or step; cut the promise to organize or explain.",
    find: /(?:主な|重要な)?(?:ポイント|内容|手順|方法|やり方|特徴|注意点|理由)(?:を|は)[^。\n]{0,12}(?:整理|確認|紹介|まとめ)(?:して)?おき(?:たい|ます)|(?:いくつか|3つ|三つ|四つ|五つ)(?:の)?(?:ポイント|コツ|方法)[^。\n]{0,10}(?:紹介|解説|説明)(?:して)?おき(?:ます|たい)/gu,
    examples: [["主なポイントを整理しておきます。料金は月額980円です。", "料金は月額980円です。"], ["便利な方法を3つ紹介しておきます。まず設定画面を開きます。", "設定画面を開き、通知をオンにします。"]],
    fine: ["先に在庫を確認しておきます。", "資料の内容は金曜までに確認します。"],
  },
  {
    id: "ja-evaluative-closer", strength: 2,
    why: "A sentence ends by rating the thing (といえます, 高い水準で実現) instead of stating what it does.", fix: "End on the number, the person or the next step; drop the evaluation.",
    find: /と(?:も)?いえ(?:ます|るでしょう|る)|と評価できます|高い水準で実現(?:され|でき)|(?:意義|効果)が(?:ある|期待できる)といえます/gu,
    examples: [["この設計は合理的だといえます。処理時間は15分から8分に短くなりました。", "処理時間は15分から8分に短くなりました。"], ["この仕組みは高い水準で実現されています。", "この仕組みは1日あたり120件を処理します。"]],
    fine: ["この店は駅から徒歩3分です。", "担当者が確認してから連絡します。"],
  },
  {
    id: "ja-discourse-repeat", strength: 2,
    why: "一方 and つまり open sentence after sentence, spelling out links the content should carry.", fix: "Let the contrast or restatement show in the facts; keep one connector at most.",
    measure: (doc) => {
      const hits = doc.sentences.filter((s) => /^\s*(?:一方|つまり)[、]?/u.test(s.text)).map((s) => ({ index: s.index, quote: s.text.slice(0, 12) }));
      return hits.length >= 3 ? hits : [];
    },
    examples: [["一方、料金は下がった。つまり、導入する会社が増えた。一方、研修の時間は減っていない。", "料金は下がり、導入する会社が増えた。研修の時間は減っていない。"], ["つまり、この案は速い。一方、費用はかかる。つまり、判断が必要だ。", "この案は速いが費用がかかる。導入するかは来週決める。"]],
    fine: ["つまり、結論は同じです。", "一方で、来月の予定はまだ決まっていません。"],
  },
];
export default rules.map((r) => ({ lang: "ja", ...r }));
