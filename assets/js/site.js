/* ProCripiq shared site JS — nav/mobile menu, scroll reveal, word drift,
   manifesto word-by-word highlight, hero-logo replay. */
(function () {
  'use strict';
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ------------------------------------------------ mobile menu */
  var burger = document.querySelector('.nav-burger');
  var menu = document.querySelector('.mobile-menu');
  if (burger && menu) {
    burger.addEventListener('click', function () {
      var open = menu.classList.toggle('open');
      burger.classList.toggle('open', open);
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      document.body.style.overflow = open ? 'hidden' : '';
    });
    menu.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () {
        menu.classList.remove('open');
        burger.classList.remove('open');
        document.body.style.overflow = '';
      });
    });
  }

  /* ------------------------------------------------ scroll reveal */
  var revealEls = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduced) {
    var ro = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('visible'); ro.unobserve(e.target); }
      });
    }, { threshold: 0.12 });
    revealEls.forEach(function (el) { ro.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add('visible'); });
  }

  /* ------------------------------------------------ horizontal word drift */
  var driftEls = document.querySelectorAll('[data-drift]');
  if (driftEls.length && !reduced) {
    var ticking = false;
    function drift() {
      var vh = window.innerHeight;
      driftEls.forEach(function (el) {
        var r = el.getBoundingClientRect();
        if (r.bottom < -200 || r.top > vh + 200) return;
        var dir = el.getAttribute('data-drift') === 'left' ? -1 : 1;
        var p = (r.top + r.height / 2 - vh / 2) / vh; // -0.5..0.5 around centre
        el.style.transform = 'translate3d(' + (p * dir * 12).toFixed(2) + 'vw,0,0)';
      });
      ticking = false;
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { requestAnimationFrame(drift); ticking = true; }
    }, { passive: true });
    drift();
  }

  /* ------------------------------------------------ chapter object float */
  var objEls = document.querySelectorAll('[data-float]');
  if (objEls.length && !reduced) {
    var ot = false;
    function floaty() {
      var vh = window.innerHeight;
      objEls.forEach(function (el) {
        var r = el.parentElement.getBoundingClientRect();
        if (r.bottom < -200 || r.top > vh + 200) return;
        var p = (r.top + r.height / 2 - vh / 2) / vh;
        el.style.transform = 'translateY(' + (-52 - p * 8).toFixed(2) + '%)';
      });
      ot = false;
    }
    window.addEventListener('scroll', function () {
      if (!ot) { requestAnimationFrame(floaty); ot = true; }
    }, { passive: true });
  }

  /* ------------------------------------------------ manifesto highlight */
  var man = document.querySelector('.manifesto p');
  if (man) {
    var words = man.textContent.trim().split(/\s+/);
    var accents = man.getAttribute('data-accent-words');
    var accentSet = {};
    (accents ? accents.split(',') : []).forEach(function (w) { accentSet[w.toLowerCase()] = true; });
    man.innerHTML = words.map(function (w) {
      var clean = w.replace(/[^a-zA-Z]/g, '').toLowerCase();
      return '<span class="w' + (accentSet[clean] ? ' accent' : '') + '">' + w + '</span>';
    }).join(' ');
    var spans = man.querySelectorAll('.w');
    if (!reduced) {
      var mt = false;
      var lit = 0;
      function litWords() {
        var vh = window.innerHeight;
        var r = man.getBoundingClientRect();
        // progress: 0 when the block enters at the bottom, 1 when its top
        // reaches ~55% viewport height
        var p = (vh * 0.85 - r.top) / (vh * 0.55);
        p = Math.max(0, Math.min(1, p));
        var target = Math.round(p * spans.length);
        if (target > lit) {
          for (; lit < target; lit++) spans[lit].classList.add('on');
        }
        mt = false;
      }
      window.addEventListener('scroll', function () {
        if (!mt) { requestAnimationFrame(litWords); mt = true; }
      }, { passive: true });
      litWords();
    } else {
      spans.forEach(function (s) { s.classList.add('on'); });
    }
  }

  /* ------------------------------------------------ hero-logo replay */
  document.querySelectorAll('img.hero-logo').forEach(function (logo) {
    if (reduced) { logo.setAttribute('src', 'logo-static.svg'); return; }
    var cooling = false;
    function replay() {
      if (cooling) return;
      cooling = true;
      var src = logo.getAttribute('src').split('?')[0];
      logo.setAttribute('src', src + '?r=' + Date.now());
      setTimeout(function () { cooling = false; }, 5400);
    }
    logo.addEventListener('click', replay);
    if ('IntersectionObserver' in window) {
      var wasVisible = true;
      new IntersectionObserver(function (entries) {
        var vis = entries[0].isIntersecting;
        if (vis && !wasVisible) replay();
        wasVisible = vis;
      }, { threshold: 0.6 }).observe(logo);
    }
  });
})();
