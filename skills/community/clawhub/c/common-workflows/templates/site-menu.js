// The site's fixed menu: the button that opens it on a narrow screen, the
// categories that drop down from a top bar, and the section being read,
// marked at the side as the page scrolls. Every page can be reached without
// this file; it only makes the menu easier to use.
(function () {
  'use strict';

  var root = document.documentElement;
  var bar = document.querySelector('.site-bar');
  var toggle = document.querySelector('.menu-toggle');
  var menu = document.getElementById('site-menu');
  if (!bar || !toggle || !menu) return;

  var narrow = window.matchMedia('(max-width: 47.99em)');
  var isTop = document.body.classList.contains('menu-top');

  function isOpen() {
    return toggle.getAttribute('aria-expanded') === 'true';
  }

  function setOpen(open, returnFocus) {
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    root.classList.toggle('menu-open', open);
    if (!open && returnFocus) toggle.focus({ preventScroll: true });
  }

  // Categories that drop down from the top bar on a wide screen.
  function dropdowns() {
    if (!isTop || narrow.matches) return [];
    return Array.prototype.slice.call(menu.querySelectorAll('.menu-group details'));
  }

  function closeDropdowns(except, returnFocus) {
    dropdowns().forEach(function (item) {
      if (item === except || !item.open) return;
      item.open = false;
      if (returnFocus) item.querySelector('summary').focus({ preventScroll: true });
    });
  }

  toggle.addEventListener('click', function () {
    var open = !isOpen();
    setOpen(open);
    // In the narrow menu the current page's category is shown open.
    var current = menu.querySelector('.menu-current-group > details');
    if (open && current) current.open = true;
  });

  menu.addEventListener('toggle', function (event) {
    if (event.target.open) closeDropdowns(event.target, false);
  }, true);

  menu.addEventListener('click', function (event) {
    if (!event.target.closest('a')) return;
    if (narrow.matches && isOpen()) setOpen(false, true);
    closeDropdowns(null, false);
  });

  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape') return;
    if (narrow.matches && isOpen()) {
      setOpen(false, true);
      return;
    }
    var active = document.activeElement;
    var inside = dropdowns().filter(function (item) {
      return item.open && item.contains(active);
    });
    closeDropdowns(null, inside.length > 0);
  });

  document.addEventListener('click', function (event) {
    if (narrow.matches && isOpen() && !bar.contains(event.target)) setOpen(false, true);
    dropdowns().forEach(function (item) {
      if (item.open && !item.contains(event.target)) item.open = false;
    });
  });

  function onWidthChange() {
    if (!narrow.matches) setOpen(false, false);
  }
  if (narrow.addEventListener) narrow.addEventListener('change', onWidthChange);
  else if (narrow.addListener) narrow.addListener(onWidthChange);

  // The section being read, marked under the current page's entry.
  var sectionLinks = Array.prototype.slice.call(menu.querySelectorAll('.menu-sections a[href^="#"]'));
  if (!sectionLinks.length) return;
  var headings = sectionLinks.map(function (link) {
    return document.getElementById(decodeURIComponent(link.getAttribute('href').slice(1)));
  });
  var pending = false;

  function markSection() {
    pending = false;
    var line = bar.getBoundingClientRect().bottom;
    if (!narrow.matches && !isTop) line = 0;
    line += window.innerHeight * 0.25;
    var current = -1;
    headings.forEach(function (heading, index) {
      if (heading && heading.getBoundingClientRect().top <= line) current = index;
    });
    sectionLinks.forEach(function (link, index) {
      if (index === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }

  window.addEventListener('scroll', function () {
    if (pending) return;
    pending = true;
    window.requestAnimationFrame(markSection);
  }, { passive: true });
  window.addEventListener('resize', markSection);
  markSection();
}());
