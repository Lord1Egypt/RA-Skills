const [url, title, ...extra] = process.argv.slice(2)
const id = /^https:\/\/formpine\.com\/f\/([0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})\/?(?:[?#].*)?$/i.exec(url)?.[1]
if (!id || !title?.trim() || extra.length) throw Error('Supply a public FormPine share URL and a descriptive title')
const label = title.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
console.log('<iframe src="https://formpine.com/embed/'+id+'" title="'+label+'" width="100%" height="800" loading="lazy" style="border:0"></iframe>')
console.log('<a href="https://formpine.com/f/'+id+'">Open the form in a new page</a>')
