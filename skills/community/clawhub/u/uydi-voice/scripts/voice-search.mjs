// Shared by the Worker and the standalone Skill. A brief can imply a use case
// absent from the actual label. Keep those links directional and show the
// original evidence so clients can distinguish an inferred fit from a trait.
const concepts = new Map();
function concept(aliases, related = '', field) {
  const group = { aliases: aliases.split('|'), related: related ? related.split('|') : [], field };
  for (const alias of group.aliases) concepts.set(alias, group);
}

// Speaker attributes are distinct from the target audience. A narrator of
// children's books, for instance, need not be a child.
concept('女声|女性|女生|女音|女主播|female|woman|women', '', 'gender');
concept('男声|男性|男生|男音|男主播|male|man|men', '', 'gender');
concept('童声|儿童音|小孩声音|child voice|child|kid voice|childlike', '', 'ageGroup');
concept('年轻|青年|young|youthful', '', 'ageGroup');
concept('老人|老年|年长|elderly|senior', '', 'ageGroup');
concept('成年|成人|adult', '', 'ageGroup');
concept('温柔|柔和|轻柔|gentle|soft|tender');
concept('温暖|暖心|warm|warm-hearted');
concept('沉稳|稳重|沉静|steady|composed', 'calm');
concept('平静|舒缓|安抚|治愈|放松|calm|relaxed|soothing|calming', 'gentle|soft|meditation|composed');
concept('低沉|低音|浑厚|deep|low|bass|low-pitched');
concept('清亮|清脆|明亮|清晰|clear|bright|crisp');
concept('活泼|活力|元气|阳光|欢快|lively|energetic|cheerful|sunny');
concept('沙哑|嘶哑|husky|hoarse|raspy');
concept('磁性|magnetic|resonant|rich');
concept('气声|breathy|airiness');
concept('可爱|萌|cute|adorable');
concept('甜美|sweet');
concept('成熟|mature');
concept('亲切|友好|friendly|welcoming');
concept('自然|natural');
concept('俏皮|调皮|playful');
concept('知性|intellectual');
concept('深情|affectionate');
concept('忧伤|忧郁|伤感|melancholy|melancholic');
concept('冷淡|高冷|疏离|aloof');
concept('权威|威严|authoritative');
concept('搞怪|调皮捣蛋|mischievous', 'playful');
concept('直爽|爽朗|straightforward');
concept('优雅|典雅|elegant');
concept('浪漫|romantic');
concept('天真|纯真|innocent');
concept('智慧|睿智|wise');
concept('东北话|东北口音|northeastern accent');
concept('四川话|四川口音|sichuan accent');
concept('活灵活现|表现力|expressive');
concept('热情|激情|激昂|passionate|impassioned');
concept('英式|英音|british|british accent');
concept('美式|美音|american|american accent');

concept('睡前故事|睡前童话|哄睡|哄小朋友入睡|哄孩子入睡|哄孩子睡觉|bedtime story|bedtime stories|bedtime storyteller', "children's stories|children's audiobooks|children's audio book|storytelling");
concept("儿童故事|儿童读物|童话|儿童|孩子|少儿|children's stories|children's audiobooks|children's audio book|kids|children");
concept('足球比赛解说|足球解说|football commentary|soccer commentary', 'sports commentary|sports announcer');
concept('篮球比赛解说|篮球解说|basketball commentary', 'sports commentary|sports announcer');
concept('比赛解说|赛事实况|球赛解说|play-by-play', 'sports commentary|sports announcer');
concept('体育解说|体育赛事解说|赛事解说|体育|sports commentary|sports commentator|sports announcer|sports');
concept('讲故事|说书人|说书|故事|storytelling|storyteller|stories|story', "children's stories|audiobooks|audio book");
concept('旁白|解说|有声阅读|讲述|配音解说|narrator|narration|voiceover|voiceovers|voice-over', 'audiobooks|audio book|storytelling|documentaries');
concept('有声书配音|有声书|有声读物|听书|audiobook|audiobooks|audio book|audio books');
concept('纪录片|纪录片解说|documentary|documentaries');
concept('播客主持人|播客|podcast|podcasts|podcast host');
concept('新闻播报|新闻主播|新闻|播音|newsreader|news|news anchor|news broadcast');
concept('广告|推广|advertising|commercial|commercials');
concept('直播带货|带货|促销|sales pitch', 'advertising|sales-driven');
concept('客服|客服人员|客服代表|呼叫中心|customer service|customer support|service agent|call center');
concept('智能助手|语音助手|助手|assistant|assistants|voice assistant');
concept('聊天|对话|陪伴|闲聊|conversation|conversational|companionship|chat|voice replies');
concept('冥想|meditation|mindfulness');
concept('短视频|短片|short videos|short video');
concept('科普|网课|教学|教育|老师|teacher|tutorial|education|educational', 'voiceover explanation');
concept('游戏角色|游戏|npc|game characters|game character|video game', 'character voice');
concept('诗歌朗诵|朗诵|诗歌|poetry recitation|poetry');
const languages = new Map();
function language(aliases, ...codes) {
  for (const alias of aliases.split('|')) languages.set(alias, codes);
}
language('中文|汉语|普通话|chinese|mandarin', 'zh');
language('英语|英文|english', 'en');
language('广东话|粤语|cantonese', 'zh-yue', 'zh-yue-hk');
language('日文|日语|japanese', 'ja');
const roles = new Map();
function role(aliases, ...attributes) {
  for (const alias of aliases.split('|')) roles.set(alias, attributes);
}
role('小女孩|女孩|女童声|女童', '童声', '女声');
role('young girl|little girl|girl', 'child', 'female');
role('小男孩|男孩|男童声|男童', '童声', '男声');
role('young boy|little boy|boy', 'child', 'male');
role('暖男', '温暖', '男声');
role('甜妹', '甜美', '女声');
role('少女|年轻女性', '年轻', '女声');
role('young woman', 'young', 'female');
role('少年|年轻男性', '年轻', '男声');
role('young man', 'young', 'male');

const normalize = value => value.normalize('NFKC').toLowerCase().replaceAll('’', "'").replace(/\s+/g, ' ').trim();
const escape = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
// Bound Latin words ("male" must not match "female"), while allowing Chinese
// phrases without whitespace. Compile only fixed dictionary entries globally.
function pattern(word) {
  return (/^[a-z0-9]/.test(word) ? '(?<![a-z0-9])' : '') + escape(word) + (/[a-z0-9]$/.test(word) ? '(?![a-z0-9])' : '');
}
const phrases = new RegExp([...concepts.keys(), ...roles.keys(), ...languages.keys()].sort((a, b) => b.length - a.length).map(pattern).join('|'), 'gu');
const filler = /\b(?:a|an|the|and|or|for|with|voice|voices|please|find|to|read|looking|i|want|need)\b|请帮我|帮我|我想要|给我|推荐|找一个|找一位|找个|适合|用来|一个|一位|声音|进行|配音|给|讲|为|请|找|做|的|用|和|来|读|有|带点/gu;

function parseBrief(query) {
  const groups = new Map();
  function add(term) {
    if (roles.has(term)) return roles.get(term).forEach(add);
    if (languages.has(term)) {
      const codes = languages.get(term);
      if (!groups.has(codes)) groups.set(codes, { term, codes });
      return;
    }
    const entry = concepts.get(term) ?? { aliases: [term], related: [] };
    if (groups.has(entry.aliases[0])) return;
    const words = [term, ...entry.aliases.filter(word => word !== term), ...entry.related];
    const checks = words.map((word, i) => ({
      test: new RegExp(pattern(word), 'u'),
      kind: i === 0 ? 'literal' : i < entry.aliases.length ? 'equivalent' : 'related',
    }));
    groups.set(entry.aliases[0], { term, field: entry.field, checks });
  }
  // Treat catalog IDs as indivisible, even if they contain a known adjective.
  if (/^[a-z0-9]+-[\w.-]+$/.test(query) && !concepts.has(query)) add(query);
  else {
    const remaining = query.replace(phrases, term => { add(term); return ' '; }).replace(filler, ' ');
    for (const term of remaining.match(/[\p{L}\p{N}_]+(?:[.:-][\p{L}\p{N}_]+)*/gu) ?? []) add(term);
  }
  if (!groups.size) groups.set(query, { term: query, nameOnly: true });
  return [...groups.values()];
}

function evidenceFields(voice) {
  const fields = ['name', 'nativeName', 'id', 'scenario', 'traits', 'description', 'gender', 'ageGroup'];
  return fields.filter(key => voice[key] && voice[key] !== 'unknown')
    .map(field => {
      const text = voice[field];
      // Audition suggestions are examples, not voice attributes.
      const evidence = field === 'description' && voice.voiceType !== 'user'
        ? text.split(/\. (?:Try|Compare) /, 1)[0] : text;
      return { field, text, value: normalize(evidence) };
    });
}

function evidenceFor(group, fields, voice) {
  const { term, checks, field } = group;
  if (group.nameOnly) return;
  if (group.codes) {
    const language = group.codes.find(code => voice.languages?.includes(code));
    return language && { term, field: 'languages', text: language, kind: 'equivalent' };
  }
  for (const { test, kind } of checks) {
    const hit = fields.find(entry => {
      if (field && entry.field !== field) {
        // Personal prompts can describe a speaker even when structured data
        // is unavailable. Explicit --gender / --age filters still require it.
        if (voice.voiceType !== 'user' || entry.field !== 'description') return false;
      }
      return test.test(entry.value);
    });
    if (hit) return { term, field: hit.field, text: hit.text, kind };
  }
}

// More covered concepts always outrank fewer. Within a tie prefer exact names
// and explicit labels over related scenarios. Stable sorting keeps the catalog
// order for equally supported results, including across API page boundaries.
export function rankVoices(voices, query, matchMode = 'all') {
  const normalized = normalize(query);
  const groups = parseBrief(normalized);
  const results = [];
  for (const voice of voices) {
    const fields = evidenceFields(voice);
    const exact = fields.find(f => ['id', 'name', 'nativeName'].includes(f.field) && f.value === normalized);
    const matchEvidence = [], unmatchedTerms = [];
    for (const group of groups) {
      const evidence = exact
        ? { term: group.term, field: exact.field, text: exact.text, kind: 'literal' }
        : evidenceFor(group, fields, voice);
      if (evidence) matchEvidence.push(evidence);
      else {
        unmatchedTerms.push(group.term);
        if (matchMode === 'all') break;
      }
    }
    if (!matchEvidence.length || (matchMode === 'all' && unmatchedTerms.length)) continue;
    const quality = matchEvidence.reduce((sum, e) => sum + (e.kind === 'related' ? 0 : e.kind === 'literal' ? 20 : 15), 0);
    const score = 100 * matchEvidence.length + Math.round(quality / matchEvidence.length) + (exact ? 50 : 0);
    results.push({ ...voice, score, matchedTerms: matchEvidence.map(e => e.term), unmatchedTerms, matchEvidence });
  }
  return { queryTerms: groups.map(g => g.term), matchMode, voices: results.sort((a, b) => b.score - a.score) };
}
