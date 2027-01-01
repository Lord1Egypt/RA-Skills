// Rules for Korean (beta), written from Korean usage. Honorifics, particles and ordinary connectors are not flagged by
// themselves. The pack is beta until it has a measured corpus and native review.
const rules = [
  {
    id: "ko-leftover-chat", strength: 3,
    why: "A chatbot's reply to its user is still in the text.", fix: "Delete it and start with the answer.",
    find: /(?:AI|인공지능|언어 모델)(?:로서|로써|이기 때문에|이므로)[^.\n]{0,30}|도움이 (?:되었으면|되길|될 것 같아|되었으면 좋겠)|추가로 궁금한 점이 있으시면[^.\n]{0,25}|언제든지 (?:문의|말씀)[^.\n]{0,15}|아래에 (?:정리|안내|설명)해 드리겠습니다|알겠습니다[.!]?\s*(?:아래|다음)/gu,
    examples: [["AI로서 최신 정보를 확인할 수 없습니다. 추가로 궁금한 점이 있으시면 언제든지 문의해 주세요.", "최신 재고는 매장에 전화로 확인해 주세요."], ["알겠습니다. 아래에 정리해 드리겠습니다.", "정리하면 세 가지입니다."]],
    fine: ["재고는 매일 아침 업데이트됩니다.", "자세한 내용은 매장에서 확인해 주세요."],
  },
  {
    id: "ko-contrast-frame", strength: 3,
    why: "It knocks down something nobody claimed in order to praise something else.", fix: "Say what it is. Keep the contrast only if a real person holds the first view.",
    find: /(?:단순한|단지|그저)[^.\n]{1,20}(?:아니라|것이 아니라|뿐만 아니라)[^.\n]{1,35}|(?:아니라|것이 아니라)[^.\n]{1,20}(?:그 자체|본질|핵심)[^.\n]{0,10}/gu,
    examples: [["이번 업데이트는 단순한 기능 추가가 아니라 업무 방식을 바꾸는 혁신입니다.", "이번 업데이트로 일괄 내보내기와 자동 저장이 추가됐고 월 요금은 그대로입니다."], ["중요한 것은 속도가 아니라 안정성이 핵심입니다.", "중요한 것은 페이지가 2초 안에 열리는 것입니다."]],
    fine: ["이 버튼은 삭제가 아니라 숨기기만 합니다.", "이건 실수가 아니라 뜻이 달라졌어요."],
  },
  {
    id: "ko-stock-opening", strength: 3,
    why: "An opening that would fit any article on any topic.", fix: "Start with the first sentence that could only be in this text.",
    find: /현대 사회(?:에서는|에서)|오늘날[^.\n]{0,12}(?:시대|사회)(?:에서는|에서)|급변하는 (?:시대|환경)(?:에서|속에서)|최근[^.\n]{0,18}(?:증가|늘어나|많아지)고 (?:있|있습)니다|디지털 (?:전환|시대)이 (?:가속화|진행|확산)|인터넷이 보편화되면서/gu,
    examples: [["현대 사회에서는 디지털 전환이 기업의 필수 과제가 되었습니다.", "3월부터 지출 결의를 온라인으로 바꿔 처리 기간을 5일에서 2일로 줄였습니다."], ["급변하는 시대에서 기업은 끊임없이 변해야 합니다.", "거래처가 세 곳 늘어서 계산서 마감일을 매달 20일로 앞당겼습니다."]],
    fine: ["요즘 회사 근처에 빵집이 새로 생겼습니다.", "다음 달부터 창고 선반 번호를 바꿉니다."],
  },
  {
    id: "ko-meta-opening", strength: 2,
    why: "It announces what the text will cover instead of starting with the point.", fix: "Start with the first fact, step or argument.",
    find: /(?:이|본)\s*(?:글|포스트|아티클)(?:에서는|에서)[^.\n]{0,30}(?:알아보|살펴보|정리해|소개해|설명해|다뤄|다룹니다)|(?:지금부터|이제|바로)[^.\n]{0,20}(?:알아보겠습니다|살펴보겠습니다|시작해 보겠습니다|확인해 보겠습니다|정리해 보겠습니다)|(?:함께|같이)[^.\n]{0,15}(?:살펴보겠습니다|알아보겠습니다|정리해 보겠습니다)|(?:아래|아래쪽)에서[^.\n]{0,20}(?:알아보|살펴보|정리해|소개해)/gu,
    examples: [["이 글에서는 경비 정산 절차를 다섯 단계로 정리해 드립니다.", "경비 정산은 영수증을 찍어 앱에 올리고 팀장 승인을 받으면 끝납니다."], ["지금부터 설정 방법을 알아보겠습니다.", "설정 화면에서 알림을 켜 주세요."]],
    fine: ["이 글의 작성자는 역 앞 빵집 사장입니다.", "아래에 적힌 세 곳은 모두 역에서 걸어서 5분 거리입니다."],
  },
  {
    id: "ko-buzzword", strength: 2,
    why: "Big borrowed nouns promise transformation without saying who does what.", fix: "Name the action, the number or the person.",
    find: /(?:혁신적인|차세대) (?:기술|솔루션|플랫폼|서비스)|(?:최적의|통합|맞춤형) 솔루션|시너지를 (?:창출|극대화|발휘)|(?:생태계|에코시스템)를 (?:구축|조성|형성)|지속 가능한 (?:미래|성장)을 (?:위해|만들|이끌)|무한한 가능성|새로운 가치를 (?:창출|제공|만들)|디지털 트랜스포메이션을 (?:추진|가속)|DX를 (?:추진|가속)/gu,
    examples: [["혁신적인 기술과 최적의 솔루션으로 지속 가능한 미래를 만들어갑니다.", "신청서를 온라인으로 바꿔 창구 대기 시간을 30분에서 10분으로 줄였습니다."], ["새로운 가치를 창출하고 생태계를 구축하는 DX를 추진합니다.", "다음 달부터 주문 데이터를 매일 밤 집계해 아침까지 발주합니다."]],
    fine: ["이 시스템은 재고를 하루에 한 번 집계합니다.", "역 앞 재개발에 대해 시 담당자에게 물어봤습니다."],
  },
  {
    id: "ko-popularity-claim", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A crowd or a ranking does the arguing, with no source or count.", fix: "Name the source, the count or the measure; cut the claim if there is none.",
    find: /(?:많은|수많은|수십만|수만)\s*(?:명|분|기업|회사|고객|사용자|분들)(?:이|가|의)?[^.\n]{0,25}(?:이용|사용|선택|신뢰|사랑|찾아|도입|함께)|(?:업계|국내|세계)\s*(?:1위|최고의|유일한|최초의|최고(?=[\s,.]|$))|(?:압도적|독보적)(?:인)?\s*(?:1위|선두|신뢰|인지도)|(?:고객|사용자)(?:이|가)?\s*(?:먼저\s*)?선택한|(?:누적|도입)\s*(?:고객|사용자)?[^.\n]{0,12}(?:만|천|개사)\s*(?:돌파|달성)/gu,
    examples: [["많은 기업이 이용하고 있으며, 12곳의 거래처에서 압도적인 신뢰를 받고 있습니다.", "거래처는 12곳이고 상담은 평일 오전에 전화로 받습니다."], ["업계 1위의 서비스라는 말에 걸맞게 고객이 먼저 선택한 곳입니다.", "지난달 신규 고객은 12곳이었습니다."]],
    fine: ["거래처는 12곳입니다.", "국내 최고봉은 한라산입니다."],
  },
  {
    id: "ko-formal-pile", strength: 2,
    why: "Report-style verbs and double politeness take several words to say one action.", fix: "Use the plain verb or say who does what by when.",
    find: /(?:수행|실시|확인|검토|이용|효율화|개선|최적화|자동화|간소화)(?:할 수 있습니다|하실 수 있습니다)|(?:검토|확인)해 (?:보시기|주시기) 바랍니다|(?:하는 것이|하는 게) (?:중요합니다|필요합니다)|(?:하여야|해야) 합니다|검토해 보시는 것을 (?:권장|추천)드립니다/gu,
    examples: [["시스템을 도입하면 업무를 효율화할 수 있습니다. 꼭 검토해 보시기 바랍니다.", "시스템을 쓰면 전표 처리 시간이 절반으로 줄어듭니다."], ["보안을 위해 비밀번호를 주기적으로 변경하는 것이 중요합니다.", "비밀번호는 3개월마다 바꾸고 있습니다."]],
    fine: ["내일 회의에 참석할 수 있는 분은 알려 주세요.", "경비 정산 마감은 매달 25일입니다."],
  },
  {
    id: "ko-hype-hook", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A save-it-now hook promises a shortcut or a secret instead of saying what the text covers.", fix: "Say what the reader gets, with the steps, numbers or limits.",
    find: /(?:완전|무조건|꼭) 저장(?:해|하세요|필수)?|저장 필수|놓치면 후회|모르면 손해|누구나 쉽게|초간단|3분 만에 끝내는|전문가가 알려주는|조회수 폭발|구독과 좋아요|알림 설정 (?:필수|부탁)|깜짝 (?:이벤트|할인)|충격적인 (?:사실|결과)/gu,
    examples: [["저장 필수! 모르면 손해 보는 초간단 꿀팁, 구독과 좋아요도 눌러 주세요!", "경비 정산 마감은 매달 25일입니다."], ["누구나 쉽게 따라 하는 3분 만에 끝내는 방법을 전문가가 알려주는 영상입니다.", "신청은 매장이나 전화로 받습니다."]],
    fine: ["이 가게는 10시부터 7시까지 엽니다.", "순서는 세 단계이고 10분이면 끝납니다."],
  },
  {
    id: "ko-hope-ending", strength: 2,
    why: "The text ends on a hope or a cheer for everyone.", fix: "End on the last fact, or what happens next and when.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && /(?:바랍니다|기원합니다|되시길|하시길)[.!]?$|(?:함께|같이) (?:성장|나아가|만들어|해요|해 봐요)|(?:모두|늘) 행복하세요|응원합니다/u.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["자료는 금요일까지 공유하겠습니다. 함께 성장해 나가요! 모두 행복하세요!", "자료는 금요일까지 공유하겠습니다."], ["신청서는 이번 주까지 보내 주시길 바랍니다.", "신청서는 이번 주까지 보내 주세요."]],
    fine: ["내일은 비가 올 것 같습니다.", "다음 회의는 수요일 10시입니다."],
  },
  {
    id: "ko-thanks-closer", strength: 2,
    why: "The text ends with a stock thank-you for reading.", fix: "End on the last fact, or what happens next and when.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && /(?:끝까지|마지막까지)?\s*(?:읽어|봐)\s*(?:주셔서|주셔서요)?\s*(?:감사합니다|감사해요|고맙습니다)|(?:끝까지\s*)?(?:관심|성원|사랑)\s*(?:가져|보내)\s*주셔서\s*감사합니다|앞으로도\s*(?:많은\s*)?(?:관심|성원|사랑|응원)\s*(?:부탁드립니다|부탁해요|보내 주세요)/u.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["자료는 금요일까지 공유합니다. 끝까지 읽어 주셔서 감사합니다.", "자료는 금요일까지 공유합니다."], ["순서는 세 단계이고 10분이면 끝납니다. 읽어 주셔서 감사해요!", "순서는 세 단계이고 10분이면 끝납니다."]],
    fine: ["끝까지 남은 숙제는 두 가지입니다.", "자료를 읽어 보시고 의견을 알려 주세요."],
  },
  {
    id: "ko-connector-pile", strength: 2,
    why: "The same formal signposts (첫째, 둘째, 마지막으로, 또한, 결론적으로) open sentence after sentence.", fix: "Let the order carry itself, or keep one connector that the reader needs.",
    measure: (doc) => { const hits = [...doc.body.matchAll(/(?:^|[.!?\n])\s*(첫째|둘째|셋째|먼저|다음으로|마지막으로|또한|따라서|결론적으로|요약하면)[, ]?/gu)].map((m) => ({ index: m.index + m[0].indexOf(m[1]), quote: m[1] })); return hits.length >= 3 && new Set(hits.map((h) => h.quote)).size >= 3 ? hits : []; },
    examples: [["첫째, 현황을 확인합니다. 둘째, 문제를 정리합니다. 마지막으로 개선안을 검토합니다.", "현황을 확인한 뒤 문제를 세 가지로 나누고 금요일까지 개선안을 정하겠습니다."], ["먼저 매출을 봅니다. 다음으로 재고를 봅니다. 마지막으로 광고를 봅니다.", "매출과 재고를 본 다음 광고 예산을 정합니다."]],
    fine: ["먼저 역까지 걸어간 다음 지하철을 탔습니다.", "다음으로 예약할 분은 접수처에 이름을 적어 주세요."],
  },
  {
    id: "ko-vague-source", strength: 2,
    why: "An unnamed study or expert sounds like evidence but cannot be checked.", fix: "Name the source, or cut the claim; do not invent a report.",
    find: /(?:연구|조사|데이터|통계)에 따르면[^.\n]{0,25}(?:합니다|한다고|밝혔|나타났|드러났)|전문가들은[^.\n]{0,20}(?:말합니다|밝힙니다|지적합니다|설명합니다)|많은 사람들이[^.\n]{0,15}(?:느낀다고|생각한다고|말합니다)|업계에서는[^.\n]{0,15}(?:알려져|통념|상식)/gu,
    examples: [["조사에 따르면 많은 사람들이 아침 운동이 효과적이라고 느낀다고 합니다.", "아침 운동 모임에는 32명이 참석했습니다."], ["전문가들은 수면 부족이 집중력을 떨어뜨린다고 지적합니다.", "어제는 네 시간밖에 못 자서 오후 회의에 집중하지 못했습니다."]],
    fine: ["이 조사는 역 앞 세 가게에서 진행했습니다.", "고객 설문 응답은 42건이었습니다."],
  },
  {
    id: "ko-overpromise", strength: 2,
    why: "A promise with no limit or condition oversells the result.", fix: "Give the number, the condition and the limit.",
    find: /100\s*%|절대(?:로)? (?:성공|효과|고칠)|누구나 쉽게|한 번에 (?:해결|완성)|마법처럼|실패 없는|위험 없이|완벽하게 (?:해결|해결해)|영원히|평생 (?:무료|보장)|지금만 무료/gu,
    examples: [["이 방법이면 누구나 쉽게 한 번에 해결하고 100% 성공합니다.", "이 교재에는 하루 15분 대화 연습이 30회 들어 있습니다."], ["위험 없이 평생 보장되는 투자 비법을 지금만 무료로 공개합니다.", "이 상품의 수수료는 연 0.2%이고 원금은 보장되지 않습니다."]],
    fine: ["모든 사람이 반드시 참석할 필요는 없습니다.", "100원짜리 공책을 샀습니다."],
  },
  {
    id: "ko-empty-cta", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A comment or follow prompt that fits any post.", fix: "Stop at the last real point, or ask for one thing you really need.",
    find: /어떠셨나요|어떻게 생각하시나요|댓글로 알려 주세요|댓글에 남겨 주세요|좋아요와 구독|좋아요(?:와|&|＆)구독|팔로우해 주세요|많이 공유해 주세요|구독 부탁드립니다/gu,
    examples: [["어떠셨나요? 댓글로 알려 주세요. 좋아요와 구독도 부탁드립니다!", "가게 주소는 역 앞 큰길 3-2입니다."], ["팔로우해 주세요! 많이 공유해 주세요!", "다음 행사는 11월 8일입니다."]],
    fine: ["이 안건에 의견이 있으면 내일 회의에서 말씀해 주세요.", "주소는 역 앞 큰길 3-2입니다."],
  },
  {
    id: "ko-dash-pile", strength: 2,
    why: "Two or more dramatic dashes turn a paragraph into a stage whisper.", fix: "Use full stops and commas; keep one dash only if a real interruption needs it.",
    measure: (doc) => { const hits = [...doc.source.matchAll(/—|–/gu)].map((m) => ({ index: m.index, quote: m[0] })); return hits.length >= 2 ? hits : []; },
    examples: [["가격은 싸다—기능도 많다—지원도 충분하다.", "가격은 월 980원이고 자동 저장과 검색 기능이 있습니다."]],
    fine: ["“잠깐만—지금 갈게”라고 그가 말했다."],
  },
  {
    id: "ko-hedge-stack", strength: 2,
    why: "Hedges pile up until the sentence says nothing checkable.", fix: "Keep one hedge or give the number and the limit.",
    find: /(?:할 수도 있(?:습니다|을)?|줄 수도 있(?:습니다|을)?|일 수도 있(?:습니다|을)?|될 수도 있(?:습니다|을)?|가능성이 있(?:습니다|을)?|라고 볼 수 있(?:습니다|을)?)[^.\n]{0,25}(?:할 수도 있(?:습니다|을)?|줄 수도 있(?:습니다|을)?|일 수도 있(?:습니다|을)?|될 수도 있(?:습니다|을)?|가능성이 있(?:습니다|을)?|라고 볼 수 있(?:습니다|을)?)|아마도[^.\n]{0,30}(?:할 수도|일 수도|될 수도|가능성이)/gu,
    examples: [["이 변경은 매출에 영향을 줄 수도 있을 가능성이 있습니다.", "이 변경 이후 지난주 매출은 3% 줄었습니다."], ["아마도 다음 주에는 회복될 수도 있을 것 같습니다.", "다음 주 금요일에 재고 200개가 들어옵니다."]],
    fine: ["내일 비가 올 수도 있습니다.", "담당자가 확인한 뒤 다시 연락드립니다."],
  },
  {
    id: "ko-pseudo-insight", strength: 2,
    why: "A claim is dressed up as deeper or more certain than the facts show.", fix: "Say what changed and by how much; drop the claim of depth.",
    find: /(?:라고|다고|이라는|다는)\s*(?:해도\s*)?과언이\s*(?:아니다|아닙니다|아닐 수 없다)|(?:에는|에)\s*의심(?:의|할)?\s*여지가\s*(?:없다|없습니다)|(?:임이|인 것이)\s*틀림없(?:다|습니다)|(?:의심할|의심의)\s*여지가\s*(?:없다|없습니다)|틀림없이[^.\n]{0,20}(?:효과|성과|성공|중요)/gu,
    examples: [["이번 개편은 일하는 방식을 바꾸는 혁신이라고 해도 과언이 아닙니다.", "이번 개편으로 주문 처리 시간이 20분에서 8분으로 줄었습니다."], ["이 방법의 효과에는 의심의 여지가 없습니다.", "지난달 응답 시간은 4분에서 2분으로 줄었습니다."]],
    fine: ["이 정도면 충분하다고 생각합니다.", "내일 비가 올 것 같습니다."],
  },
  {
    id: "ko-double-passive", strength: 2,
    why: "A double passive (되어진다, 되어지는) makes the sentence heavier and hides who acts.", fix: "Use the active verb or a plain passive once: 된다, 한다, 만든다.",
    find: /되어진(?:다|다는|다고|다가|다면|다|고|며)|되어지는|되어졌다|되어질|되어지고|되어지며/gu,
    examples: [["이 정책은 시민들의 의견을 반영하여 결정되어진다.", "시민 의견을 반영해 시가 다음 주에 결정한다."], ["지원금은 온라인으로 신청되어지고 있다.", "지원금은 온라인으로 신청한다."]],
    fine: ["지원금은 온라인으로 신청한다.", "문이 자동으로 닫힌다."],
  },
  {
    id: "ko-pronoun-overuse", strength: 2,
    why: "Repeating 그는, 그녀는 or 그의 where Korean normally drops the subject reads like translated English.", fix: "Drop the pronoun when the subject is clear, or use the person's name once and continue without it.",
    measure: (doc) => {
      const hits = [...doc.body.matchAll(/(?<![\p{L}])그(?:가|는|의)|그녀(?:가|는|의)/gu)].map((m) => ({ index: m.index, quote: m[0] }));
      return hits.length >= 3 ? hits : [];
    },
    examples: [["그는 회의에 늦게 도착했다. 그는 자료를 펴고, 그는 바로 설명을 시작했다.", "회의에 늦게 도착한 담당자는 자료를 펴고 바로 설명을 시작했다."], ["그녀는 보고서를 읽었다. 그녀는 표를 확인했고, 그녀의 메모도 남겼다.", "담당자는 보고서를 읽고 표를 확인한 뒤 메모를 남겼다."]],
    fine: ["그 사람은 다음 주에 온다고 했다.", "그의 동료가 자료를 보냈다."],
  },
  {
    id: "ko-translationese", strength: 2,
    why: "Stiff calques such as 의 경우, 에 있어서, ~를 통해 and 에 의해 stack up in translated or machine-written Korean.", fix: "Use plain Korean: 는/은, 에서, 로; keep at most one of these phrases when the sentence needs it.",
    measure: (doc) => {
      const hits = [...doc.body.matchAll(/(?:의 경우(?:에는|에)?|에 있어서|에 대해(?:서)?|를 통해|을 통해|에 의해|에서의|에로의)/gu)].map((m) => ({ index: m.index, quote: m[0] }));
      return hits.length >= 3 ? hits : [];
    },
    examples: [["외국인등록증의 경우 신청 절차가 복잡합니다. 이 서류는 인터넷을 통해 제출할 수 있으며, 담당자에 의해 확인됩니다.", "외국인등록증은 신청 절차가 복잡합니다. 인터넷으로 내면 담당자가 확인합니다."], ["회의에 있어서 중요한 점은 일정이며, 자료를 통해 공유되고, 팀에 의해 검토됩니다.", "회의에서 중요한 건 일정입니다. 자료는 미리 보내고 팀이 검토합니다."]],
    fine: ["그 사람의 경우는 다릅니다.", "온라인을 통해 신청할 수 있습니다."],
  },
];
export default rules.map((r) => ({ lang: "ko", ...r }));
