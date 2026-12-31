// Layout checks must not initialize a real widget or record a visit.
if (process.argv[2] === '--preview') {
  if (process.argv.length !== 3) throw Error('Use --preview alone')
  console.log('<button type="button" disabled data-local-preview>Open form · Local preview</button>')
} else {
  const [url, title, mode = 'popup', ...extra] = process.argv.slice(2)
  const id = /^https:\/\/formpine\.com\/f\/([0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})\/?(?:[?#].*)?$/i.exec(url)?.[1]
  if (!id || !title?.trim() || !['popup','inline'].includes(mode) || extra.length) throw Error('Supply a public FormPine share URL, descriptive title and optional popup or inline mode')
  const label = title.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
  const fallback = '<a href="https://formpine.com/f/'+id+'" target="_blank" rel="noopener noreferrer">'+label+'</a>'
  if (mode === 'popup') {
    console.log('<div data-formpine-mode="popup" data-formpine-id="'+id+'" data-formpine-title="'+label+'">'+fallback+'</div>')
    console.log('<script defer src="https://formpine.com/embed/v1.js"></script>')
  } else {
    console.log('<iframe src="https://formpine.com/embed/'+id+'" title="'+label+'" width="100%" height="800" loading="lazy" style="border:0"></iframe>')
    console.log(fallback)
  }
}
