const paths = {
  clock: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
  book: 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
  expand: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  eye: 'M2 12q10-16 20 0-10 16-20 0M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  minus: 'M5 12h14',
  plus: 'M5 12h14M12 5v14',
  rotate: 'M6 8Q2 9 2 12c0 7 20 7 20 0q0-5-11-5m3-3-3 3 3 3',
  home: 'M3 10l9-7 9 7v11h-6v-7H9v7H3z',
  camera: 'M2 7h5l2-3h6l2 3h5v13H2zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  move: 'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3',
  tag: 'M3 3h9l10 10-9 9L3 12zM9 8a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
  panel: 'M3 4h18v16H3zM15 4v16',
  left: 'M15 5l-7 7 7 7',
  right: 'M9 5l7 7-7 7',
  prev: 'M6 5v14M19 5L9 12l10 7z',
  next: 'M18 5v14M5 5l10 7-10 7z',
  restart: 'M4 11a8 8 0 1 1 2 7M4 4v7h7',
  play: 'M6 4l14 8-14 8z',
  pause: 'M6 5h3v14H6zM15 5h3v14h-3z',
}
export const icon = (k) =>
  '<svg viewBox="0 0 24 24" aria-hidden="true" fill="' +
  (['play', 'pause'].includes(k) ? 'currentColor' : 'none') +
  '" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  paths[k] +
  '"/></svg>'
