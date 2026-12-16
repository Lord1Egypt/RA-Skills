const RACING_ORIGIN = 'https://racing.hkjc.com';
const RACE_CARD_PATHS = {
  'zh-HK': '/zh-hk/local/information/racecard',
  en: '/en-us/local/information/racecard'
};
const RACE_RESULTS_PATHS = {
  'zh-HK': '/zh-hk/local/information/localresults',
  en: '/en-us/local/information/localresults'
};

function normalizeLocale(locale) {
  if (!locale) return 'en';
  const normalized = String(locale).trim();
  const aliases = {
    zh: 'zh-HK',
    zh_hk: 'zh-HK',
    'zh-hk': 'zh-HK',
    tc: 'zh-HK',
    'traditional-chinese': 'zh-HK',
    bilingual: 'bilingual',
    'zh-hk': 'zh-HK',
    'en-us': 'en',
    'en-gb': 'en',
    english: 'en',
    en: 'en'
  };
  return aliases[normalized.toLowerCase()] || null;
}

function localizedText(locale, zhHK, english) {
  return locale === 'zh-HK' ? zhHK : english;
}

function decodeHtml(value) {
  return value
    .replace(/&nbsp;|&#160;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&#(x[0-9a-f]+|\d+);/gi, (_, code) => {
      const radix = code[0].toLowerCase() === 'x' ? 16 : 10;
      const number = Number.parseInt(radix === 16 ? code.slice(1) : code, radix);
      return Number.isFinite(number) ? String.fromCodePoint(number) : _;
    });
}

function textFromHtml(html) {
  return decodeHtml(html
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, ' ')
    .replace(/<br\b[^>]*>/gi, '\n')
    .replace(/<\/(?:div|p|tr|table|h[1-6]|li|td|th)>/gi, '\n')
    .replace(/<[^>]+>/g, ' '))
    .split(/\r?\n/)
    .map(line => line.replace(/\s+/g, ' ').trim())
    .filter(Boolean);
}

function cellText(html) {
  return textFromHtml(html).join(' ').trim();
}

function parseDate(date) {
  if (!date) return null;
  const match = /^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/.exec(date);
  if (!match) {
    throw new Error(`Invalid date "${date}". Expected YYYY-MM-DD.`);
  }
  const [, year, month, day] = match;
  return `${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`;
}

function formatHkjcDate(date) {
  return parseDate(date).replace(/-/g, '/');
}

function englishDateToIso(value) {
  const match = /(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+([A-Za-z]+)\s+(\d{1,2}),\s+(\d{4})/i.exec(value);
  if (!match) return null;
  const months = {
    january: '01', february: '02', march: '03', april: '04',
    may: '05', june: '06', july: '07', august: '08',
    september: '09', october: '10', november: '11', december: '12'
  };
  const month = months[match[1].toLowerCase()];
  if (!month) return null;
  return `${match[3]}-${month}-${match[2].padStart(2, '0')}`;
}

function chineseDateToIso(value) {
  const match = /(\d{4})年(\d{1,2})月(\d{1,2})日/.exec(value);
  if (!match) return null;
  return `${match[1]}-${match[2].padStart(2, '0')}-${match[3].padStart(2, '0')}`;
}

function meetingDateToIso(value) {
  return englishDateToIso(value) || chineseDateToIso(value);
}

function numericValue(value) {
  const normalized = value.replace(/,/g, '').trim();
  if (!normalized || normalized === '-') return null;
  const parsed = Number(normalized);
  return Number.isFinite(parsed) ? parsed : null;
}

function rowsFromTable(tableHtml) {
  return [...tableHtml.matchAll(/<tr\b[^>]*>([\s\S]*?)<\/tr>/gi)].map(row => {
    return [...row[1].matchAll(/<(?:td|th)\b[^>]*>([\s\S]*?)<\/(?:td|th)>/gi)]
      .map(cell => cell[1]);
  });
}

function findTable(html, className) {
  const tags = /<table\b[^>]*>|<\/table\s*>/gi;
  let match;
  while ((match = tags.exec(html)) !== null) {
    if (/^<\/table/i.test(match[0])) continue;
    const classValue = /\bclass\s*=\s*["']([^"']*)["']/i.exec(match[0])?.[1] || '';
    if (!classValue.split(/\s+/).includes(className)) continue;

    let depth = 1;
    let endTag;
    while ((endTag = tags.exec(html)) !== null) {
      if (/^<\/table/i.test(endTag[0])) depth--;
      else depth++;
      if (depth === 0) return html.slice(match.index, tags.lastIndex);
    }
    return null;
  }
  return null;
}

function findColumn(headers, expression) {
  return headers.findIndex(header => expression.test(cellText(header)));
}

function getHorseId(horseCell) {
  const href = /\bhref\s*=\s*["']([^"']+)["']/i.exec(horseCell)?.[1];
  if (!href) return null;
  const decodedHref = decodeHtml(href);
  const queryValue = /[?&]horseid=([^&#]+)/i.exec(decodedHref)?.[1];
  if (queryValue) return decodeURIComponent(queryValue);
  return null;
}

function getRaceNavigation(html, path) {
  const pageUrl = new URL(path, RACING_ORIGIN);
  const routes = new Map();
  for (const match of html.matchAll(/\bhref\s*=\s*["']([^"']+)["']/gi)) {
    const href = decodeHtml(match[1]);
    let url;
    try {
      url = new URL(href, pageUrl);
    } catch {
      continue;
    }
    if (url.origin !== RACING_ORIGIN || !url.pathname.endsWith(path.split('?')[0])) continue;
    const raceNo = Number.parseInt(url.searchParams.get('RaceNo'), 10);
    if (!Number.isInteger(raceNo) || raceNo < 1) continue;
    routes.set(raceNo, {
      raceNo,
      venueCode: url.searchParams.get('Racecourse'),
      date: url.searchParams.get('racedate')
    });
  }
  return [...routes.values()].sort((left, right) => left.raceNo - right.raceNo);
}

function buildUrl(path, date, raceNo, venueCode) {
  const url = new URL(path, RACING_ORIGIN);
  if (date) url.searchParams.set('racedate', formatHkjcDate(date));
  if (venueCode) url.searchParams.set('Racecourse', venueCode);
  if (raceNo != null) url.searchParams.set('RaceNo', String(raceNo));
  return url;
}

async function fetchHtml(url, label) {
  const response = await fetch(url, { headers: { accept: 'text/html' } });
  if (!response.ok) {
    throw new Error(`HKJC ${label} request failed with HTTP ${response.status}.`);
  }
  return response.text();
}

function parseRaceCardPage(html, expectedDate, expectedRaceNo, locale = 'en') {
  const mainContent = html.slice(Math.max(0, html.indexOf('id="innerContent"')));
  const header = locale === 'zh-HK'
    ? /第\s*(\d+)\s*場\s*-\s*([^<\r\n]+)/i.exec(mainContent)
    : /Race\s+(\d+)\s*-\s*([^<\r\n]+)/i.exec(mainContent);
  if (!header) return null;

  const raceNo = Number.parseInt(header[1], 10);
  if (expectedRaceNo != null && raceNo !== expectedRaceNo) {
    throw new Error(`HKJC race-card page returned race ${raceNo} instead of race ${expectedRaceNo}.`);
  }

  const headerIndex = header.index;
  const summaryHtml = mainContent.slice(headerIndex, headerIndex + 1800);
  const summaryLines = textFromHtml(summaryHtml);
  const dateLine = summaryLines.find(line => meetingDateToIso(line));
  const pageDate = dateLine ? meetingDateToIso(dateLine) : null;
  if (expectedDate && pageDate !== parseDate(expectedDate)) {
    throw new Error(`HKJC race-card page date mismatch: expected ${parseDate(expectedDate)}, received ${pageDate || 'unknown'}.`);
  }

  const venueMatch = locale === 'zh-HK'
    ? /,\s*(跑馬地|沙田),\s*\d{1,2}:\d{2}/.exec(dateLine || '')
    : /,\s+(Happy Valley|Sha Tin),\s+\d{1,2}:\d{2}/i.exec(dateLine || '');
  const venue = venueMatch ? (locale === 'zh-HK'
    ? venueMatch[1]
    : venueMatch[1]) : null;
  const summaryText = summaryLines.join(' ');
  const distance = Number.parseInt(/\b(\d{3,4})M\b/i.exec(summaryText)?.[1], 10) || null;
  const distanceZh = Number.parseInt(/(\d{3,4})米/.exec(summaryText)?.[1], 10) || null;
  const classMatch = locale === 'zh-HK'
    ? /第([一二三四五六七八九十\d]+)班/.exec(summaryText)
    : /\bClass\s+(\d+)\b/i.exec(summaryText);
  const goingMatch = locale === 'zh-HK'
    ? /好地|快地|黏地|濕地|(泥地)[\u4e00-\u9fff]*/.exec(summaryText)
    : (/\bGoing\s*:\s*([A-Z][A-Z -]*)/i.exec(summaryText)
      || /,\s*(GOOD|YIELDING|SOFT|HEAVY|FAST|SLOW|WET|FIRM)\b/i.exec(summaryText));
  const table = findTable(mainContent, 'starter');
  if (!table) {
    throw new Error(`HKJC race-card page for ${pageDate || 'unknown date'} race ${raceNo} has no runner table.`);
  }

  const tableRows = rowsFromTable(table);
  const headers = tableRows[0] || [];
  const columns = {
    horseNo: findColumn(headers, locale === 'zh-HK'
      ? /^(?:馬匹編號|馬號)$/
      : /^Horse No\.?$/i),
    form: findColumn(headers, locale === 'zh-HK'
      ? /^(?:6次近績|近六仗|最近6次)$/
      : /^Last 6 Runs$/i),
    horseName: findColumn(headers, locale === 'zh-HK'
      ? /^馬名$/
      : /^Horse$/i),
    weight: findColumn(headers, locale === 'zh-HK'
      ? /^負磅$/
      : /^Wt\.?$/i),
    jockey: findColumn(headers, locale === 'zh-HK'
      ? /^騎師$/
      : /^Jockey$/i),
    barrier: findColumn(headers, locale === 'zh-HK'
      ? /^檔位$/
      : /^Draw$/i),
    trainer: findColumn(headers, locale === 'zh-HK'
      ? /^練馬師$/
      : /^Trainer$/i),
    gear: findColumn(headers, locale === 'zh-HK'
      ? /^配備$/
      : /^Gear$/i),
    winOdds: findColumn(headers, locale === 'zh-HK'
      ? /^(?:獨贏)?賠率$/
      : /^(?:Win )?Odds$/i),
    placeOdds: findColumn(headers, locale === 'zh-HK'
      ? /^位置賠率$/
      : /^Place Odds$/i)
  };
  const optionalColumns = new Set(['winOdds', 'placeOdds']);
  const missingColumns = Object.entries(columns)
    .filter(([name, index]) => index < 0 && !optionalColumns.has(name))
    .map(([name]) => name);
  if (missingColumns.length) {
    throw new Error(`HKJC race-card runner table is missing columns: ${missingColumns.join(', ')}.`);
  }

  const horses = tableRows.slice(1).map(row => {
    const get = name => row[columns[name]] ? cellText(row[columns[name]]) : '';
    const jockeyCell = get('jockey');
    const allowanceMatch = /\((-?\d+)\)\s*$/.exec(jockeyCell);
    const horseCell = row[columns.horseName] || '';
    const horseName = cellText(horseCell);
    const pastRuns = get('form').split('/').map(value => Number.parseInt(value, 10)).filter(Number.isFinite).reverse();
    const gear = get('gear').split('/').map(value => value.trim()).filter(value => value && value !== '-');
    const jockeyName = jockeyCell.replace(/\s*\(-?\d+\)\s*$/, '').trim() || null;
    const trainerName = get('trainer') || null;

    return {
      barrier: numericValue(get('barrier')),
      horseNo: numericValue(get('horseNo')),
      horseName: horseName || (locale === 'zh-HK' ? '（無繁體中文馬名）' : '(no English name)'),
      horseId: getHorseId(horseCell),
      weight: numericValue(get('weight')),
      jockey: jockeyName,
      jockeyAllowance: allowanceMatch ? Number.parseInt(allowanceMatch[1], 10) : null,
      trainer: trainerName,
      pastRuns,
      gear,
      winOdds: columns.winOdds >= 0 ? numericValue(get('winOdds')) : null,
      placeOdds: columns.placeOdds >= 0 ? numericValue(get('placeOdds')) : null
    };
  }).filter(horse => horse.horseNo != null && horse.barrier != null);

  const chineseClassMap = { '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6 };
  const classNumber = locale === 'zh-HK'
    ? (chineseClassMap[classMatch?.[1]] || Number.parseInt(classMatch?.[1], 10) || null)
    : (classMatch ? Number.parseInt(classMatch[1], 10) : null);

  const venueCode = venue === '跑馬地' || venue === 'Happy Valley'
    ? 'HV'
    : venue === '沙田' || venue === 'Sha Tin'
      ? 'ST'
      : null;
  const goingValue = goingMatch ? (locale === 'zh-HK'
    ? (goingMatch[0] || null)
    : (goingMatch[1] || goingMatch[0]).trim()) : null;

  return {
    raceNo,
    raceName: header[2].trim(),
    venue,
    venueCode,
    date: pageDate,
    distance: distanceZh || distance,
    class: classNumber != null
      ? (locale === 'zh-HK' ? `第${classMatch[1]}班` : `Class ${classNumber}`)
      : null,
    going: goingValue,
    horses
  };
}

function mergeLocalizedRaceCards(primaryRace, otherRace, locale) {
  if (!otherRace) return primaryRace;
  const otherByKey = new Map(otherRace.horses.map(horse => [
    horse.horseId || `${otherRace.raceNo}:${horse.horseNo}`,
    horse
  ]));
  const warnings = [];
  const horses = primaryRace.horses.map(primaryHorse => {
    const key = primaryHorse.horseId || `${primaryRace.raceNo}:${primaryHorse.horseNo}`;
    const otherHorse = otherByKey.get(key);
    if (!otherHorse) {
      warnings.push({ code: 'LOCALIZED_RUNNER_MISSING', horseNo: primaryHorse.horseNo });
      return primaryHorse;
    }
    const fields = ['horseNo', 'barrier', 'weight', 'jockeyAllowance', 'pastRuns'];
    for (const field of fields) {
      const primaryValue = JSON.stringify(primaryHorse[field]);
      const otherValue = JSON.stringify(otherHorse[field]);
      if (primaryValue !== otherValue) {
        warnings.push({ code: 'LOCALIZED_VALUE_CONFLICT', horseNo: primaryHorse.horseNo, field });
      }
    }
    const primaryLocaleIsZh = locale === 'zh-HK';
    return {
      ...primaryHorse,
      name: {
        zhHK: primaryLocaleIsZh ? primaryHorse.horseName : (otherHorse.horseName || null),
        en: primaryLocaleIsZh ? (otherHorse.horseName || null) : primaryHorse.horseName
      },
      jockeyName: {
        zhHK: primaryLocaleIsZh ? primaryHorse.jockey : (otherHorse.jockey || null),
        en: primaryLocaleIsZh ? (otherHorse.jockey || null) : primaryHorse.jockey,
        allowance: primaryHorse.jockeyAllowance
      },
      trainerName: {
        zhHK: primaryLocaleIsZh ? primaryHorse.trainer : (otherHorse.trainer || null),
        en: primaryLocaleIsZh ? (otherHorse.trainer || null) : primaryHorse.trainer
      },
      displayName: `${primaryHorse.horseNo} ${primaryLocaleIsZh ? primaryHorse.horseName : primaryHorse.horseName}`
    };
  });
  return { ...primaryRace, horses, warnings };
}

async function fetchRaceCardMeeting({ date, raceNo, locale = 'en' }) {
  const normalizedLocale = normalizeLocale(locale);
  if (!normalizedLocale) throw new Error(`Invalid locale "${locale}". Supported locales: zh-HK, en, bilingual.`);
  const primaryDisplayLocale = normalizedLocale === 'zh-HK' ? 'zh-HK' : 'en';
  const primaryPath = RACE_CARD_PATHS[primaryDisplayLocale];
  const firstRaceNo = raceNo == null ? 1 : Number(raceNo);
  const firstUrl = buildUrl(primaryPath, date, firstRaceNo);
  const firstHtml = await fetchHtml(firstUrl, 'race-card');
  const firstRace = parseRaceCardPage(firstHtml, date, firstRaceNo, primaryDisplayLocale);
  if (!firstRace) return { meeting: null, races: [] };

  const otherLocale = primaryDisplayLocale === 'zh-HK' ? 'en' : 'zh-HK';
  const otherPath = RACE_CARD_PATHS[otherLocale];
  let otherFirstRace = null;
  try {
    const otherHtml = await fetchHtml(buildUrl(otherPath, date, firstRaceNo), 'race-card');
    otherFirstRace = parseRaceCardPage(otherHtml, date, firstRaceNo, otherLocale);
  } catch (error) {
    console.warn(`HKJC ${otherLocale} race-card fetch failed: ${error.message}`);
  }
  const mergedFirstRace = mergeLocalizedRaceCards(firstRace, otherFirstRace, primaryDisplayLocale);

  const meeting = {
    venue: mergeLocalizedRaceCards(firstRace, otherFirstRace, primaryDisplayLocale).venue,
    venueCode: mergedFirstRace.venueCode,
    date: mergedFirstRace.date,
    weather: null,
    trackCondition: mergedFirstRace.going
  };
  if (raceNo != null) return { meeting, races: [mergedFirstRace] };

  const raceRoutes = getRaceNavigation(firstHtml, primaryPath);
  const races = [mergedFirstRace];
  for (const route of raceRoutes) {
    if (route.raceNo === firstRaceNo) continue;
    const routeDate = route.date ? parseDate(route.date.replace(/\//g, '-')) : date;
    if (routeDate !== mergedFirstRace.date) continue;
    const url = buildUrl(primaryPath, mergedFirstRace.date, route.raceNo, route.venueCode || mergedFirstRace.venueCode);
    const html = await fetchHtml(url, 'race-card');
    const race = parseRaceCardPage(html, mergedFirstRace.date, route.raceNo, primaryDisplayLocale);
    if (!race) throw new Error(`HKJC did not return race-card data for race ${route.raceNo} on ${mergedFirstRace.date}.`);
    let otherRace = null;
    try {
      const otherHtml = await fetchHtml(buildUrl(otherPath, mergedFirstRace.date, route.raceNo, route.venueCode || mergedFirstRace.venueCode), 'race-card');
      otherRace = parseRaceCardPage(otherHtml, mergedFirstRace.date, route.raceNo, otherLocale);
    } catch (error) {
      console.warn(`HKJC ${otherLocale} race-card fetch failed for race ${route.raceNo}: ${error.message}`);
    }
    races.push(mergeLocalizedRaceCards(race, otherRace, primaryDisplayLocale));
  }
  return { meeting, races };
}

function parseRaceResultsPage(html, expectedDate, expectedRaceNo, locale = 'en') {
  const mainContent = html.slice(Math.max(0, html.indexOf('id="innerContent"')));
  const resultTable = findTable(mainContent, 'draggable');
  if (!resultTable) return null;

  const rows = rowsFromTable(resultTable);
  const headers = rows[0] || [];
  const columns = {
    position: findColumn(headers, locale === 'zh-HK' ? /^名次$/ : /^(?:Pla\.?|Position)$/i),
    horseNo: findColumn(headers, locale === 'zh-HK' ? /^(?:馬號|馬匹編號)$/ : /^Horse No\.?$/i),
    horseName: findColumn(headers, locale === 'zh-HK' ? /^馬名$/ : /^Horse$/i),
    jockey: findColumn(headers, locale === 'zh-HK' ? /^騎師$/ : /^Jockey$/i),
    trainer: findColumn(headers, locale === 'zh-HK' ? /^練馬師$/ : /^Trainer$/i),
    actualWeight: findColumn(headers, locale === 'zh-HK' ? /^實際\s*負磅$/ : /^Act\. Wt\.?$/i),
    declaredHorseWeight: findColumn(headers, locale === 'zh-HK' ? /^排位\s*體重$/ : /^Declar\. Horse Wt\.?$/i),
    barrier: findColumn(headers, locale === 'zh-HK' ? /^檔位$/ : /^Dr\.?$/i),
    lengthsBehind: findColumn(headers, locale === 'zh-HK' ? /^(?:頭馬\s*)?距離$/ : /^LBW$/i),
    runningPosition: findColumn(headers, locale === 'zh-HK' ? /^沿途\s*走位$/ : /^Running Position$/i),
    finishTime: findColumn(headers, locale === 'zh-HK' ? /^完成\s*時間$/ : /^Finish Time$/i),
    winOdds: findColumn(headers, locale === 'zh-HK' ? /^獨贏\s*賠率$/ : /^Win Odds$/i)
  };
  const missingColumns = Object.entries(columns).filter(([, index]) => index < 0).map(([name]) => name);
  if (missingColumns.length) {
    throw new Error(`HKJC results runner table is missing columns: ${missingColumns.join(', ')}.`);
  }

  const summary = textFromHtml(mainContent);
  const resultHeader = locale === 'zh-HK'
    ? summary.find(line => /^第\s*\d+\s*場/.test(line))
    : summary.find(line => /^RACE\s+\d+\s*\(\d+\)/i.test(line));
  const headerMatch = locale === 'zh-HK'
    ? (resultHeader && /^第\s*(\d+)\s*場(?:\s*\((\d+)\))?/i.exec(resultHeader))
    : (resultHeader && /^RACE\s+(\d+)\s*(?:\((\d+)\))?/i.exec(resultHeader));
  const raceNo = headerMatch ? Number.parseInt(headerMatch[1], 10) : null;
  if (raceNo == null) throw new Error('Unable to determine the race number from the HKJC results page.');
  if (expectedRaceNo != null && raceNo !== expectedRaceNo) {
    throw new Error(`HKJC results page returned race ${raceNo} instead of race ${expectedRaceNo}.`);
  }

  const raceInfo = summary.find(line => locale === 'zh-HK'
    ? /第[一二三四五六七八九十\d]+班.*\d{3,4}米/.test(line)
    : /\bClass\s+\d+\s*-\s*\d{3,4}M\b/i.test(line)) || '';
  const raceInfoIndex = summary.indexOf(raceInfo);
  const raceName = summary.slice(raceInfoIndex >= 0 ? raceInfoIndex + 1 : 0).find(line =>
    locale === 'zh-HK'
      ? /(?:讓賽|盃|錦標|碟|杯)/u.test(line)
      : /\b(?:HANDICAP|STAKES|CUP|PLATE|MILE|TROPHY)\b/i.test(line)
  ) || null;
  const classMatch = locale === 'zh-HK'
    ? /第([一二三四五六七八九十\d]+)班/.exec(raceInfo)
    : /\bClass\s+(\d+)\b/i.exec(raceInfo);
  const distanceMatch = locale === 'zh-HK'
    ? /(\d{3,4})米/.exec(raceInfo)
    : /\b(\d{3,4})M\b/i.exec(raceInfo);
  const goingMatch = locale === 'zh-HK'
    ? /好地|快地|黏地|濕地/.exec(raceInfo)
    : /\bGoing\s*:\s*([A-Z][A-Z -]*)/i.exec(raceInfo);
  const venueMatch = locale === 'zh-HK'
    ? /^(跑馬地|沙田):?$/.exec(summary.find(line => /^(跑馬地|沙田):?$/.test(line)) || '')
    : /^(Happy Valley|Sha Tin):?$/i.exec(summary.find(line => /^(Happy Valley|Sha Tin):?$/i.test(line)) || '');
  const routes = getRaceNavigation(html, RACE_RESULTS_PATHS[locale] || RACE_RESULTS_PATHS.en);
  const route = routes[0];
  const pageDate = expectedDate
    ? parseDate(expectedDate)
    : route?.date
      ? parseDate(route.date.replace(/\//g, '-'))
      : null;
  if (expectedDate && route?.date && parseDate(route.date.replace(/\//g, '-')) !== parseDate(expectedDate)) {
    throw new Error(`HKJC results page date mismatch: expected ${parseDate(expectedDate)}, received ${route.date}.`);
  }

  const runnerRows = rows.slice(1).filter(row => row.some(cell => cellText(cell)));
  const results = runnerRows.map(row => {
    const get = name => row[columns[name]] ? cellText(row[columns[name]]) : '';
    const horseCell = row[columns.horseName] || '';
    const fullHorseName = cellText(horseCell);
    return {
      position: get('position') || null,
      horseNo: numericValue(get('horseNo')),
      horseName: fullHorseName.replace(/\s+\([A-Z]\d{3}\)$/i, '') || '(no English name)',
      horseId: getHorseId(horseCell),
      jockey: get('jockey') || null,
      trainer: get('trainer') || null,
      actualWeight: numericValue(get('actualWeight')),
      declaredHorseWeight: numericValue(get('declaredHorseWeight')),
      barrier: numericValue(get('barrier')),
      lengthsBehind: get('lengthsBehind') || null,
      runningPosition: get('runningPosition') || null,
      finishTime: get('finishTime') || null,
      winOdds: numericValue(get('winOdds'))
    };
  }).filter(result => result.horseNo != null);

  const dividendTable = findTable(mainContent, 'f_fs13');
  const dividendRows = dividendTable ? rowsFromTable(dividendTable).slice(2) : [];
  const dividends = dividendRows.map(row => {
    const values = row.map(cellText);
    if (values.length < 3 || !values[0]) return null;
    return {
      pool: values[0],
      winningCombination: values[1] || null,
      dividend: numericValue(values[2])
    };
  }).filter(Boolean);

  const chineseClassMap = { '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6 };
  const classNumber = locale === 'zh-HK'
    ? (chineseClassMap[classMatch?.[1]] || Number.parseInt(classMatch?.[1], 10) || null)
    : (classMatch ? Number.parseInt(classMatch[1], 10) : null);
  return {
    raceNo,
    raceId: headerMatch?.[2] ? Number.parseInt(headerMatch[2], 10) : null,
    raceName,
    class: classNumber != null
      ? (locale === 'zh-HK' ? `第${classMatch[1]}班` : `Class ${classNumber}`)
      : null,
    distance: distanceMatch ? Number.parseInt(distanceMatch[1], 10) : null,
    going: goingMatch ? (locale === 'zh-HK' ? goingMatch[0] : goingMatch[1].trim()) : null,
    results,
    dividends,
    date: pageDate,
    venue: venueMatch ? venueMatch[1] : null,
    venueCode: route?.venueCode || (venueMatch?.[1] === 'Happy Valley' ? 'HV' : venueMatch?.[1] === 'Sha Tin' ? 'ST' : null)
  };
}

function mergeLocalizedResultsRace(primaryRace, otherRace, locale) {
  if (!otherRace) return primaryRace;
  const primaryLocaleIsZh = locale === 'zh-HK';
  const otherByKey = new Map(otherRace.results.map(result =>
    [result.horseId || `${primaryRace.raceNo}:${result.horseNo}`, result]
  ));
  const warnings = [];
  const results = primaryRace.results.map(primaryResult => {
    const key = primaryResult.horseId || `${primaryRace.raceNo}:${primaryResult.horseNo}`;
    const otherResult = otherByKey.get(key);
    if (!otherResult) {
      warnings.push({ code: 'LOCALIZED_RESULT_RUNNER_MISSING', horseNo: primaryResult.horseNo });
      return primaryResult;
    }
    const primaryLocaleIsZh = locale === 'zh-HK';
    return {
      ...primaryResult,
      name: {
        zhHK: primaryLocaleIsZh ? primaryResult.horseName : (otherResult.horseName || null),
        en: primaryLocaleIsZh ? (otherResult.horseName || null) : primaryResult.horseName
      },
      jockeyName: {
        zhHK: primaryLocaleIsZh ? primaryResult.jockey : (otherResult.jockey || null),
        en: primaryLocaleIsZh ? (otherResult.jockey || null) : primaryResult.jockey
      },
      trainerName: {
        zhHK: primaryLocaleIsZh ? primaryResult.trainer : (otherResult.trainer || null),
        en: primaryLocaleIsZh ? (otherResult.trainer || null) : primaryResult.trainer
      }
    };
  });
  return {
    ...primaryRace,
    raceNameLocalized: {
      zhHK: primaryLocaleIsZh ? primaryRace.raceName : (otherRace.raceName || null),
      en: primaryLocaleIsZh ? (otherRace.raceName || null) : primaryRace.raceName
    },
    results,
    warnings
  };
}

async function fetchRaceResults({ date, raceNo, locale = 'en' }) {
  const normalizedLocale = normalizeLocale(locale);
  if (!normalizedLocale) throw new Error(`Invalid locale "${locale}". Supported locales: zh-HK, en, bilingual.`);
  const primaryDisplayLocale = normalizedLocale === 'zh-HK' ? 'zh-HK' : 'en';
  const primaryPath = RACE_RESULTS_PATHS[primaryDisplayLocale];
  const otherLocale = primaryDisplayLocale === 'zh-HK' ? 'en' : 'zh-HK';
  const otherPath = RACE_RESULTS_PATHS[otherLocale];
  const firstRaceNo = raceNo == null ? 1 : Number(raceNo);
  const firstUrl = buildUrl(primaryPath, date, raceNo == null ? null : firstRaceNo);
  const firstHtml = await fetchHtml(firstUrl, 'results');
  const firstRace = parseRaceResultsPage(firstHtml, date, raceNo == null ? null : firstRaceNo, primaryDisplayLocale);
  if (!firstRace) return { date: date ? parseDate(date) : null, venue: null, races: [] };

  let otherFirstRace = null;
  try {
    const otherHtml = await fetchHtml(buildUrl(otherPath, date, raceNo == null ? null : firstRaceNo), 'results');
    otherFirstRace = parseRaceResultsPage(otherHtml, date, raceNo == null ? null : firstRaceNo, otherLocale);
  } catch (error) {
    console.warn(`HKJC ${otherLocale} results fetch failed: ${error.message}`);
  }
  const mergedFirstRace = mergeLocalizedResultsRace(firstRace, otherFirstRace, primaryDisplayLocale);

  if (raceNo != null) {
    return { date: mergedFirstRace.date, venue: mergedFirstRace.venue, races: [mergedFirstRace] };
  }

  const routes = getRaceNavigation(firstHtml, primaryPath);
  const races = [mergedFirstRace];
  for (const route of routes) {
    if (route.raceNo === firstRaceNo) continue;
    const routeDate = route.date ? parseDate(route.date.replace(/\//g, '-')) : mergedFirstRace.date;
    if (mergedFirstRace.date && routeDate !== mergedFirstRace.date) continue;
    const url = buildUrl(primaryPath, routeDate, route.raceNo, route.venueCode || mergedFirstRace.venueCode);
    const html = await fetchHtml(url, 'results');
    const race = parseRaceResultsPage(html, routeDate, route.raceNo, primaryDisplayLocale);
    if (!race) throw new Error(`HKJC did not return results for race ${route.raceNo} on ${routeDate || 'the requested date'}.`);
    let otherRace = null;
    try {
      const otherHtml = await fetchHtml(buildUrl(otherPath, routeDate, route.raceNo, route.venueCode || mergedFirstRace.venueCode), 'results');
      otherRace = parseRaceResultsPage(otherHtml, routeDate, route.raceNo, otherLocale);
    } catch (error) {
      console.warn(`HKJC ${otherLocale} results fetch failed for race ${route.raceNo}: ${error.message}`);
    }
    races.push(mergeLocalizedResultsRace(race, otherRace, primaryDisplayLocale));
  }
  return { date: mergedFirstRace.date, venue: mergedFirstRace.venue, races };
}

module.exports = {
  fetchRaceCardMeeting,
  fetchRaceResults,
  parseRaceCardPage,
  parseRaceResultsPage,
  normalizeLocale,
  mergeLocalizedRaceCards,
  mergeLocalizedResultsRace
};
