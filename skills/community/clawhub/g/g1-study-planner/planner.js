/* G1 Study Planner core: turns days until the test, daily study time, weak topics and
   recent scores into a day-by-day plan. Works in the browser and in Node. */
(function (root) {
  'use strict';
  const TOPICS = [
    { id: 'signs-regulatory', name: 'Regulatory signs', section: 'signs' },
    { id: 'signs-warning', name: 'Warning and temporary signs', section: 'signs' },
    { id: 'signs-shapes', name: 'Sign shapes, colours and school signs', section: 'signs' },
    { id: 'licensing', name: 'G1 licence conditions', section: 'rules' },
    { id: 'right-of-way', name: 'Right of way', section: 'rules' },
    { id: 'intersections', name: 'Intersections, lights and roundabouts', section: 'rules' },
    { id: 'buses', name: 'School buses and streetcars', section: 'rules' },
    { id: 'speed', name: 'Speed limits and following distance', section: 'rules' },
    { id: 'parking', name: 'Parking and stopping', section: 'rules' },
    { id: 'sharing', name: 'Sharing the road', section: 'rules' },
    { id: 'night', name: 'Night driving and bad weather', section: 'rules' },
    { id: 'points', name: 'Demerit points and penalties', section: 'rules' },
    { id: 'freeways', name: 'Freeways', section: 'rules' }
  ];
  const ACTIVITIES = {
    learn: 'Read and take notes on',
    drill: 'Topic drill with explanations:',
    cards: 'Flashcards and spaced review:',
    practice: 'Practice test with instant explanations',
    mock: 'Timed mock exam, answers at the end',
    review: 'Review every missed question and write the rule in your own words',
    numbers: 'Quick recall: distances, speeds and G1 numbers',
    rest: 'Light review only: skim your notes and get a good night\'s sleep'
  };

  function clamp(n, lo, hi) { return Math.max(lo, Math.min(hi, n)); }
  function addDays(date, n) { const d = new Date(date.getTime()); d.setDate(d.getDate() + n); return d; }
  const iso = (d) => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');

  // input: { days, minutesPerDay, weak: [topic ids], signsScore, rulesScore, startDate }
  function plan(input) {
    input = input || {};
    const days = clamp(Math.round(Number(input.days) || 0), 1, 60);
    const mins = clamp(Math.round(Number(input.minutesPerDay) || 30), 10, 240);
    const weak = (input.weak || []).filter(id => TOPICS.some(t => t.id === id));
    const start = input.startDate ? new Date(input.startDate + 'T12:00:00') : new Date();
    const byId = Object.fromEntries(TOPICS.map(t => [t.id, t]));

    // Priority list: chosen weak topics first, then a section that scored under 80, then everything else.
    const order = [];
    const push = (id) => { if (!order.includes(id)) order.push(id); };
    weak.forEach(push);
    const sScore = input.signsScore == null || input.signsScore === '' ? null : Number(input.signsScore);
    const rScore = input.rulesScore == null || input.rulesScore === '' ? null : Number(input.rulesScore);
    if (sScore != null && rScore != null) {
      const first = sScore <= rScore ? 'signs' : 'rules';
      TOPICS.filter(t => t.section === first).forEach(t => push(t.id));
    } else if (sScore != null && sScore < 80) TOPICS.filter(t => t.section === 'signs').forEach(t => push(t.id));
    else if (rScore != null && rScore < 80) TOPICS.filter(t => t.section === 'rules').forEach(t => push(t.id));
    TOPICS.forEach(t => push(t.id));

    // Which days get a mock exam: spaced through the plan, always the day before the test if there is time.
    const mockDays = new Set();
    if (days >= 3) mockDays.add(days - 1);
    if (days === 1) mockDays.add(1);
    if (days >= 7) mockDays.add(Math.max(1, Math.ceil(days / 2)));
    if (days >= 14) mockDays.add(Math.ceil(days / 4));
    if (days >= 21) mockDays.add(Math.ceil(days * 3 / 4));

    const out = [];
    let cursor = 0;
    const nextTopic = () => byId[order[cursor++ % order.length]];
    for (let d = 1; d <= days; d++) {
      const date = addDays(start, d - 1);
      const blocks = [];
      let left = mins;
      const add = (minutes, text, topic) => { if (minutes > 0) { blocks.push({ minutes, text, topic: topic || null }); left -= minutes; } };
      const phase = d === days && days > 1 ? 'test-eve' : mockDays.has(d) ? 'mock' : d <= Math.ceil(days / 3) ? 'learn' : 'practise';
      if (phase === 'test-eve') {
        add(Math.min(left, 15), ACTIVITIES.numbers);
        if (left >= 10) { const t = byId[order[0]]; add(Math.min(left, 25), ACTIVITIES.drill + ' ' + t.name + ' (your top focus)', t.id); }
        if (left > 0) add(Math.min(left, 20), ACTIVITIES.rest);
        if (left > 0) add(left, ACTIVITIES.cards + ' all signs, one last pass');
      } else if (phase === 'mock') {
        if (left >= 45) { add(35, ACTIVITIES.mock); add(left, ACTIVITIES.review); }
        else if (left >= 30) { const m = Math.round(left * 0.7); add(m, ACTIVITIES.mock); add(left, ACTIVITIES.review); }
        else add(left, ACTIVITIES.mock + ' (short on time: review misses right after)');
      } else {
        const warm = Math.min(5, Math.floor(mins / 6));
        add(warm, 'Warm-up: ' + ACTIVITIES.cards.toLowerCase() + ' signs due today');
        const t1 = nextTopic();
        const main = Math.round(left * (phase === 'learn' ? 0.6 : 0.45));
        add(main, (phase === 'learn' ? ACTIVITIES.learn : ACTIVITIES.drill) + ' ' + t1.name, t1.id);
        if (left >= 15) { const t2 = nextTopic(); add(Math.round(left * 0.5), ACTIVITIES.drill + ' ' + t2.name, t2.id); }
        if (left > 0) add(left, phase === 'learn' ? ACTIVITIES.practice + ' (signs or rules only)' : ACTIVITIES.practice);
      }
      out.push({ day: d, date: iso(date), phase, minutes: blocks.reduce((a, b) => a + b.minutes, 0), blocks });
    }
    const totalMinutes = out.reduce((a, x) => a + x.minutes, 0);
    const focus = order.slice(0, Math.max(3, weak.length)).map(id => byId[id].name);
    return {
      days, minutesPerDay: mins, totalMinutes, totalHours: Math.round(totalMinutes / 6) / 10,
      mockDays: [...mockDays].sort((a, b) => a - b), focus, plan: out,
      note: 'A study plan is a guide, not a guarantee. Aim to score above 80% on two mock exams in a row before test day.'
    };
  }

  function toText(p) {
    const lines = ['G1 study plan: ' + p.days + ' day' + (p.days > 1 ? 's' : '') + ', ' + p.minutesPerDay + ' min/day (' + p.totalHours + ' h total)', 'Focus first: ' + p.focus.join(', '), ''];
    for (const d of p.plan) {
      lines.push('Day ' + d.day + ' (' + d.date + ')');
      for (const b of d.blocks) lines.push('  - ' + b.minutes + ' min: ' + b.text);
    }
    lines.push('', p.note);
    return lines.join('\n');
  }

  const api = { TOPICS, plan, toText };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.G1Planner = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
