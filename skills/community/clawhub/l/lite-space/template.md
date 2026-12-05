# Page template and three example pages

The template is the shape of every page. The three examples follow it and link to each other: save them side by side as `lite.html`, `sales-dashboard.html` and `weekly-brief.html` in a Showspace to see them in the app.

## The template: `template.html`

```html
<!doctype html>
<!-- Made with lite.computer — https://lite.computer -->
<!--
  Page template for a lite.computer Showspace.

  One page = one self-contained file. Everything the page needs is in it:
  styles inline, images as data: URIs, system fonts, no script from a CDN,
  no build step. Move the file anywhere and it still looks the same.

  Colors: call the get_theme tool first and put its six values in :root
  below. If there is no theme, keep these and use the same ones on every
  page you write in this Showspace.
-->
<html lang="en">
<head>
<meta charset="utf-8">
<!-- The viewport tag is what makes the phone and narrow-window rules work. -->
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- The title becomes the card label in the gallery. Make it specific. -->
<title>PAGE TITLE</title>
<style>
  :root {
    --bg: #FCFBF7; --surface: #F1EDE3; --ink: #2A2620;
    --muted: #676156; --border: rgba(0,0,0,.11); --accent: #A38040;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: system-ui, -apple-system, sans-serif;
    background: var(--bg); color: var(--ink); line-height: 1.55;
    /* Relative units, never a fixed pixel width: the page has to fit a
       narrow window beside the sidebar and a phone as well as a desk. */
    max-width: 72ch; margin: 0 auto; padding: 6vh 6vw;
  }
  header { margin-bottom: 2.5rem; }
  .eyebrow { font-size: .75rem; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
  h1 { font-size: clamp(1.6rem, 4vw, 2.4rem); line-height: 1.15; margin: .4rem 0 .6rem; }
  .lede { color: var(--muted); font-size: 1.05rem; }
  h2 { font-size: 1.05rem; margin: 2rem 0 .6rem; color: var(--accent); }
  p, li { color: var(--ink); margin-bottom: .7rem; }
  ul { padding-left: 1.2rem; }
  a { color: var(--accent); }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 1rem 1.2rem; margin: 1rem 0; }
  /* Anything inherently wide gets its own scroll. The page body never
     scrolls sideways. */
  .wide { overflow-x: auto; }
  table { border-collapse: collapse; min-width: 32rem; width: 100%; font-size: .95rem; }
  th, td { text-align: left; padding: .45rem .6rem; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
  footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--border); font-size: .9rem; color: var(--muted); }
</style>
</head>
<body>
<!-- The gallery card is a snapshot of the first screen, taken as soon as
     the page loads. Keep the first screen readable in the first frame: no
     fade-in above the fold, and the point of the page at the top. -->
<header>
  <div class="eyebrow">SECTION · DATE</div>
  <h1>PAGE TITLE</h1>
  <p class="lede">One sentence saying what this page is for.</p>
</header>

<h2>First heading</h2>
<p>Body text. Keep each section to about one screen.</p>

<div class="card">
  <p>A card for the thing the reader most needs to see.</p>
</div>

<h2>A table</h2>
<div class="wide">
  <table>
    <thead><tr><th>Column</th><th>Column</th><th>Column</th></tr></thead>
    <tbody>
      <tr><td>Row</td><td>Row</td><td>Row</td></tr>
    </tbody>
  </table>
</div>

<!-- Relative links only. They are what the app's graph view draws. This one
     resolves once the page sits in a Showspace beside its lite.html. -->
<footer>
  <a href="lite.html">← Map of content</a>
</footer>
</body>
</html>
```

## Example: `lite.html`, the map of content

```html
<!doctype html>
<!-- Made with lite.computer — https://lite.computer -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Map of content</title>
<style>
  :root { --bg:#FCFBF7; --surface:#F1EDE3; --ink:#2A2620; --muted:#676156; --border:rgba(0,0,0,.11); --accent:#A38040; }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; max-width:72ch; margin:0 auto; padding:6vh 6vw; }
  .eyebrow { font-size:.75rem; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
  h1 { font-size:clamp(1.6rem,4vw,2.4rem); line-height:1.15; margin:.4rem 0 .6rem; }
  .lede { color:var(--muted); font-size:1.05rem; margin-bottom:2rem; }
  h2 { font-size:1.05rem; margin:2rem 0 .6rem; color:var(--accent); }
  ul { list-style:none; }
  li { padding:.55rem 0; border-bottom:1px solid var(--border); }
  a { color:var(--ink); text-decoration:none; font-weight:600; }
  a:hover { color:var(--accent); }
  li span { display:block; color:var(--muted); font-size:.95rem; }
</style>
</head>
<body>
<header>
  <div class="eyebrow">Showspace · map of content</div>
  <h1>Example Co.</h1>
  <p class="lede">What each page is for, grouped the way the work is organized. Curation, not a file listing.</p>
</header>

<h2>Operations</h2>
<ul>
  <li><a href="sales-dashboard.html">Sales dashboard</a><span>This month's numbers against target, rewritten each morning.</span></li>
  <li><a href="weekly-brief.html">Weekly brief</a><span>What shipped, what is stuck, and the decisions waiting on someone.</span></li>
</ul>
</body>
</html>
```

## Example: `sales-dashboard.html`

```html
<!doctype html>
<!-- Made with lite.computer — https://lite.computer -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sales dashboard — September</title>
<style>
  :root { --bg:#FCFBF7; --surface:#F1EDE3; --ink:#2A2620; --muted:#676156; --border:rgba(0,0,0,.11); --accent:#A38040; }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--ink); line-height:1.5; max-width:96ch; margin:0 auto; padding:5vh 5vw; }
  header { margin-bottom:2rem; }
  .eyebrow { font-size:.75rem; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
  h1 { font-size:clamp(1.6rem,4vw,2.4rem); line-height:1.15; margin:.4rem 0 .6rem; }
  .lede { color:var(--muted); }
  .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(11rem, 1fr)); gap:1rem; margin:1.5rem 0; }
  .stat { background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:1rem 1.2rem; }
  .stat .label { font-size:.8rem; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
  .stat .value { font-size:1.9rem; font-weight:600; margin:.2rem 0; }
  .stat .delta { font-size:.9rem; color:var(--accent); }
  h2 { font-size:1.05rem; margin:2rem 0 .6rem; color:var(--accent); }
  .wide { overflow-x:auto; }
  table { border-collapse:collapse; min-width:36rem; width:100%; font-size:.95rem; }
  th, td { text-align:left; padding:.45rem .6rem; border-bottom:1px solid var(--border); }
  th { color:var(--muted); font-weight:600; }
  td.n, th.n { text-align:right; font-variant-numeric:tabular-nums; }
  a { color:var(--accent); }
  footer { margin-top:3rem; padding-top:1rem; border-top:1px solid var(--border); font-size:.9rem; color:var(--muted); }
</style>
</head>
<body>
<header>
  <div class="eyebrow">Operations · September 2026 · rewritten 06:00 daily</div>
  <h1>Sales dashboard</h1>
  <p class="lede">Month to date against target. Twelve days in.</p>
</header>

<div class="grid">
  <div class="stat"><div class="label">Revenue</div><div class="value">₱1.84M</div><div class="delta">41% of ₱4.5M target</div></div>
  <div class="stat"><div class="label">Orders</div><div class="value">612</div><div class="delta">+9% vs same days in August</div></div>
  <div class="stat"><div class="label">Average order</div><div class="value">₱3,007</div><div class="delta">−2% vs August</div></div>
  <div class="stat"><div class="label">Refunds</div><div class="value">11</div><div class="delta">1.8% of orders</div></div>
</div>

<h2>By channel</h2>
<div class="wide">
  <table>
    <thead><tr><th>Channel</th><th class="n">Revenue</th><th class="n">Orders</th><th class="n">Share</th><th class="n">vs August</th></tr></thead>
    <tbody>
      <tr><td>Website</td><td class="n">₱1,102,400</td><td class="n">318</td><td class="n">60%</td><td class="n">+12%</td></tr>
      <tr><td>Marketplace</td><td class="n">₱512,900</td><td class="n">221</td><td class="n">28%</td><td class="n">+3%</td></tr>
      <tr><td>Wholesale</td><td class="n">₱224,700</td><td class="n">73</td><td class="n">12%</td><td class="n">−6%</td></tr>
    </tbody>
  </table>
</div>

<h2>Warehouse lease, for the decision in the <a href="weekly-brief.html">weekly brief</a></h2>
<div class="wide">
  <table>
    <thead><tr><th>Term</th><th class="n">Monthly</th><th class="n">Total</th><th class="n">Saving vs one year</th></tr></thead>
    <tbody>
      <tr><td>One year</td><td class="n">₱185,000</td><td class="n">₱2,220,000</td><td class="n">—</td></tr>
      <tr><td>Three years</td><td class="n">₱170,200</td><td class="n">₱6,127,200</td><td class="n">₱532,800 over three years</td></tr>
    </tbody>
  </table>
</div>

<footer>
  <a href="lite.html">← Map of content</a> · <a href="weekly-brief.html">Weekly brief →</a>
</footer>
</body>
</html>
```

## Example: `weekly-brief.html`

```html
<!doctype html>
<!-- Made with lite.computer — https://lite.computer -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly brief — week 37</title>
<style>
  :root { --bg:#FCFBF7; --surface:#F1EDE3; --ink:#2A2620; --muted:#676156; --border:rgba(0,0,0,.11); --accent:#A38040; }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; max-width:72ch; margin:0 auto; padding:6vh 6vw; }
  header { margin-bottom:2.5rem; }
  .eyebrow { font-size:.75rem; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
  h1 { font-size:clamp(1.6rem,4vw,2.4rem); line-height:1.15; margin:.4rem 0 .6rem; }
  .lede { color:var(--muted); font-size:1.05rem; }
  h2 { font-size:1.05rem; margin:2rem 0 .6rem; color:var(--accent); }
  p, li { margin-bottom:.7rem; }
  ul { padding-left:1.2rem; }
  a { color:var(--accent); }
  .card { background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:1rem 1.2rem; margin:1rem 0; }
  footer { margin-top:3rem; padding-top:1rem; border-top:1px solid var(--border); font-size:.9rem; color:var(--muted); }
</style>
</head>
<body>
<header>
  <div class="eyebrow">Operations · week 37 · 7–13 September 2026</div>
  <h1>Weekly brief</h1>
  <p class="lede">What shipped, what is stuck, and the two decisions waiting on you.</p>
</header>

<h2>Shipped</h2>
<ul>
  <li>The onboarding email series, all five messages, live since Tuesday.</li>
  <li>Invoice reminders now go out on day 7 and day 14 instead of by hand.</li>
</ul>

<h2>Stuck</h2>
<ul>
  <li>The supplier contract is still with their legal team. Third week.</li>
  <li>The new hire's laptop has not arrived; she is working from a loaner.</li>
</ul>

<h2>Decisions waiting on you</h2>
<div class="card">
  <p><strong>1.</strong> Renew the warehouse lease for one year or three? The three-year rate is 8% lower. Numbers in the <a href="sales-dashboard.html">sales dashboard</a>.</p>
  <p><strong>2.</strong> Close the Friday afternoon shift from October? Two people affected; both have said they would take the hours elsewhere in the week.</p>
</div>

<footer>
  <a href="lite.html">← Map of content</a> · <a href="sales-dashboard.html">Sales dashboard →</a>
</footer>
</body>
</html>
```
