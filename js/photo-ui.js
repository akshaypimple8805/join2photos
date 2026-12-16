/*!
 * Join2Photos - Client-Side Studio UI Controller
 * Wires global header/theme/lang/nav, procedural high-res Demo Sample Photos,
 * drag-and-drop / file picker / Ctrl+V paste, layout & style controls,
 * Before/After split slider, Photo + Signature cleaner + exact Target KB encoder,
 * and zero-dependency Canvas-to-PDF export.
 */
(function () {
  'use strict';

  var THEME_KEY = 'j2p_theme';

  function $(id) {
    return document.getElementById(id);
  }

  function qs(root, sel) {
    return root ? root.querySelector(sel) : null;
  }

  function qsa(root, sel) {
    return root ? Array.prototype.slice.call(root.querySelectorAll(sel)) : [];
  }

  function formatKB(bytes) {
    var kb = bytes / 1024;
    if (kb >= 1000) {
      return (kb / 1024).toFixed(2) + ' MB (' + Math.round(kb) + ' KB)';
    }
    return kb.toFixed(1) + ' KB';
  }

  function setStatusToast(msg, isError) {
    var box = $('export-status') || $('toast-status');
    if (!box) {
      var resCard = $('result-card');
      if (!resCard) return;
      box = document.createElement('div');
      box.id = 'export-status';
      box.className = 'export-status';
      box.setAttribute('role', 'status');
      box.setAttribute('aria-live', 'polite');
      resCard.appendChild(box);
    }
    box.textContent = msg;
    box.hidden = false;
    box.style.background = isError ? 'var(--danger-soft, #fef2f2)' : '';
    box.style.borderColor = isError ? 'var(--danger, #dc2626)' : '';
    box.style.color = isError ? 'var(--danger, #dc2626)' : '';
    clearTimeout(box._hideTimer);
    box._hideTimer = setTimeout(function () {
      box.hidden = true;
    }, 3400);
  }

  /* ========================================================================
     Global Shell Controls: Theme, Mobile Nav, Start CTA, Language Switcher
     ======================================================================== */
  function initThemeToggle() {
    var html = document.documentElement;
    var btn = $('theme-toggle');
    var saved = '';
    try {
      saved = localStorage.getItem(THEME_KEY) || '';
    } catch (e) {
      saved = '';
    }
    var initial = saved === 'dark' || saved === 'day'
      ? saved
      : (html.getAttribute('data-theme') || 'day');

    function applyTheme(theme) {
      html.setAttribute('data-theme', theme);
      if (btn) {
        var isDark = theme === 'dark';
        btn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
        var sun = qs(btn, '.icon-sun, [data-theme-icon="sun"]');
        var moon = qs(btn, '.icon-moon, [data-theme-icon="moon"]');
        if (sun && moon) {
          sun.style.display = isDark ? 'inline-flex' : 'none';
          moon.style.display = isDark ? 'none' : 'inline-flex';
        } else if (!qs(btn, 'svg')) {
          btn.textContent = isDark ? 'Light' : 'Dark';
        } else {
          // Swap clean inline SVG sun/moon if single svg
          btn.innerHTML = isDark
            ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>'
            : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
        }
      }
      try {
        localStorage.setItem(THEME_KEY, theme);
      } catch (e) {
        // Ignore storage error
      }
    }

    applyTheme(initial);

    if (btn) {
      btn.addEventListener('click', function () {
        var cur = html.getAttribute('data-theme') === 'dark' ? 'dark' : 'day';
        applyTheme(cur === 'dark' ? 'day' : 'dark');
      });
    }
  }

  function initMobileNav() {
    var toggle = $('nav-toggle');
    var nav = $('main-nav');
    if (!toggle || !nav) return;

    function setOpen(open) {
      nav.classList.toggle('is-open', open);
      nav.classList.toggle('open', open);
      nav.setAttribute('data-open', open ? 'true' : 'false');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    toggle.addEventListener('click', function (e) {
      e.stopPropagation();
      var isOpen = nav.classList.contains('is-open') || nav.classList.contains('open');
      setOpen(!isOpen);
    });

    qsa(nav, 'a').forEach(function (link) {
      link.addEventListener('click', function () {
        setOpen(false);
      });
    });

    document.addEventListener('click', function (e) {
      if (!nav.contains(e.target) && e.target !== toggle) {
        setOpen(false);
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        setOpen(false);
      }
    });
  }

  function initLangSwitcher() {
    var sel = $('lang-switcher');
    if (!sel) return;
    sel.addEventListener('change', function () {
      var val = String(sel.value || '').trim();
      if (!val) return;
      var target = '';
      if (val.indexOf('/') === 0 || val.indexOf('http') === 0) {
        target = val;
      } else if (val === 'en') {
        target = '/';
      } else {
        target = '/' + val + '/';
      }
      if (window.location.pathname !== target) {
        window.location.href = target;
      }
    });
  }

  function initNavStartAndSticky() {
    var startBtn = $('nav-start-btn');
    var calc = $('calculator');
    var slotA = $('drop-slot-a');

    if (startBtn && calc) {
      startBtn.addEventListener('click', function (e) {
        var href = startBtn.getAttribute('href') || '';
        if (href.indexOf('#') !== -1) {
          e.preventDefault();
          var targetEl = slotA || calc;
          targetEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
          if (slotA) {
            slotA.classList.add('is-dragover');
            setTimeout(function () {
              slotA.classList.remove('is-dragover');
            }, 950);
            var fileA = $('file-a');
            if (fileA && typeof fileA.focus === 'function') {
              try {
                fileA.focus({ preventScroll: true });
              } catch (err) {
                // Ignore
              }
            }
          }
        }
      });
    }

    var stickyBar = $('mobile-sticky-bar');
    var resultCard = $('result-card');
    if (stickyBar && resultCard) {
      stickyBar.addEventListener('click', function (e) {
        var anchor = e.target.closest('a, button') || stickyBar;
        if (anchor) {
          e.preventDefault();
          resultCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    }

    // Optional copy-email helper on /contact/
    var copyEmailBtn = $('btn-copy-email') || qs(document, '[data-copy-email]');
    if (copyEmailBtn) {
      copyEmailBtn.addEventListener('click', function () {
        var email = copyEmailBtn.getAttribute('data-copy-email') || 'kpimple234+join@gmail.com';
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(email).then(function () {
            if (!copyEmailBtn.dataset.origText) {
              copyEmailBtn.dataset.origText = copyEmailBtn.textContent;
            }
            copyEmailBtn.textContent = 'Copied!';
            setTimeout(function () {
              copyEmailBtn.textContent = copyEmailBtn.dataset.origText;
            }, 2000);
          });
        }
      });
    }
  }

  /* ========================================================================
     Procedural High-Res Demo Sample Photo Painters
     ======================================================================== */
  function makeCanvas(w, h) {
    var c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    return c;
  }

  function paintWarmSunsetScene() {
    var c = makeCanvas(960, 720);
    var ctx = c.getContext('2d');

    // Warm golden-terracotta sky
    var sky = ctx.createLinearGradient(0, 0, 0, 480);
    sky.addColorStop(0, '#2c1e34');
    sky.addColorStop(0.45, '#9a3412');
    sky.addColorStop(0.82, '#ea580c');
    sky.addColorStop(1, '#fde68a');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, 960, 480);

    // Sun glow
    var sun = ctx.createRadialGradient(640, 290, 12, 640, 290, 220);
    sun.addColorStop(0, '#fffbeb');
    sun.addColorStop(0.28, '#fde047');
    sun.addColorStop(0.6, 'rgba(251, 146, 60, 0.38)');
    sun.addColorStop(1, 'rgba(251, 146, 60, 0)');
    ctx.fillStyle = sun;
    ctx.fillRect(360, 50, 560, 440);

    // Distant ridge
    ctx.fillStyle = '#7c2d12';
    ctx.beginPath();
    ctx.moveTo(0, 410);
    ctx.lineTo(180, 290);
    ctx.lineTo(360, 355);
    ctx.lineTo(540, 255);
    ctx.lineTo(740, 335);
    ctx.lineTo(960, 270);
    ctx.lineTo(960, 480);
    ctx.lineTo(0, 480);
    ctx.closePath();
    ctx.fill();

    // Closer ridge
    ctx.fillStyle = '#431407';
    ctx.beginPath();
    ctx.moveTo(0, 455);
    ctx.lineTo(140, 375);
    ctx.lineTo(310, 425);
    ctx.lineTo(480, 345);
    ctx.lineTo(680, 415);
    ctx.lineTo(860, 360);
    ctx.lineTo(960, 400);
    ctx.lineTo(960, 480);
    ctx.lineTo(0, 480);
    ctx.closePath();
    ctx.fill();

    // Calm water reflection
    var water = ctx.createLinearGradient(0, 480, 0, 720);
    water.addColorStop(0, '#f59e0b');
    water.addColorStop(0.35, '#9a3412');
    water.addColorStop(1, '#291510');
    ctx.fillStyle = water;
    ctx.fillRect(0, 480, 960, 240);

    // Sun ripples on lake
    ctx.fillStyle = 'rgba(254, 243, 199, 0.55)';
    for (var i = 0; i < 12; i++) {
      var ry = 492 + i * 16;
      var rw = 180 - i * 10;
      ctx.fillRect(640 - rw / 2 + ((i % 2) * 8 - 4), ry, rw, 4);
    }

    // Subtle pine silhouettes on left shore
    ctx.fillStyle = '#1f0e09';
    for (var t = 0; t < 7; t++) {
      var tx = 38 + t * 34;
      var th = 85 + (t % 3) * 26;
      ctx.beginPath();
      ctx.moveTo(tx, 480);
      ctx.lineTo(tx + 18, 480 - th);
      ctx.lineTo(tx + 36, 480);
      ctx.closePath();
      ctx.fill();
    }

    return c;
  }

  function paintEditorialStudioPortrait() {
    var c = makeCanvas(720, 960);
    var ctx = c.getContext('2d');

    // Warm ivory & terracotta studio arch composition
    var bg = ctx.createLinearGradient(0, 0, 720, 960);
    bg.addColorStop(0, '#fcfaf7');
    bg.addColorStop(1, '#efe4d4');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 720, 960);

    // Architectural arch backdrop
    ctx.fillStyle = '#e7d7c1';
    ctx.beginPath();
    ctx.arc(360, 360, 240, Math.PI, 0, false);
    ctx.lineTo(600, 820);
    ctx.lineTo(120, 820);
    ctx.closePath();
    ctx.fill();

    // Inner terracotta sun circle
    var orb = ctx.createRadialGradient(360, 340, 20, 360, 340, 175);
    orb.addColorStop(0, '#fb923c');
    orb.addColorStop(1, '#c2410c');
    ctx.fillStyle = orb;
    ctx.beginPath();
    ctx.arc(360, 340, 145, 0, Math.PI * 2);
    ctx.fill();

    // Foreground ceramic vase & botanical leaves
    ctx.fillStyle = '#2c251f';
    ctx.beginPath();
    ctx.moveTo(295, 820);
    ctx.quadraticCurveTo(255, 680, 320, 560);
    ctx.lineTo(400, 560);
    ctx.quadraticCurveTo(465, 680, 425, 820);
    ctx.closePath();
    ctx.fill();

    // Leaf stems
    ctx.strokeStyle = '#14532d';
    ctx.lineWidth = 7;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(355, 565);
    ctx.quadraticCurveTo(310, 440, 250, 320);
    ctx.moveTo(365, 565);
    ctx.quadraticCurveTo(410, 420, 465, 290);
    ctx.stroke();

    ctx.fillStyle = '#15803d';
    var leaves = [
      [270, 360, -0.5, 42, 16],
      [245, 315, -0.8, 38, 15],
      [300, 420, -0.3, 44, 16],
      [435, 340, 0.6, 44, 16],
      [468, 290, 0.8, 36, 14],
      [410, 415, 0.4, 46, 17]
    ];
    leaves.forEach(function (lf) {
      ctx.save();
      ctx.translate(lf[0], lf[1]);
      ctx.rotate(lf[2]);
      ctx.beginPath();
      ctx.ellipse(0, 0, lf[3], lf[4], 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    });

    // Pedestal floor line
    ctx.fillStyle = '#d6c6b0';
    ctx.fillRect(0, 820, 720, 140);

    return c;
  }

  function paintBeforeAfterPair(isAfter) {
    var c = makeCanvas(1000, 750);
    var ctx = c.getContext('2d');

    // Room wall
    var wall = ctx.createLinearGradient(0, 0, 0, 540);
    if (isAfter) {
      wall.addColorStop(0, '#fef3c7');
      wall.addColorStop(0.55, '#fde68a');
      wall.addColorStop(1, '#f5d0a9');
    } else {
      wall.addColorStop(0, '#475569');
      wall.addColorStop(0.6, '#64748b');
      wall.addColorStop(1, '#4b5563');
    }
    ctx.fillStyle = wall;
    ctx.fillRect(0, 0, 1000, 540);

    // Floor / Desk surface
    ctx.fillStyle = isAfter ? '#9a3412' : '#334155';
    ctx.fillRect(0, 540, 1000, 210);

    // Framed wall art
    ctx.fillStyle = isAfter ? '#ffffff' : '#94a3b8';
    ctx.fillRect(140, 110, 250, 290);
    ctx.fillStyle = isAfter ? '#ea580c' : '#475569';
    ctx.fillRect(162, 132, 206, 246);
    ctx.fillStyle = isAfter ? '#fde047' : '#64748b';
    ctx.beginPath();
    ctx.arc(265, 240, 58, 0, Math.PI * 2);
    ctx.fill();

    // Window + Sunlight beam in After
    ctx.fillStyle = isAfter ? '#fffbeb' : '#1e293b';
    ctx.fillRect(580, 90, 260, 320);
    ctx.strokeStyle = isAfter ? '#78350f' : '#334155';
    ctx.lineWidth = 10;
    ctx.strokeRect(580, 90, 260, 320);
    ctx.beginPath();
    ctx.moveTo(710, 90);
    ctx.lineTo(710, 410);
    ctx.moveTo(580, 250);
    ctx.lineTo(840, 250);
    ctx.stroke();

    if (isAfter) {
      ctx.fillStyle = 'rgba(254, 240, 138, 0.28)';
      ctx.beginPath();
      ctx.moveTo(580, 90);
      ctx.lineTo(840, 90);
      ctx.lineTo(680, 750);
      ctx.lineTo(290, 750);
      ctx.closePath();
      ctx.fill();
    }

    // Desk lamp + ceramic cup
    ctx.fillStyle = isAfter ? '#c2410c' : '#1e293b';
    ctx.fillRect(435, 445, 76, 95);
    ctx.fillStyle = isAfter ? '#f97316' : '#475569';
    ctx.beginPath();
    ctx.arc(473, 445, 38, Math.PI, 0);
    ctx.fill();

    return c;
  }

  function paintPassportPortraitSample() {
    var c = makeCanvas(600, 760);
    var ctx = c.getContext('2d');

    // Clean light studio passport background
    var bg = ctx.createLinearGradient(0, 0, 0, 760);
    bg.addColorStop(0, '#f8fafc');
    bg.addColorStop(1, '#e2e8f0');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 600, 760);

    // Shoulders & suit
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.moveTo(70, 760);
    ctx.quadraticCurveTo(95, 535, 225, 505);
    ctx.lineTo(375, 505);
    ctx.quadraticCurveTo(505, 535, 530, 760);
    ctx.closePath();
    ctx.fill();

    // Shirt collar
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.moveTo(235, 505);
    ctx.lineTo(300, 630);
    ctx.lineTo(365, 505);
    ctx.closePath();
    ctx.fill();

    // Neck
    ctx.fillStyle = '#d49a73';
    ctx.fillRect(252, 415, 96, 108);

    // Face
    ctx.fillStyle = '#e2ac84';
    ctx.beginPath();
    ctx.ellipse(300, 295, 118, 152, 0, 0, Math.PI * 2);
    ctx.fill();

    // Hair
    ctx.fillStyle = '#1f1a16';
    ctx.beginPath();
    ctx.ellipse(300, 200, 126, 92, 0, Math.PI, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(195, 250, 32, 0, Math.PI * 2);
    ctx.arc(405, 250, 32, 0, Math.PI * 2);
    ctx.fill();

    // Eyes & gentle smile
    ctx.fillStyle = '#1f1a16';
    ctx.beginPath();
    ctx.arc(254, 290, 10, 0, Math.PI * 2);
    ctx.arc(346, 290, 10, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = '#9a5a3a';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.arc(300, 355, 34, 0.2 * Math.PI, 0.8 * Math.PI);
    ctx.stroke();

    return c;
  }

  function paintSignaturePaperSample() {
    var c = makeCanvas(600, 220);
    var ctx = c.getContext('2d');

    // Slightly shadowed off-white gray paper so Paper Whitener shows a real visible cleanup
    var paper = ctx.createLinearGradient(0, 0, 600, 220);
    paper.addColorStop(0, '#dad7cf');
    paper.addColorStop(0.5, '#e7e4dc');
    paper.addColorStop(1, '#d3cfc6');
    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, 600, 220);

    // Subtle paper grain
    ctx.fillStyle = 'rgba(120, 113, 108, 0.08)';
    for (var i = 0; i < 40; i++) {
      ctx.fillRect((i * 73) % 580, (i * 41) % 210, 18, 2);
    }

    // Realistic cursive ink signature stroke
    ctx.strokeStyle = '#172554';
    ctx.lineWidth = 5.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(85, 148);
    ctx.bezierCurveTo(115, 52, 152, 42, 158, 138);
    ctx.bezierCurveTo(162, 165, 196, 86, 220, 114);
    ctx.bezierCurveTo(238, 136, 256, 78, 282, 128);
    ctx.bezierCurveTo(302, 158, 326, 56, 352, 116);
    ctx.bezierCurveTo(372, 155, 405, 92, 438, 124);
    ctx.bezierCurveTo(465, 148, 495, 112, 526, 118);
    ctx.stroke();

    // Underline flourish
    ctx.lineWidth = 3.5;
    ctx.beginPath();
    ctx.moveTo(125, 168);
    ctx.quadraticCurveTo(310, 150, 510, 160);
    ctx.stroke();

    return c;
  }

  /* ========================================================================
     Studio Application State & Controller
     ======================================================================== */
  function initStudio() {
    var calc = $('calculator');
    if (!calc || !window.Join2PhotosEngine) return;

    var Engine = window.Join2PhotosEngine;
    var mode = calc.getAttribute('data-tool-mode') || 'home';

    var state = {
      mode: mode,
      imgA: null,
      imgB: null,
      nameA: '',
      nameB: '',
      isDemoA: true,
      isDemoB: true,
      rotA: 0,
      rotB: 0,
      flipA: false,
      flipB: false,
      layout: mode === 'before-after'
        ? 'ba-side'
        : (mode === 'signature' ? 'sig-vertical' : 'horizontal'),
      sizeMode: mode === 'before-after' ? 'cover-crop' : 'match-auto',
      gap: mode === 'signature' ? 10 : 12,
      padding: null,
      radius: 0,
      bgColor: '#ffffff',
      filterPreset: 'none',
      blendOpacity: 0.55,
      blendMode: 'source-over',
      outputMaxWidth: 0,
      format: 'image/jpeg',
      quality: 0.92,
      maxKB: mode === 'signature' ? 50 : 0,
      labelA: mode === 'before-after' ? 'Before' : '',
      labelB: mode === 'before-after' ? 'After' : '',
      badgePos: mode === 'before-after' ? 'top-corners' : 'none',
      baView: mode === 'before-after' ? 'split' : 'side',
      baSplit: 50,
      baAspect: 'auto',
      sigPreset: mode === 'signature' ? 'ssc-upsc' : 'custom',
      sigWhiten: mode === 'signature',
      pdfPaper: 'a4-portrait',
      pdfMargin: 10,
      nextPasteSlot: 'a'
    };

    var previewCanvas = $('preview-canvas');
    var slotAEl = $('drop-slot-a');
    var slotBEl = $('drop-slot-b');
    var fileAEl = $('file-a');
    var fileBEl = $('file-b');
    var demoNoticeEl = $('demo-notice');

    function readInitialControlValues() {
      var sizeSel = $('size-mode');
      if (sizeSel && sizeSel.tagName === 'SELECT' && sizeSel.value) {
        state.sizeMode = sizeSel.value;
      }
      var gapEl = $('gap-range');
      if (gapEl) state.gap = Number(gapEl.value || state.gap);
      var radEl = $('radius-range');
      if (radEl) state.radius = Number(radEl.value || state.radius);
      var fmtEl = $('export-format');
      if (fmtEl && fmtEl.value) state.format = fmtEl.value;
      var qEl = $('quality-range');
      if (qEl) {
        var qRaw = Number(qEl.value);
        state.quality = Number(qEl.max) <= 1.5 ? qRaw : qRaw / 100;
      }
      var kbEl = $('max-kb-select');
      if (kbEl) state.maxKB = Number(kbEl.value || 0);
      var lblA = $('label-a');
      if (lblA && lblA.value) state.labelA = lblA.value;
      var lblB = $('label-b');
      if (lblB && lblB.value) state.labelB = lblB.value;
      var paperEl = $('pdf-paper');
      if (paperEl && paperEl.value) state.pdfPaper = paperEl.value;
      var marginEl = $('pdf-margin');
      if (marginEl && marginEl.value !== '') state.pdfMargin = Number(marginEl.value);
      var baRange = $('ba-slider-range');
      if (baRange) state.baSplit = Number(baRange.value || 50);
      var baBadge = $('ba-badge-pos');
      if (baBadge && baBadge.value) state.badgePos = baBadge.value;
      var baAspect = $('ba-aspect');
      if (baAspect && baAspect.value) state.baAspect = baAspect.value;
      var sigPre = $('sig-preset');
      if (sigPre && sigPre.value) state.sigPreset = sigPre.value;
      var sigW = $('sig-whiten');
      if (sigW) {
        state.sigWhiten = sigW.type === 'checkbox'
          ? sigW.checked
          : sigW.getAttribute('aria-pressed') === 'true';
      }
      var targetKb = $('target-kb');
      if (targetKb) {
        if (targetKb.value === 'custom') {
          var customKb = $('custom-kb-input');
          state.maxKB = customKb ? Math.max(0, Number(customKb.value || 0)) : 50;
        } else {
          state.maxKB = Math.max(0, Number(targetKb.value || 0));
        }
      }
    }

    function updateSlotUI(which) {
      var isA = which === 'a';
      var el = isA ? slotAEl : slotBEl;
      var img = isA ? state.imgA : state.imgB;
      var name = isA ? state.nameA : state.nameB;
      var isDemo = isA ? state.isDemoA : state.isDemoB;
      if (!el) return;

      el.classList.toggle('has-image', Boolean(img));

      var thumb = $(isA ? 'thumb-a' : 'thumb-b') || qs(el, '.slot-thumb, [data-slot-thumb]');
      if (thumb) {
        if (img) {
          if (img instanceof HTMLCanvasElement) {
            try {
              thumb.src = img.toDataURL('image/jpeg', 0.72);
            } catch (e) {
              // Ignore
            }
          } else if (img.src) {
            thumb.src = img.src;
          }
          thumb.hidden = false;
        } else {
          thumb.hidden = true;
          thumb.removeAttribute('src');
        }
      }

      var meta = $(isA ? 'meta-a' : 'meta-b') || qs(el, '.slot-meta, [data-slot-meta]');
      if (meta) {
        if (img) {
          var w = img.naturalWidth || img.width || 0;
          var h = img.naturalHeight || img.height || 0;
          meta.textContent = (isDemo ? 'Sample' : (name || 'Image')) + ' (' + w + ' x ' + h + ')';
        } else {
          meta.textContent = '';
        }
      }
    }

    function updateDemoNotice() {
      if (!demoNoticeEl) return;
      var show = Boolean(state.imgA && state.imgB && (state.isDemoA || state.isDemoB));
      demoNoticeEl.hidden = !show;
    }

    function loadDemoImages() {
      if (mode === 'before-after') {
        state.imgA = paintBeforeAfterPair(false);
        state.imgB = paintBeforeAfterPair(true);
        state.nameA = 'Before Sample';
        state.nameB = 'After Sample';
      } else if (mode === 'signature') {
        state.imgA = paintPassportPortraitSample();
        state.imgB = paintSignaturePaperSample();
        state.nameA = 'Photo Sample';
        state.nameB = 'Signature Sample';
      } else {
        state.imgA = paintWarmSunsetScene();
        state.imgB = paintEditorialStudioPortrait();
        state.nameA = 'Sunset Sample';
        state.nameB = 'Studio Sample';
      }
      state.isDemoA = true;
      state.isDemoB = true;
      state.rotA = 0;
      state.rotB = 0;
      state.flipA = false;
      state.flipB = false;
      state.nextPasteSlot = 'a';
      updateSlotUI('a');
      updateSlotUI('b');
      updateDemoNotice();
    }

    function getActiveBadgePos() {
      if (mode === 'before-after') {
        return state.badgePos === 'clean' ? 'none' : state.badgePos;
      }
      if (state.labelA.trim() || state.labelB.trim()) {
        return 'bottom-bar';
      }
      return 'none';
    }

    function getActiveLayout() {
      if (mode === 'before-after') {
        if (state.baView === 'stack') return 'ba-stack';
        return 'ba-side';
      }
      return state.layout;
    }

    function updateRangeReadouts() {
      var gapVal = $('gap-val');
      if (gapVal) gapVal.textContent = state.gap + ' px';
      var padVal = $('padding-val');
      if (padVal) padVal.textContent = (state.padding != null ? state.padding : Math.round(state.gap * 0.75)) + ' px';
      var radVal = $('radius-val');
      if (radVal) radVal.textContent = state.radius + ' px';
      var qVal = $('quality-val');
      if (qVal) qVal.textContent = Math.round(state.quality * 100) + '%';
      var mixVal = $('blend-mix-val');
      if (mixVal) mixVal.textContent = Math.round(state.blendOpacity * 100) + '%';
      var blendWrap = $('blend-controls-wrap');
      if (blendWrap) blendWrap.hidden = getActiveLayout() !== 'blend';

      var baHandle = $('ba-slider-handle');
      var showSplitHandle = mode === 'before-after' && state.baView === 'split' && Boolean(state.imgA && state.imgB);
      if (baHandle) {
        baHandle.hidden = !showSplitHandle;
        baHandle.style.left = state.baSplit + '%';
        baHandle.setAttribute('aria-valuenow', String(state.baSplit));
      }
      var baRangeWrap = $('ba-range-wrap');
      if (baRangeWrap) {
        baRangeWrap.hidden = !showSplitHandle;
      }
      var baToggleBtn = $('ba-view-toggle');
      if (baToggleBtn && baToggleBtn.tagName === 'BUTTON') {
        var inSplit = state.baView === 'split';
        baToggleBtn.setAttribute('aria-pressed', inSplit ? 'true' : 'false');
        baToggleBtn.textContent = inSplit
          ? 'Preview: Interactive Split (Click for Combined View)'
          : 'Preview: Combined Export (Click for Split Slider)';
      }
      var stageEl = previewCanvas ? previewCanvas.closest('.preview-stage, .canvas-stage') : null;
      if (stageEl) {
        stageEl.classList.toggle('is-transparent', state.bgColor === 'transparent' && mode !== 'pdf');
      }
    }

    var sizeEstimateTimer = null;

    function refreshSizeEstimate() {
      clearTimeout(sizeEstimateTimer);
      if (!previewCanvas || (!state.imgA && !state.imgB)) {
        var estEl = $('output-size-est');
        if (estEl) estEl.textContent = '0 KB';
        var badge = $('verified-kb-badge');
        if (badge) badge.hidden = true;
        return;
      }

      sizeEstimateTimer = setTimeout(function () {
        var fmt = state.format === 'application/pdf' ? 'image/jpeg' : (state.format || 'image/jpeg');
        var limit = state.maxKB > 0 ? state.maxKB : 0;
        Engine.encodeToTargetKB(previewCanvas, fmt, limit, state.quality).then(function (res) {
          var estEl = $('output-size-est');
          if (estEl) {
            estEl.textContent = formatKB(res.sizeBytes);
          }
          var badge = $('verified-kb-badge');
          if (badge) {
            badge.hidden = false;
            if (limit > 0) {
              badge.classList.toggle('is-warn', !res.hitTarget);
              badge.textContent = res.sizeKB.toFixed(1) + ' KB / ' + limit + ' KB limit';
            } else {
              badge.classList.remove('is-warn');
              badge.textContent = res.sizeKB.toFixed(1) + ' KB';
            }
          }
          var mobileDims = $('mobile-dims-val');
          if (mobileDims) {
            mobileDims.textContent = previewCanvas.width + ' x ' + previewCanvas.height + ' px';
          }
          var stickyBar = $('mobile-sticky-bar');
          var mobileSub = stickyBar ? qs(stickyBar, '[data-mobile-size], .mobile-sticky-sub') : null;
          if (mobileSub) {
            mobileSub.textContent = formatKB(res.sizeBytes) + ' | Local Preview Ready';
          }
        }).catch(function () {
          // Ignore transient encoding failure
        });
      }, 150);
    }

    function render() {
      updateRangeReadouts();
      if (!previewCanvas) return;

      if (!state.imgA && !state.imgB) {
        previewCanvas.width = 800;
        previewCanvas.height = 460;
        var ctx = previewCanvas.getContext('2d');
        if (ctx) {
          ctx.fillStyle = '#f4efe6';
          ctx.fillRect(0, 0, 800, 460);
          ctx.strokeStyle = '#d6c8b6';
          ctx.lineWidth = 3;
          ctx.setLineDash([10, 8]);
          ctx.strokeRect(24, 24, 752, 412);
          ctx.setLineDash([]);
          ctx.fillStyle = '#5e564e';
          ctx.font = '700 22px system-ui, -apple-system, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('Upload or paste 2 photos to preview', 400, 230);
        }
        var dimsEmpty = $('output-dims');
        if (dimsEmpty) dimsEmpty.textContent = '0 x 0 px';
        var mobileDimsEmpty = $('mobile-dims-val');
        if (mobileDimsEmpty) mobileDimsEmpty.textContent = '0 x 0 px';
        refreshSizeEstimate();
        return;
      }

      var isSplit = mode === 'before-after' && state.baView === 'split';
      var plan = Engine.renderComposition(previewCanvas, state.imgA, state.imgB, {
        layout: getActiveLayout(),
        sizeMode: state.sizeMode,
        rotA: state.rotA,
        rotB: state.rotB,
        flipA: state.flipA,
        flipB: state.flipB,
        gap: state.gap,
        padding: state.padding,
        radius: state.radius,
        bgColor: state.bgColor,
        filterPreset: state.filterPreset,
        blendOpacity: state.blendOpacity,
        blendMode: state.blendMode,
        outputMaxWidth: state.outputMaxWidth,
        badgePos: getActiveBadgePos(),
        labelA: state.labelA,
        labelB: state.labelB,
        baAspect: state.baAspect,
        sigPreset: state.sigPreset,
        sigWhiten: state.sigWhiten,
        splitMode: isSplit,
        splitPercent: state.baSplit
      });

      var dimsEl = $('output-dims');
      if (dimsEl) {
        dimsEl.textContent = plan.width + ' x ' + plan.height + ' px';
      }
      var mobileDims = $('mobile-dims-val');
      if (mobileDims) {
        mobileDims.textContent = plan.width + ' x ' + plan.height + ' px';
      }

      refreshSizeEstimate();
    }

    function loadFileIntoSlot(file, which) {
      if (!file || (file.type && file.type.indexOf('image/') !== 0)) {
        setStatusToast('Please select a valid image file (JPG, PNG, or WebP).', true);
        return;
      }
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        URL.revokeObjectURL(url);
        if (which === 'a') {
          state.imgA = img;
          state.nameA = file.name || 'Photo 1';
          state.isDemoA = false;
          state.rotA = 0;
          state.flipA = false;
          state.nextPasteSlot = 'b';
        } else {
          state.imgB = img;
          state.nameB = file.name || 'Photo 2';
          state.isDemoB = false;
          state.rotB = 0;
          state.flipB = false;
          state.nextPasteSlot = 'a';
        }
        updateSlotUI(which);
        updateDemoNotice();
        render();
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        setStatusToast('Could not decode this image in your browser.', true);
      };
      img.src = url;
    }

    function bindDropSlot(slotEl, fileEl, which) {
      if (fileEl) {
        fileEl.addEventListener('change', function () {
          if (fileEl.files && fileEl.files.length > 0) {
            if (which === 'a' && fileEl.files.length >= 2) {
              loadFileIntoSlot(fileEl.files[0], 'a');
              loadFileIntoSlot(fileEl.files[1], 'b');
            } else {
              loadFileIntoSlot(fileEl.files[0], which);
            }
          }
        });
      }

      if (!slotEl) return;

      slotEl.addEventListener('click', function (e) {
        if (!fileEl) return;
        if (e.target === fileEl || e.target.closest('button, input, select, label')) return;
        fileEl.click();
      });

      slotEl.addEventListener('dragover', function (e) {
        e.preventDefault();
        slotEl.classList.add('is-dragover', 'drag-over');
      });

      slotEl.addEventListener('dragleave', function (e) {
        if (!slotEl.contains(e.relatedTarget)) {
          slotEl.classList.remove('is-dragover', 'drag-over');
        }
      });

      slotEl.addEventListener('drop', function (e) {
        e.preventDefault();
        slotEl.classList.remove('is-dragover', 'drag-over');
        var files = e.dataTransfer && e.dataTransfer.files;
        if (!files || !files.length) return;
        if (files.length >= 2) {
          loadFileIntoSlot(files[0], 'a');
          loadFileIntoSlot(files[1], 'b');
        } else {
          loadFileIntoSlot(files[0], which);
        }
      });
    }

    // Clipboard Ctrl+V image paste
    document.addEventListener('paste', function (e) {
      var items = e.clipboardData && e.clipboardData.items;
      if (!items) return;
      for (var i = 0; i < items.length; i++) {
        if (items[i].type && items[i].type.indexOf('image/') === 0) {
          var blob = items[i].getAsFile();
          if (blob) {
            var targetSlot = 'a';
            if (state.isDemoA || !state.imgA) {
              targetSlot = 'a';
            } else if (state.isDemoB || !state.imgB) {
              targetSlot = 'b';
            } else {
              targetSlot = state.nextPasteSlot;
            }
            loadFileIntoSlot(blob, targetSlot);
            e.preventDefault();
            break;
          }
        }
      }
    });

    // Slot & Utility Buttons
    bindDropSlot(slotAEl, fileAEl, 'a');
    bindDropSlot(slotBEl, fileBEl, 'b');

    var btnSwap = $('btn-swap-photos');
    if (btnSwap) {
      btnSwap.addEventListener('click', function () {
        var tmpImg = state.imgA; state.imgA = state.imgB; state.imgB = tmpImg;
        var tmpName = state.nameA; state.nameA = state.nameB; state.nameB = tmpName;
        var tmpDemo = state.isDemoA; state.isDemoA = state.isDemoB; state.isDemoB = tmpDemo;
        var tmpRot = state.rotA; state.rotA = state.rotB; state.rotB = tmpRot;
        var tmpFlip = state.flipA; state.flipA = state.flipB; state.flipB = tmpFlip;
        updateSlotUI('a');
        updateSlotUI('b');
        render();
      });
    }

    var btnRotA = $('btn-rot-a');
    if (btnRotA) {
      btnRotA.addEventListener('click', function () {
        state.rotA = (state.rotA + 90) % 360;
        render();
      });
    }
    var btnFlipA = $('btn-flip-a');
    if (btnFlipA) {
      btnFlipA.addEventListener('click', function () {
        state.flipA = !state.flipA;
        render();
      });
    }
    var btnRotB = $('btn-rot-b');
    if (btnRotB) {
      btnRotB.addEventListener('click', function () {
        state.rotB = (state.rotB + 90) % 360;
        render();
      });
    }
    var btnFlipB = $('btn-flip-b');
    if (btnFlipB) {
      btnFlipB.addEventListener('click', function () {
        state.flipB = !state.flipB;
        render();
      });
    }

    var btnDemo = $('btn-load-demo');
    if (btnDemo) {
      btnDemo.addEventListener('click', function () {
        loadDemoImages();
        render();
      });
    }

    var btnClear = $('btn-clear-photos');
    if (btnClear) {
      btnClear.addEventListener('click', function () {
        state.imgA = null;
        state.imgB = null;
        state.nameA = '';
        state.nameB = '';
        state.isDemoA = false;
        state.isDemoB = false;
        state.rotA = 0;
        state.rotB = 0;
        state.flipA = false;
        state.flipB = false;
        state.nextPasteSlot = 'a';
        if (fileAEl) fileAEl.value = '';
        if (fileBEl) fileBEl.value = '';
        updateSlotUI('a');
        updateSlotUI('b');
        updateDemoNotice();
        render();
      });
    }

    // Pill group helper
    function bindPillGroup(containerId, attrNames, onSelect) {
      var container = $(containerId);
      if (!container) return;
      container.addEventListener('click', function (e) {
        var btn = e.target.closest('button, [role="radio"], [role="button"]');
        if (!btn || !container.contains(btn)) return;
        var val = '';
        for (var i = 0; i < attrNames.length; i++) {
          if (btn.hasAttribute(attrNames[i])) {
            val = btn.getAttribute(attrNames[i]);
            break;
          }
        }
        if (!val) return;
        qsa(container, 'button, [role="radio"], [role="button"]').forEach(function (b) {
          var active = b === btn;
          b.classList.toggle('active', active);
          b.classList.toggle('is-active', active);
          b.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        onSelect(val, btn);
        render();
      });
    }

    bindPillGroup('layout-pills', ['data-layout', 'data-value'], function (val) {
      state.layout = val;
      if ($('layout-pills')) {
        $('layout-pills').setAttribute('data-layout', val);
      }
      if (mode === 'before-after') {
        state.baView = val === 'ba-stack' || val === 'vertical' ? 'stack' : 'side';
      }
    });

    bindPillGroup('bg-color-pills', ['data-color', 'data-bg', 'data-value'], function (val) {
      state.bgColor = val;
    });

    bindPillGroup('photo-filter-pills', ['data-filter', 'data-value'], function (val) {
      state.filterPreset = val;
    });

    var customColorEl = $('bg-custom-color');
    if (customColorEl) {
      customColorEl.addEventListener('input', function () {
        state.bgColor = customColorEl.value || '#ffffff';
        var bgGroup = $('bg-color-pills');
        if (bgGroup) {
          qsa(bgGroup, 'button').forEach(function (b) {
            b.classList.remove('active');
            b.setAttribute('aria-pressed', 'false');
          });
        }
        render();
      });
    }

    var padEl = $('padding-range');
    if (padEl) {
      padEl.addEventListener('input', function () {
        state.padding = Number(padEl.value || 0);
        render();
      });
    }

    var blendMixEl = $('blend-mix-range');
    if (blendMixEl) {
      blendMixEl.addEventListener('input', function () {
        state.blendOpacity = Math.max(0.05, Math.min(1, Number(blendMixEl.value || 55) / 100));
        render();
      });
    }

    var blendModeEl = $('blend-mode-select');
    if (blendModeEl) {
      blendModeEl.addEventListener('change', function () {
        state.blendMode = blendModeEl.value || 'source-over';
        render();
      });
    }

    var maxWidthEl = $('output-max-width');
    if (maxWidthEl) {
      maxWidthEl.addEventListener('change', function () {
        state.outputMaxWidth = Math.max(0, Number(maxWidthEl.value || 0));
        render();
      });
    }

    function syncFormatUI(fmtVal) {
      state.format = fmtVal;
      var qEl = $('quality-range');
      if (qEl) {
        qEl.disabled = state.format === 'image/png';
      }
      var fmtSelect = $('export-format');
      if (fmtSelect && fmtSelect.value !== fmtVal) {
        for (var i = 0; i < fmtSelect.options.length; i++) {
          if (fmtSelect.options[i].value === fmtVal) {
            fmtSelect.value = fmtVal;
            break;
          }
        }
      }
      var quickGroup = $('quick-format-pills');
      if (quickGroup) {
        qsa(quickGroup, 'button').forEach(function (b) {
          var hit = (b.getAttribute('data-format') || b.getAttribute('data-value')) === fmtVal;
          b.classList.toggle('active', hit);
          b.setAttribute('aria-pressed', hit ? 'true' : 'false');
        });
      }
      var dlBtn = $('btn-download');
      if (dlBtn) {
        if (!dlBtn.dataset.origLabel) dlBtn.dataset.origLabel = dlBtn.textContent;
        dlBtn.textContent = fmtVal === 'application/pdf' ? 'Download Combined PDF' : dlBtn.dataset.origLabel;
      }
      refreshSizeEstimate();
    }

    bindPillGroup('quick-format-pills', ['data-format', 'data-value'], function (val) {
      syncFormatUI(val);
    });

    var sizeModeEl = $('size-mode');
    if (sizeModeEl) {
      if (sizeModeEl.tagName === 'SELECT') {
        sizeModeEl.addEventListener('change', function () {
          state.sizeMode = sizeModeEl.value;
          render();
        });
      } else {
        bindPillGroup('size-mode', ['data-size-mode', 'data-value'], function (val) {
          state.sizeMode = val;
        });
      }
    }

    var gapEl = $('gap-range');
    if (gapEl) {
      gapEl.addEventListener('input', function () {
        state.gap = Number(gapEl.value || 0);
        render();
      });
    }

    var radEl = $('radius-range');
    if (radEl) {
      radEl.addEventListener('input', function () {
        state.radius = Number(radEl.value || 0);
        render();
      });
    }

    var fmtEl = $('export-format');
    if (fmtEl) {
      fmtEl.addEventListener('change', function () {
        syncFormatUI(fmtEl.value);
      });
    }

    var qualityEl = $('quality-range');
    if (qualityEl) {
      qualityEl.addEventListener('input', function () {
        var raw = Number(qualityEl.value);
        state.quality = Number(qualityEl.max) <= 1.5 ? raw : raw / 100;
        updateRangeReadouts();
        refreshSizeEstimate();
      });
    }

    var maxKbEl = $('max-kb-select');
    if (maxKbEl) {
      maxKbEl.addEventListener('change', function () {
        state.maxKB = Math.max(0, Number(maxKbEl.value || 0));
        refreshSizeEstimate();
      });
    }

    var labelAEl = $('label-a');
    if (labelAEl) {
      labelAEl.addEventListener('input', function () {
        state.labelA = labelAEl.value;
        render();
      });
    }
    var labelBEl = $('label-b');
    if (labelBEl) {
      labelBEl.addEventListener('input', function () {
        state.labelB = labelBEl.value;
        render();
      });
    }

    // PDF Mode Controls
    function syncLayoutPillUI(targetVal) {
      var group = $('layout-pills');
      if (!group) return;
      group.setAttribute('data-layout', targetVal);
      qsa(group, 'button, [role="radio"], [role="button"]').forEach(function (b) {
        var bVal = b.getAttribute('data-layout') || b.getAttribute('data-value') || '';
        var isMatch = bVal === targetVal;
        b.classList.toggle('active', isMatch);
        b.classList.toggle('is-active', isMatch);
        b.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
    }

    var pdfPaperEl = $('pdf-paper');
    if (pdfPaperEl) {
      pdfPaperEl.addEventListener('change', function () {
        state.pdfPaper = pdfPaperEl.value;
        if (state.pdfPaper === 'id-actual') {
          state.layout = 'id-card';
          syncLayoutPillUI('id-card');
          render();
        }
      });
    }
    var pdfMarginEl = $('pdf-margin');
    if (pdfMarginEl) {
      pdfMarginEl.addEventListener('change', function () {
        state.pdfMargin = Number(pdfMarginEl.value || 0);
      });
    }

    // Before / After Mode Controls
    var baSliderEl = $('ba-slider-range');
    if (baSliderEl) {
      baSliderEl.addEventListener('input', function () {
        state.baSplit = Number(baSliderEl.value || 50);
        if (state.baView !== 'split') {
          state.baView = 'split';
        }
        render();
      });
    }

    // Pointer scrubbing directly on preview canvas / split handle
    var baWrap = qs(calc, '.ba-slider-wrap') || (previewCanvas ? previewCanvas.parentElement : null);
    if (mode === 'before-after' && baWrap) {
      var draggingSplit = false;
      var updateSplitFromPointer = function (clientX) {
        if (state.baView !== 'split') return;
        var rect = (previewCanvas || baWrap).getBoundingClientRect();
        if (!rect.width) return;
        var pct = Math.max(2, Math.min(98, ((clientX - rect.left) / rect.width) * 100));
        state.baSplit = Math.round(pct);
        if (baSliderEl) baSliderEl.value = String(state.baSplit);
        render();
      };
      baWrap.addEventListener('pointerdown', function (e) {
        if (state.baView !== 'split') return;
        e.preventDefault();
        draggingSplit = true;
        document.body.classList.add('is-dragging-split');
        updateSplitFromPointer(e.clientX);
      });
      window.addEventListener('pointermove', function (e) {
        if (draggingSplit) updateSplitFromPointer(e.clientX);
      });
      var stopSplitDrag = function () {
        if (!draggingSplit) return;
        draggingSplit = false;
        document.body.classList.remove('is-dragging-split');
      };
      window.addEventListener('pointerup', stopSplitDrag);
      window.addEventListener('pointercancel', stopSplitDrag);
    }

    var baViewEl = $('ba-view-toggle');
    if (baViewEl) {
      if (baViewEl.tagName === 'SELECT') {
        baViewEl.addEventListener('change', function () {
          state.baView = baViewEl.value;
          render();
        });
      } else if (baViewEl.tagName === 'BUTTON') {
        baViewEl.addEventListener('click', function () {
          if (state.baView === 'split') {
            state.baView = state.layout === 'ba-stack' ? 'stack' : 'side';
          } else {
            state.baView = 'split';
          }
          render();
        });
      } else {
        bindPillGroup('ba-view-toggle', ['data-view', 'data-ba-view', 'data-value'], function (val) {
          state.baView = val;
        });
      }
    }

    var baBadgeEl = $('ba-badge-pos');
    if (baBadgeEl) {
      baBadgeEl.addEventListener('change', function () {
        state.badgePos = baBadgeEl.value;
        render();
      });
    }

    var baAspectEl = $('ba-aspect');
    if (baAspectEl) {
      baAspectEl.addEventListener('change', function () {
        state.baAspect = baAspectEl.value;
        render();
      });
    }

    // Photo + Signature Mode Controls
    var sigPresetEl = $('sig-preset');
    if (sigPresetEl) {
      sigPresetEl.addEventListener('change', function () {
        state.sigPreset = sigPresetEl.value;
        render();
      });
    }

    var sigWhitenEl = $('sig-whiten');
    if (sigWhitenEl) {
      if (sigWhitenEl.type === 'checkbox') {
        sigWhitenEl.addEventListener('change', function () {
          state.sigWhiten = sigWhitenEl.checked;
          render();
        });
      } else {
        sigWhitenEl.addEventListener('click', function () {
          state.sigWhiten = !state.sigWhiten;
          sigWhitenEl.setAttribute('aria-pressed', state.sigWhiten ? 'true' : 'false');
          sigWhitenEl.classList.toggle('active', state.sigWhiten);
          render();
        });
      }
    }

    var targetKbEl = $('target-kb');
    var customKbEl = $('custom-kb-input');
    var customKbWrap = $('custom-kb-wrap');
    function syncTargetKB() {
      if (!targetKbEl) return;
      if (targetKbEl.value === 'custom') {
        if (customKbWrap) customKbWrap.hidden = false;
        if (customKbEl) {
          customKbEl.hidden = false;
          customKbEl.disabled = false;
          state.maxKB = Math.max(0, Number(customKbEl.value || 50));
        }
      } else {
        if (customKbWrap) customKbWrap.hidden = true;
        if (customKbEl) {
          customKbEl.hidden = true;
        }
        state.maxKB = Math.max(0, Number(targetKbEl.value || 0));
      }
      var dlBtn = $('btn-download');
      if (dlBtn) {
        if (!dlBtn.dataset.origLabel) dlBtn.dataset.origLabel = dlBtn.textContent;
        dlBtn.textContent = fmtVal === 'application/pdf' ? 'Download Combined PDF' : dlBtn.dataset.origLabel;
      }
      refreshSizeEstimate();
    }
    if (targetKbEl) {
      targetKbEl.addEventListener('change', syncTargetKB);
    }
    if (customKbEl) {
      customKbEl.addEventListener('input', function () {
        if (targetKbEl && targetKbEl.value !== 'custom') {
          targetKbEl.value = 'custom';
        }
        state.maxKB = Math.max(0, Number(customKbEl.value || 0));
        refreshSizeEstimate();
      });
    }

    function exportPdfDownload() {
      if (!state.imgA && !state.imgB) {
        setStatusToast('Please add at least one photo before exporting PDF.', true);
        return;
      }
      var pdfCanvas = makeCanvas(previewCanvas.width, previewCanvas.height);
      var pCtx = pdfCanvas.getContext('2d');
      pCtx.fillStyle = state.bgColor && state.bgColor !== 'transparent' ? state.bgColor : '#ffffff';
      pCtx.fillRect(0, 0, pdfCanvas.width, pdfCanvas.height);
      pCtx.drawImage(previewCanvas, 0, 0);

      pdfCanvas.toBlob(function (jpegBlob) {
        if (!jpegBlob) {
          setStatusToast('Failed to encode PDF image stream.', true);
          return;
        }
        jpegBlob.arrayBuffer().then(function (buf) {
          var pdfBlob = Engine.buildPdfBlob(new Uint8Array(buf), pdfCanvas.width, pdfCanvas.height, {
            paper: state.pdfPaper,
            marginMm: state.pdfMargin
          });
          var url = URL.createObjectURL(pdfBlob);
          var a = document.createElement('a');
          a.href = url;
          a.download = 'join2photos-' + (mode === 'pdf' ? state.pdfPaper : mode) + '.pdf';
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(function () {
            URL.revokeObjectURL(url);
          }, 1500);
          setStatusToast('PDF downloaded (' + formatKB(pdfBlob.size) + ').', false);
        });
      }, 'image/jpeg', state.quality || 0.92);
    }

    // Download Combined Image (or 1-Click PDF when PDF selected)
    var btnDownload = $('btn-download');
    if (btnDownload) {
      btnDownload.addEventListener('click', function () {
        if (!state.imgA && !state.imgB) {
          setStatusToast('Please add at least one photo before downloading.', true);
          return;
        }
        if (state.format === 'application/pdf') {
          exportPdfDownload();
          return;
        }
        var fmt = state.format || 'image/jpeg';
        var ext = fmt === 'image/png' ? 'png' : (fmt === 'image/webp' ? 'webp' : 'jpg');
        Engine.encodeToTargetKB(previewCanvas, fmt, state.maxKB, state.quality).then(function (res) {
          var url = URL.createObjectURL(res.blob);
          var a = document.createElement('a');
          a.href = url;
          a.download = 'join2photos-' + mode + '.' + ext;
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(function () {
            URL.revokeObjectURL(url);
          }, 1500);
          setStatusToast('Downloaded ' + res.width + ' x ' + res.height + ' px (' + formatKB(res.sizeBytes) + ').', false);
        }).catch(function () {
          setStatusToast('Could not encode image in this browser.', true);
        });
      });
    }

    // Copy to Clipboard (PNG)
    var btnCopy = $('btn-copy');
    if (btnCopy) {
      btnCopy.addEventListener('click', function () {
        if (!state.imgA && !state.imgB) {
          setStatusToast('Please add photos first.', true);
          return;
        }
        if (!navigator.clipboard || typeof navigator.clipboard.write !== 'function' || typeof ClipboardItem === 'undefined') {
          setStatusToast('Clipboard image copy is not supported in this browser. Please use Download instead.', true);
          return;
        }
        previewCanvas.toBlob(function (blob) {
          if (!blob) {
            setStatusToast('Unable to copy image. Please use Download instead.', true);
            return;
          }
          navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]).then(function () {
            if (!btnCopy.dataset.origText) {
              btnCopy.dataset.origText = btnCopy.textContent;
            }
            btnCopy.textContent = 'Copied!';
            setStatusToast('Combined photo copied to clipboard.', false);
            setTimeout(function () {
              btnCopy.textContent = btnCopy.dataset.origText;
            }, 2200);
          }).catch(function () {
            setStatusToast('Clipboard access was blocked by browser permissions. Please use Download instead.', true);
          });
        }, 'image/png');
      });
    }

    // Download PDF
    var btnPdf = $('btn-download-pdf');
    if (btnPdf) {
      btnPdf.addEventListener('click', exportPdfDownload);
    }

    // Startup sequence
    readInitialControlValues();
    loadDemoImages();
    render();
  }

  function boot() {
    initThemeToggle();
    initMobileNav();
    initLangSwitcher();
    initNavStartAndSticky();
    initStudio();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
