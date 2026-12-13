#!/usr/bin/env python3
"""Static site generator for Join2Photos (join2photos.maharashtraboardsolutions.net).

Generates:
- /index.html (Full Join 2 Photos Studio + ~2,300w Semantic EAVE Guide + 10 PAA FAQs)
- /<lang>/index.html via --render-locales for valid lang/*.json files (72-language rollout)
- 3 dedicated English split tool pages:
  - /combine-2-photos-to-pdf/
  - /before-and-after-photo-maker/
  - /photo-and-signature-joiner/
- 5 English legal pages (/about/, /contact/, /privacy-policy/, /disclaimer/, /terms/)
- Root infra (CNAME, ads.txt, robots.txt, llms.txt, sw.js with auto CACHE_NAME hash, sitemap.xml)
"""

import argparse
import hashlib
import html as html_lib
import json
import os
import re
import sys

ROOT = r"d:\vehicle speed test blogger\join2photos.maharashtraboardsolutions.net"
BASE = "https://join2photos.maharashtraboardsolutions.net"
CONTACT_EMAIL = "marathijosh143@gmail.com"
GSC_META = "oMStCj0zk7dWoqtt4HiTJuTRxqi1zZ3og45bGlebfhA"
LAST_UPDATED = "December 13, 2026"
LAST_UPDATED_ISO = "2026-12-13"

TEMPLATE_DIR = r"d:\vehicle speed test blogger\templates"
if TEMPLATE_DIR not in sys.path:
    sys.path.insert(0, TEMPLATE_DIR)

from translate_template import LANGUAGES  # noqa: E402

assert len(LANGUAGES) == 72, f"Expected 72 languages, found {len(LANGUAGES)}"

BRAND_SVG = (
    '<svg class="brand-mark" viewBox="0 0 32 32" width="30" height="30" fill="none" aria-hidden="true">'
    '<rect width="32" height="32" rx="8" fill="#c2410c"/>'
    '<rect x="5" y="7" width="12" height="15" rx="2.5" fill="#fcfaf7" stroke="#f4efe6" stroke-width="1"/>'
    '<circle cx="9.2" cy="11.2" r="1.4" fill="#fb923c"/>'
    '<path d="M6.5 19.5l3-3.2 2.4 2.2 2-1.8 1.6 2.8H6.5z" fill="#c2410c"/>'
    '<rect x="14.5" y="10" width="12.5" height="15" rx="2.5" fill="#ffffff" stroke="#9a3412" stroke-width="1.2"/>'
    '<circle cx="22.8" cy="14" r="1.3" fill="#c2410c"/>'
    '<path d="M16 22.5l3.2-3.4 2.6 2.4 2.2-2.6 1.5 3.6H16z" fill="#1f1a16"/>'
    "</svg>"
)

SLOT_ICON_SVG = (
    '<span class="slot-icon" aria-hidden="true">'
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="3" y="3" width="18" height="18" rx="3"/>'
    '<circle cx="8.5" cy="8.5" r="1.5"/>'
    '<path d="M21 15l-5-5L5 21"/>'
    "</svg></span>"
)


def compute_asset_version():
    h = hashlib.sha256()
    for rel in ("styles.css", "js/canvas-engine.js", "js/photo-ui.js"):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()[:8]


ASSET_VER = compute_asset_version()

SITE_SCRIPTS = (
    f'  <script src="/js/canvas-engine.js?v={ASSET_VER}" defer></script>\n'
    f'  <script src="/js/photo-ui.js?v={ASSET_VER}" defer></script>\n'
    '  <script>if ("serviceWorker" in navigator) { window.addEventListener("load", function () { navigator.serviceWorker.register("/sw.js").catch(function () { }); }); }</script>'
)


def write_file(rel_path, content):
    full = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def sanity_check_text(obj, context="", is_html=False):
    if isinstance(obj, dict):
        for k, v in obj.items():
            sanity_check_text(v, f"{context}.{k}", is_html)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            sanity_check_text(v, f"{context}[{i}]", is_html)
    elif isinstance(obj, str):
        if "\u2014" in obj:
            raise ValueError(f"Forbidden em-dash in {context}")
        text_only = re.sub(r"<!--[\s\S]*?-->", " ", obj) if is_html else obj
        if is_html:
            text_only = re.sub(r"<[^>]+>", " ", text_only)
        if "--" in text_only:
            raise ValueError(f"Forbidden double-hyphen in {context}")
        if "Direct Answer:" in obj:
            raise ValueError(f"Forbidden boilerplate 'Direct Answer:' in {context}")


def load_en():
    en_path = os.path.join(ROOT, "lang", "en.json")
    with open(en_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    sanity_check_text(data, "en.json")
    return data


def hreflang_block():
    lines = []
    for code, href, _, _ in LANGUAGES:
        u = f"{BASE}/" if code == "en" else f"{BASE}/{code}/"
        lines.append(f'  <link rel="alternate" hreflang="{href}" href="{u}">')
    lines.append(f'  <link rel="alternate" hreflang="x-default" href="{BASE}/">')
    return "\n".join(lines)


def lang_options_html(selected_code="en"):
    opts = []
    for code, _, native, _ in LANGUAGES:
        sel = " selected" if code == selected_code else ""
        opts.append(f'<option value="{code}"{sel}>{html_lib.escape(native)}</option>')
    return "".join(opts)


def head_icons_html():
    return (
        '  <link rel="icon" type="image/svg+xml" href="/favicon.svg">\n'
        '  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">\n'
        '  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">\n'
        '  <link rel="shortcut icon" href="/favicon.ico">\n'
        '  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n'
        '  <link rel="manifest" href="/site.webmanifest">\n'
        f'  <link rel="stylesheet" href="/styles.css?v={ASSET_VER}">'
    )


def header_html(active="home", selected_lang="en", t=None, is_home=False):
    home_href = "/" if selected_lang == "en" else f"/{selected_lang}/"
    guide_href = "#join-guide" if is_home else "/#join-guide"
    start_href = "#calculator" if active in ("home", "pdf", "ba", "sig") else "/#calculator"
    cls = lambda k: ' class="active" aria-current="page"' if active == k else ""
    return f"""  <header id="site-header" class="site-header">
    <div class="container header-inner">
      <a href="{home_href}" class="brand" aria-label="{html_lib.escape(t['brand_name'])} Home">
        {BRAND_SVG}
        <span class="brand-name">{html_lib.escape(t['brand_name'])}</span>
      </a>
      <nav id="main-nav" aria-label="Primary navigation">
        <a href="{home_href}"{cls('home')}>{html_lib.escape(t['nav_home'])}</a>
        <a href="/combine-2-photos-to-pdf/"{cls('pdf')}>{html_lib.escape(t['nav_pdf'])}</a>
        <a href="/before-and-after-photo-maker/"{cls('ba')}>{html_lib.escape(t['nav_ba'])}</a>
        <a href="/photo-and-signature-joiner/"{cls('sig')}>{html_lib.escape(t['nav_sig'])}</a>
        <a href="{guide_href}">{html_lib.escape(t['nav_guide'])}</a>
        <a href="/contact/"{cls('contact')}>{html_lib.escape(t['nav_contact'])}</a>
      </nav>
      <div class="header-controls">
        <a id="nav-start-btn" href="{start_href}" aria-label="Jump to photo tool">{html_lib.escape(t['start_cta'])}</a>
        <select id="lang-switcher" aria-label="Choose language">
          {lang_options_html(selected_lang)}
        </select>
        <button id="theme-toggle" type="button" aria-label="Switch to Dark Mode" aria-pressed="false" title="Switch to Dark Mode">
          <svg id="icon-sun" class="icon-sun" data-theme-icon="sun" style="display:none" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41"/></svg>
          <svg id="icon-moon" class="icon-moon" data-theme-icon="moon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        </button>
        <button id="nav-toggle" type="button" aria-label="Toggle navigation menu" aria-expanded="false" aria-controls="main-nav">Menu</button>
      </div>
    </div>
  </header>"""


def micro_nav_html(active="home", selected_lang="en", t=None):
    home_href = "/" if selected_lang == "en" else f"/{selected_lang}/"
    items = [
        ("home", home_href, t["pill_home"]),
        ("pdf", "/combine-2-photos-to-pdf/", t["pill_pdf"]),
        ("ba", "/before-and-after-photo-maker/", t["pill_ba"]),
        ("sig", "/photo-and-signature-joiner/", t["pill_sig"]),
    ]
    lines = ['    <nav class="micro-nav" aria-label="Photo joining tools">']
    for key, href, label in items:
        if key == active:
            lines.append(f'      <a href="{href}" class="micro-pill active" aria-current="page">{html_lib.escape(label)}</a>')
        else:
            lines.append(f'      <a href="{href}" class="micro-pill">{html_lib.escape(label)}</a>')
    lines.append("    </nav>")
    return "\n".join(lines)


def footer_html(t):
    return f"""  <footer id="site-footer" class="site-footer">
    <div class="container footer-inner">
      <p>&copy; 2026 {html_lib.escape(t['brand_name'])} | Developed by <a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener"><strong>Akshay Pimple</strong></a> &bull; {html_lib.escape(t['footer_note'])}</p>
      <div class="footer-links">
        <a href="/about/">About Us</a>
        <a href="/contact/">Contact Us</a>
        <a href="/privacy-policy/">Privacy Policy</a>
        <a href="/disclaimer/">Disclaimer</a>
        <a href="/terms/">Terms &amp; Conditions</a>
      </div>
    </div>
  </footer>"""


def slots_block_html(t, label_a_val="", label_b_val="", show_labels=True, slot_a_title=None, slot_b_title=None):
    sa_title = slot_a_title or t["slot_a_title"]
    sb_title = slot_b_title or t["slot_b_title"]
    lbl_a_input = (
        f'<input id="label-a" class="slot-label-input" type="text" value="{html_lib.escape(label_a_val)}" '
        f'placeholder="{html_lib.escape(t["ph_label_a"])}" aria-label="{html_lib.escape(t["lbl_label_a"])}">'
        if show_labels
        else ""
    )
    lbl_b_input = (
        f'<input id="label-b" class="slot-label-input" type="text" value="{html_lib.escape(label_b_val)}" '
        f'placeholder="{html_lib.escape(t["ph_label_b"])}" aria-label="{html_lib.escape(t["lbl_label_b"])}">'
        if show_labels
        else ""
    )
    return f"""        <div class="slots-grid">
          <div class="slot-wrap">
            <label id="drop-slot-a" class="drop-slot" for="file-a">
              <input id="file-a" type="file" accept="image/*" aria-label="{html_lib.escape(sa_title)}">
              {SLOT_ICON_SVG}
              <img id="thumb-a" class="slot-thumb" hidden alt="Photo 1 thumbnail">
              <span class="slot-title">{html_lib.escape(sa_title)}</span>
              <span class="slot-hint">{html_lib.escape(t['slot_a_hint'])}</span>
              <span id="meta-a" class="slot-meta" hidden></span>
            </label>
            <div class="slot-actions">
              <button id="btn-rot-a" class="slot-action-btn" type="button" title="Rotate Photo 1 90 degrees">{html_lib.escape(t['btn_rotate'])}</button>
              <button id="btn-flip-a" class="slot-action-btn" type="button" title="Flip Photo 1 horizontally">{html_lib.escape(t['btn_flip'])}</button>
              {lbl_a_input}
            </div>
          </div>
          <div class="slot-wrap">
            <label id="drop-slot-b" class="drop-slot" for="file-b">
              <input id="file-b" type="file" accept="image/*" aria-label="{html_lib.escape(sb_title)}">
              {SLOT_ICON_SVG}
              <img id="thumb-b" class="slot-thumb" hidden alt="Photo 2 thumbnail">
              <span class="slot-title">{html_lib.escape(sb_title)}</span>
              <span class="slot-hint">{html_lib.escape(t['slot_b_hint'])}</span>
              <span id="meta-b" class="slot-meta" hidden></span>
            </label>
            <div class="slot-actions">
              <button id="btn-rot-b" class="slot-action-btn" type="button" title="Rotate Photo 2 90 degrees">{html_lib.escape(t['btn_rotate'])}</button>
              <button id="btn-flip-b" class="slot-action-btn" type="button" title="Flip Photo 2 horizontally">{html_lib.escape(t['btn_flip'])}</button>
              {lbl_b_input}
            </div>
          </div>
        </div>

        <div class="utility-bar">
          <button id="btn-load-demo" class="btn-ghost" type="button">{html_lib.escape(t['btn_load_demo'])}</button>
          <button id="btn-swap-photos" class="btn-ghost" type="button">{html_lib.escape(t['btn_swap_photos'])}</button>
          <button id="btn-clear-photos" class="btn-ghost" type="button">{html_lib.escape(t['btn_clear_photos'])}</button>
        </div>"""


def home_workbench_html(t):
    return f"""    <section id="calculator" data-tool-mode="home" aria-label="Join 2 Photos Workbench">
      <div class="hero-strip">
        <h1>{html_lib.escape(t['h1'])}</h1>
        <p class="hero-subtitle">{html_lib.escape(t['subtitle'])}</p>
      </div>

      <div class="studio-grid">
        <div class="controls-panel">
          <div class="panel-title-row">
            <h2 class="panel-title">{html_lib.escape(t['input_title'])}</h2>
            <span class="privacy-badge">{html_lib.escape(t['privacy_badge'])}</span>
          </div>

{slots_block_html(t, show_labels=False)}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">{html_lib.escape(t['lbl_layout'])}</span>
              <div id="layout-pills" class="pill-group" role="group" aria-label="{html_lib.escape(t['lbl_layout'])}">
                <button type="button" class="pill-btn active" data-layout="horizontal" aria-pressed="true">{html_lib.escape(t['layout_horiz'])}</button>
                <button type="button" class="pill-btn" data-layout="vertical" aria-pressed="false">{html_lib.escape(t['layout_vert'])}</button>
                <button type="button" class="pill-btn" data-layout="square-frame" aria-pressed="false">{html_lib.escape(t['layout_square'])}</button>
                <button type="button" class="pill-btn" data-layout="blend" aria-pressed="false">{html_lib.escape(t['layout_blend'])}</button>
                <button type="button" class="pill-btn" data-layout="id-card" aria-pressed="false">{html_lib.escape(t['layout_id'])}</button>
              </div>
            </div>

            <div id="blend-controls-wrap" class="controls-2col" hidden>
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="blend-mix-range">{html_lib.escape(t['lbl_blend_opacity'])}</label>
                  <span id="blend-mix-val" class="range-val">55%</span>
                </div>
                <input id="blend-mix-range" class="studio-range" type="range" min="10" max="100" step="1" value="55">
              </div>
              <div class="control-block">
                <label class="control-label" for="blend-mode-select">{html_lib.escape(t['lbl_blend_mode'])}</label>
                <select id="blend-mode-select" class="studio-select">
                  <option value="source-over" selected>{html_lib.escape(t['opt_blend_normal'])}</option>
                  <option value="screen">{html_lib.escape(t['opt_blend_screen'])}</option>
                  <option value="multiply">{html_lib.escape(t['opt_blend_multiply'])}</option>
                  <option value="overlay">{html_lib.escape(t['opt_blend_overlay'])}</option>
                </select>
              </div>
            </div>

            <details id="more-options-drawer" class="more-options-drawer">
              <summary class="more-options-summary">{html_lib.escape(t['more_options_title'])}</summary>
              <div class="more-options-body">
                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="size-mode">{html_lib.escape(t['lbl_size_mode'])}</label>
                    <select id="size-mode" class="studio-select">
                      <option value="match-auto" selected>{html_lib.escape(t['opt_match_auto'])}</option>
                      <option value="original">{html_lib.escape(t['opt_original'])}</option>
                      <option value="cover-crop">{html_lib.escape(t['opt_cover_crop'])}</option>
                    </select>
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="output-max-width">{html_lib.escape(t['lbl_max_width'])}</label>
                    <select id="output-max-width" class="studio-select">
                      <option value="0" selected>{html_lib.escape(t['opt_width_native'])}</option>
                      <option value="1920">1920 px (Full HD)</option>
                      <option value="1200">1200 px (Blog / Social)</option>
                      <option value="1080">1080 px (Instagram / WhatsApp)</option>
                      <option value="800">800 px (Lightweight Web)</option>
                    </select>
                  </div>
                </div>

                <div class="control-block">
                  <span class="control-label">{html_lib.escape(t['lbl_filter'])}</span>
                  <div id="photo-filter-pills" class="pill-group" role="group" aria-label="{html_lib.escape(t['lbl_filter'])}">
                    <button type="button" class="pill-btn active" data-filter="none" aria-pressed="true">{html_lib.escape(t['filter_none'])}</button>
                    <button type="button" class="pill-btn" data-filter="bright" aria-pressed="false">{html_lib.escape(t['filter_bright'])}</button>
                    <button type="button" class="pill-btn" data-filter="bw" aria-pressed="false">{html_lib.escape(t['filter_bw'])}</button>
                    <button type="button" class="pill-btn" data-filter="warm" aria-pressed="false">{html_lib.escape(t['filter_warm'])}</button>
                    <button type="button" class="pill-btn" data-filter="contrast" aria-pressed="false">{html_lib.escape(t['filter_contrast'])}</button>
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="gap-range">{html_lib.escape(t['lbl_gap'])}</label>
                      <span id="gap-val" class="range-val">12px</span>
                    </div>
                    <input id="gap-range" class="studio-range" type="range" min="0" max="60" step="2" value="12">
                  </div>
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="padding-range">{html_lib.escape(t['lbl_padding'])}</label>
                      <span id="padding-val" class="range-val">9 px</span>
                    </div>
                    <input id="padding-range" class="studio-range" type="range" min="0" max="60" step="2" value="9">
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="radius-range">{html_lib.escape(t['lbl_radius'])}</label>
                      <span id="radius-val" class="range-val">0px</span>
                    </div>
                    <input id="radius-range" class="studio-range" type="range" min="0" max="60" step="2" value="0">
                  </div>
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="quality-range">{html_lib.escape(t['lbl_quality'])}</label>
                      <span id="quality-val" class="range-val">92%</span>
                    </div>
                    <input id="quality-range" class="studio-range" type="range" min="15" max="100" step="1" value="92">
                  </div>
                </div>

                <div class="control-block">
                  <span class="control-label">{html_lib.escape(t['lbl_bg_color'])}</span>
                  <div class="quick-format-row">
                    <div id="bg-color-pills" class="pill-group" role="group" aria-label="{html_lib.escape(t['lbl_bg_color'])}">
                      <button type="button" class="pill-btn active" data-bg="#ffffff" aria-pressed="true"><span class="color-swatch" style="background:#ffffff"></span>{html_lib.escape(t['bg_white'])}</button>
                      <button type="button" class="pill-btn" data-bg="#111111" aria-pressed="false"><span class="color-swatch" style="background:#111111"></span>{html_lib.escape(t['bg_dark'])}</button>
                      <button type="button" class="pill-btn" data-bg="transparent" aria-pressed="false"><span class="color-swatch color-swatch--transparent"></span>{html_lib.escape(t['bg_transparent'])}</button>
                      <button type="button" class="pill-btn" data-bg="#fcfaf7" aria-pressed="false"><span class="color-swatch" style="background:#fcfaf7"></span>{html_lib.escape(t['bg_ivory'])}</button>
                    </div>
                    <label class="custom-color-label" for="bg-custom-color">
                      <input id="bg-custom-color" type="color" value="#ffffff" aria-label="{html_lib.escape(t['lbl_custom_color'])}">
                      <span>{html_lib.escape(t['lbl_custom_color'])}</span>
                    </label>
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="label-a">{html_lib.escape(t['lbl_label_a'])}</label>
                    <input id="label-a" class="studio-input" type="text" value="" placeholder="{html_lib.escape(t['ph_label_a'])}">
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="label-b">{html_lib.escape(t['lbl_label_b'])}</label>
                    <input id="label-b" class="studio-input" type="text" value="" placeholder="{html_lib.escape(t['ph_label_b'])}">
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="export-format">{html_lib.escape(t['lbl_format'])}</label>
                    <select id="export-format" class="studio-select">
                      <option value="image/jpeg" selected>{html_lib.escape(t['opt_jpg'])}</option>
                      <option value="image/png">{html_lib.escape(t['opt_png'])}</option>
                      <option value="image/webp">{html_lib.escape(t['opt_webp'])}</option>
                      <option value="application/pdf">{html_lib.escape(t['opt_pdf'])}</option>
                    </select>
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="max-kb-select">{html_lib.escape(t['lbl_max_kb'])}</label>
                    <select id="max-kb-select" class="studio-select">
                      <option value="0" selected>{html_lib.escape(t['opt_no_limit'])}</option>
                      <option value="20">{html_lib.escape(t['opt_20kb'])}</option>
                      <option value="50">{html_lib.escape(t['opt_50kb'])}</option>
                      <option value="100">{html_lib.escape(t['opt_100kb'])}</option>
                      <option value="200">{html_lib.escape(t['opt_200kb'])}</option>
                      <option value="500">{html_lib.escape(t['opt_500kb'])}</option>
                    </select>
                  </div>
                </div>
              </div>
            </details>
          </div>
        </div>

        <div id="result-card">
          <div class="result-header">
            <h2 class="panel-title">{html_lib.escape(t['res_title'])}</h2>
            <div class="result-meta">
              <span id="output-dims" class="meta-pill">2030 x 978 px</span>
              <span id="output-size-est" class="meta-pill">~115 KB</span>
            </div>
          </div>
          <div id="demo-notice">{html_lib.escape(t['demo_notice'])}</div>
          <div class="preview-stage">
            <canvas id="preview-canvas" width="960" height="540" aria-label="Live combined photo preview"></canvas>
          </div>
          <div class="quick-format-row">
            <div id="quick-format-pills" class="quick-format-pills" role="group" aria-label="{html_lib.escape(t['lbl_format'])}">
              <button type="button" class="pill-btn active" data-format="image/jpeg" aria-pressed="true">JPG</button>
              <button type="button" class="pill-btn" data-format="image/png" aria-pressed="false">PNG</button>
              <button type="button" class="pill-btn" data-format="image/webp" aria-pressed="false">WebP</button>
              <button type="button" class="pill-btn" data-format="application/pdf" aria-pressed="false">PDF</button>
            </div>
          </div>
          <div class="export-actions">
            <button id="btn-download" type="button">{html_lib.escape(t['btn_download'])}</button>
            <button id="btn-copy" type="button">{html_lib.escape(t['btn_copy'])}</button>
          </div>
          <div id="export-status" class="export-status toast" hidden role="status">{html_lib.escape(t['toast_copied'])}</div>
        </div>
      </div>
    </section>

    <section id="quick-howto" class="helpful-tool-card" aria-label="{html_lib.escape(t['quick_howto_h2'])}">
      <h2>{html_lib.escape(t['quick_howto_h2'])}</h2>
      <ol class="helpful-steps">
        <li><strong>1.</strong> {html_lib.escape(t['quick_howto_step1'])}</li>
        <li><strong>2.</strong> {html_lib.escape(t['quick_howto_step2'])}</li>
        <li><strong>3.</strong> {html_lib.escape(t['quick_howto_step3'])}</li>
      </ol>
      <p class="helpful-tool-note">{html_lib.escape(t['quick_howto_note'])}</p>
    </section>"""


def home_editorial_and_faqs_html(t):
    faq_blocks = []
    for i in range(1, 11):
        open_attr = " open" if i <= 2 else ""
        faq_blocks.append(
            f'        <details class="faq-item"{open_attr}>\n'
            f'          <summary>{html_lib.escape(t[f"q{i}"])}</summary>\n'
            f'          <p>{html_lib.escape(t[f"a{i}"])}</p>\n'
            f"        </details>"
        )
    faqs_html = "\n".join(faq_blocks)

    return f"""    <section class="trust-strip" aria-label="Privacy and quality highlights">
      <div class="trust-item">
        <strong>{html_lib.escape(t['trust_1_t'])}</strong>
        <p>{html_lib.escape(t['trust_1_p'])}</p>
      </div>
      <div class="trust-item">
        <strong>{html_lib.escape(t['trust_2_t'])}</strong>
        <p>{html_lib.escape(t['trust_2_p'])}</p>
      </div>
      <div class="trust-item">
        <strong>{html_lib.escape(t['trust_3_t'])}</strong>
        <p>{html_lib.escape(t['trust_3_p'])}</p>
      </div>
    </section>

    <section aria-label="Dedicated photo joining tools">
      <h2>{html_lib.escape(t['related_h2'])}</h2>
      <div class="related-tools-grid">
        <a class="tool-card" href="/combine-2-photos-to-pdf/">
          <span class="tool-card-title">{html_lib.escape(t['card_pdf_title'])}</span>
          <span class="tool-card-desc">{html_lib.escape(t['card_pdf_desc'])}</span>
          <span class="tool-card-cta">{html_lib.escape(t['card_cta'])} &rarr;</span>
        </a>
        <a class="tool-card" href="/before-and-after-photo-maker/">
          <span class="tool-card-title">{html_lib.escape(t['card_ba_title'])}</span>
          <span class="tool-card-desc">{html_lib.escape(t['card_ba_desc'])}</span>
          <span class="tool-card-cta">{html_lib.escape(t['card_cta'])} &rarr;</span>
        </a>
        <a class="tool-card" href="/photo-and-signature-joiner/">
          <span class="tool-card-title">{html_lib.escape(t['card_sig_title'])}</span>
          <span class="tool-card-desc">{html_lib.escape(t['card_sig_desc'])}</span>
          <span class="tool-card-cta">{html_lib.escape(t['card_cta'])} &rarr;</span>
        </a>
      </div>
    </section>

    <nav class="toc-card" aria-label="Table of contents">
      <h2 class="toc-title">{html_lib.escape(t['toc_title'])}</h2>
      <ul class="toc-list">
        <li><a href="#sec-layouts">{html_lib.escape(t['guide_s1_h2'])}</a></li>
        <li><a href="#sec-aspect">{html_lib.escape(t['guide_s2_h2'])}</a></li>
        <li><a href="#sec-dpi">{html_lib.escape(t['guide_s3_h2'])}</a></li>
        <li><a href="#sec-privacy">{html_lib.escape(t['guide_s4_h2'])}</a></li>
        <li><a href="#sec-devices">{html_lib.escape(t['guide_s5_h2'])}</a></li>
        <li><a href="#sec-exams">{html_lib.escape(t['guide_s6_h2'])}</a></li>
        <li><a href="#sec-mistakes">{html_lib.escape(t['guide_s7_h2'])}</a></li>
        <li><a href="#faq">{html_lib.escape(t['faq_h2'])}</a></li>
      </ul>
    </nav>

    <article id="join-guide" class="editorial-article">
      <h2>{html_lib.escape(t['guide_h2'])}</h2>
      <p>{html_lib.escape(t['intro_p'])} Whether you are trying to combine pictures without losing quality, make a couple photo joiner frame, put two images side by side for Instagram stories, or shrink a document merge into 20 KB or 50 KB, every layout and export format works instantly with no sign up.</p>
      <p><strong>Author &amp; Verification:</strong> {html_lib.escape(t['author_bio'])} See our <a href="/about/">About &amp; Canvas Methodology</a> page for browser math specs.</p>

      <h2 id="sec-layouts">{html_lib.escape(t['guide_s1_h2'])}</h2>
      <p>Pick Side by Side (horizontal) when comparing two portraits or product shots, Top &amp; Bottom (vertical stitch) for wide screenshots and dual receipts, 2-in-1 Square (1:1) for Instagram and WhatsApp DP, Blend / Overlay for couple double-exposure mixes or adding one photo onto another, and ID Card Front &amp; Back for clean document sheets.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Join2Photos Frame Mode</th>
              <th>Output Geometry</th>
              <th>Ideal Photo Pair</th>
              <th>Recommended Export Setting</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Side by Side (Horizontal)</strong></td><td>Height-matched left + right strip</td><td>Portraits, outfits, before/after shots</td><td>8 to 16 px white or ivory gap</td></tr>
            <tr><td><strong>Top &amp; Bottom (Vertical)</strong></td><td>Width-matched upper + lower stack</td><td>Wide landscapes, chat screenshots, receipts</td><td>10 to 20 px white or charcoal</td></tr>
            <tr><td><strong>2-in-1 Square (1:1)</strong></td><td>1200 x 1200 px balanced frame</td><td>2 photos in 1 frame for Instagram / WhatsApp DP</td><td>16 to 24 px gap, 1080 or 1200 px width</td></tr>
            <tr><td><strong>Blend / Overlay (Double Exposure)</strong></td><td>Aligned layered photo composite</td><td>Couple photo joiner, watermark logo overlay, sunset mix</td><td>55% opacity, Smooth Mix or Screen style</td></tr>
            <tr><td><strong>ID Card Front &amp; Back</strong></td><td>1011 x 638 px CR80 tiles (300 DPI ratio)</td><td>Aadhaar, PAN, driver license, insurance cards</td><td>20 px gap + 1-Click PDF or A4 PDF tool</td></tr>
          </tbody>
        </table>
      </div>

      <div class="eave-grid">
        <div class="eave-box">
          <h3>When to Use 2 Photos in 1 Frame (1:1 Square)</h3>
          <p>Social feeds crop ultra-wide horizontal joins down to narrow strips. Placing two vertical portraits side by side inside a <strong>1200 x 1200 px</strong> square frame fills mobile screens cleanly without awkward letterboxing.</p>
        </div>
        <div class="eave-box">
          <h3>When to Use Transparent PNG Padding</h3>
          <p>Joining two product cutouts, signatures, or brand logos? Select <strong>Transparent</strong> under Frame Background and switch Export Format to <strong>PNG (Lossless / Alpha)</strong> so zero solid box appears behind your artwork.</p>
        </div>
      </div>

      <h2 id="sec-aspect">{html_lib.escape(t['guide_s2_h2'])}</h2>
      <p>When you merge two photos that have different dimensions, naive combiners either stretch one photo unnaturally or leave giant blank steps along the seam. Join2Photos offers three deterministic scaling modes so you stay in control of every pixel:</p>
      <ul>
        <li><strong>Auto-Match Seam (No Cropping):</strong> The default mode for side by side and vertical joins. For horizontal layouts, both images scale proportionally to share the exact same pixel height; for vertical layouts, both share the exact same pixel width. Zero pixels are cropped off faces, text, or horizons.</li>
        <li><strong>Original Native Pixels:</strong> Draws Photo 1 and Photo 2 at their exact unmodified width and height centered inside the frame. Useful for pixel-art sprites, UI screenshots of matching monitors, or technical bug reports where interpolation must not touch sharp text.</li>
        <li><strong>Equal Cropped Tiles:</strong> Uses centered cover-cropping so both slots occupy identical width and height rectangles. Best when combining a wide 16:9 photo with a square 1:1 photo into symmetrical Instagram or Before/After tiles.</li>
      </ul>

      <div class="formula-box">
        <strong>Worked Seam-Match Example (4:3 Landscape + 9:16 Phone Portrait, Side by Side):</strong><br>
        Photo 1 = 4000 x 3000 px (Aspect 1.333) | Photo 2 = 1080 x 1920 px (Aspect 0.5625)<br>
        Target Matched Height (capped at 2000 px max edge for crisp speed) = 2000 px<br>
        Photo 1 Scaled = <code>round(2000 * 4000 / 3000) = 2667 x 2000 px</code><br>
        Photo 2 Scaled = <code>round(2000 * 1080 / 1920) = 1125 x 2000 px</code><br>
        With 12 px gap + 9 px outer padding: Total Canvas = <code>(2667 + 12 + 1125 + 18) x (2000 + 18) = 3822 x 2018 px</code> (exact flush top and bottom edges, zero cropped heads).
      </div>

      <h2 id="sec-dpi">{html_lib.escape(t['guide_s3_h2'])}</h2>
      <p>Digital images do not have physical inches until a printer or PDF viewer maps pixels onto paper using Dots Per Inch (DPI). Dividing pixel width by 300 DPI tells you the crisp photo-lab print width in inches, while screen sharing relies purely on pixel dimensions and compression format.</p>
      <div class="formula-box">
        <strong>Print Size Formula:</strong> <code>Print Width (in) = Canvas Width (px) / Target DPI</code><br>
        <strong>A4 Full Page @ 300 DPI:</strong> <code>8.27 in x 11.69 in = 2480 x 3508 px</code><br>
        <strong>CR80 ID Card (85.6 x 54 mm) @ 300 DPI:</strong> <code>(85.6 / 25.4) * 300 = 1011 x 638 px</code>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Export Format</th>
              <th>Compression Type</th>
              <th>Transparency (Alpha)</th>
              <th>Best Use Case</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>JPG (image/jpeg)</strong></td><td>Lossy (15% to 100% slider)</td><td>No (fills solid background)</td><td>Camera photos, exam uploads under 50 KB, email attachments</td></tr>
            <tr><td><strong>PNG (image/png)</strong></td><td>Lossless DEFLATE</td><td>Yes (full 8-bit alpha channel)</td><td>Screenshots with text, combined PNG logos, transparent stickers</td></tr>
            <tr><td><strong>WebP (image/webp)</strong></td><td>Modern lossy or lossless</td><td>Yes (alpha supported)</td><td>Fast blog graphics, lightweight web portfolios (25% to 35% smaller than JPG)</td></tr>
            <tr><td><strong>PDF 1.4 (/combine-2-photos-to-pdf/)</strong></td><td>Embedded DCTDecode JPEG XObject</td><td>No (vector page MediaBox)</td><td>Printing ID front and back on A4, US Letter, or exact 85.6 mm card scale</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-privacy">{html_lib.escape(t['guide_s4_h2'])}</h2>
      <p>Most top-ranking online photo joiners upload both of your pictures to a remote server in order to run ImageMagick or PHP GD scripts in the cloud. That adds network upload latency, exposes personal family photos or government ID scans to third-party server logs, and often gates modern formats behind paid plans.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Capability</th>
              <th>Join2Photos (Local Canvas)</th>
              <th>Legacy Server Uploaders (PineTools / IMGonline)</th>
              <th>Account Suites (Canva / Adobe Express)</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Where Images Are Processed</strong></td><td>100% local HTML5 Canvas in browser RAM</td><td>Uploaded to remote server storage</td><td>Uploaded to cloud workspace servers</td></tr>
            <tr><td><strong>Account or Login Wall</strong></td><td>None (zero signup)</td><td>None, but heavy ad clutter</td><td>Mandatory free or paid account required</td></tr>
            <tr><td><strong>Watermark Policy</strong></td><td>Zero watermarks on any export</td><td>Usually none, outdated 2018 UI</td><td>Watermarks on premium templates/exports</td></tr>
            <tr><td><strong>Built-In PDF &amp; Exam KB Tools</strong></td><td>Yes (A4/ID PDF + 20/50 KB binary search)</td><td>Separate disconnected pages</td><td>No binary-search KB exam limiter</td></tr>
            <tr><td><strong>Instant Demo, Swap &amp; Ctrl+V Paste</strong></td><td>Yes, works immediately on load</td><td>Manual file pick only, no live preview</td><td>Requires creating a blank project canvas</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-devices">{html_lib.escape(t['guide_s5_h2'])}</h2>
      <p>You do not need Photoshop, third-party Play Store collage apps packed with ads, or Microsoft Word tables to merge two pictures cleanly. Every modern mobile and desktop browser supports local Canvas compositing directly from your photo library or clipboard:</p>
      <ul>
        <li><strong>iPhone &amp; iPad (Safari / Apple Photos):</strong> Tap Photo 1, pick <em>Photo Library</em>, select your first picture, then tap Photo 2. Because iPhone HEIC photos automatically decode inside Safari into Canvas pixels, you can combine two iPhone photos side by side and export a universal JPG or PDF without installing Shortcuts.</li>
        <li><strong>Android &amp; Samsung Galaxy (Chrome):</strong> Tap each upload slot to pull photos from Google Photos, Samsung Gallery, or your Downloads folder. Unlike Samsung Gallery's fixed collage grid, Join2Photos keeps your full resolution and lets you rotate, flip, swap slots, or cap file size in kilobytes.</li>
        <li><strong>Windows 10 / 11 &amp; macOS (Clipboard Paste):</strong> Capture two windows or document snippets with <code>Win + Shift + S</code> on Windows or <code>Cmd + Ctrl + Shift + 4</code> on Mac, click anywhere on Join2Photos, and press <code>Ctrl + V</code> (or <code>Cmd + V</code>) twice. Each clipboard image drops straight into the next empty slot.</li>
      </ul>

      <h2 id="sec-exams">{html_lib.escape(t['guide_s6_h2'])}</h2>
      <p>Recruitment portals, university admissions, and KYC banking forms frequently ask applicants to combine two separate files into one submission, either as a single Photo + Signature image under a strict kilobyte cap or as a front-and-back ID card PDF. Instead of guessing JPEG quality sliders by trial and error, use our dedicated workflows:</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Workflow / Portal Requirement</th>
              <th>Dedicated Tool Route</th>
              <th>Target Dimensions / Paper</th>
              <th>Built-In Automation</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>SSC / UPSC / Exam Photo + Sign</strong></td><td><a href="/photo-and-signature-joiner/">Photo &amp; Signature Joiner</a></td><td>560 x 960 px or 500 x 650 px</td><td>Paper whitener + binary-search 20 KB / 50 KB / 100 KB cap</td></tr>
            <tr><td><strong>ID Card Front &amp; Back PDF</strong></td><td><a href="/combine-2-photos-to-pdf/">Combine 2 Photos to PDF</a></td><td>A4 Portrait, US Letter, or 85.6 x 54 mm</td><td>Pure JS PDF 1.4 writer with 0 / 10 / 20 mm print margins</td></tr>
            <tr><td><strong>Social / Transformation Split</strong></td><td><a href="/before-and-after-photo-maker/">Before &amp; After Photo Maker</a></td><td>Auto, 1:1, 4:5 Instagram, 16:9</td><td>Interactive split-slider preview + clean Before/After badges</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-mistakes">{html_lib.escape(t['guide_s7_h2'])}</h2>
      <ol>
        <li><strong>Pairing a tiny 300 px thumbnail with a 4000 px camera photo:</strong> Scaling up a small screenshot causes visible pixelation. Always start from original camera or scanner files when possible.</li>
        <li><strong>Exporting transparent PNG logos as JPG:</strong> JPG lacks an alpha channel and converts transparent pixels into solid white or black. Switch Output Format to PNG whenever you choose Transparent background.</li>
        <li><strong>Forgetting rotated phone scans:</strong> Scanned IDs or signatures shot sideways need a quick click on <strong>Rotate 90&deg;</strong> before merging so exam reviewers and OCR scanners read upright text.</li>
        <li><strong>Uploading shadowy gray paper behind signatures:</strong> Smartphone shadows turn white notebook paper dark gray. Use the <strong>Clean Gray Paper Background</strong> toggle in our <a href="/photo-and-signature-joiner/">Photo + Signature Joiner</a> to threshold paper pixels cleanly to #ffffff.</li>
        <li><strong>Forcing a 4:3 photo into a narrow 9:16 slot with Cover Crop:</strong> Cover cropping trims edges cleanly for artistic tiles, but for ID cards or certificates always keep <strong>Auto-Match Seam (No Cropping)</strong> active so corner numbers never get sliced off.</li>
        <li><strong>Compressing PNG files to hit a 50 KB portal limit:</strong> PNG is lossless and rarely shrinks below 150 KB for real photographs. Select JPG (or WebP for web) whenever Target Max Size (KB) is enabled.</li>
        <li><strong>Sending private Aadhaar, driver licenses, or bank cards to cloud converters:</strong> Browser-local Canvas tools give identical or sharper output without uploading identity documents across external servers.</li>
      </ol>
    </article>

    <section id="faq" class="section-card">
      <h2>{html_lib.escape(t['faq_h2'])}</h2>
      <div class="faq-list">
{faqs_html}
      </div>
    </section>"""


def render_homepage_html(lang_code, href_code, is_rtl, t):
    dir_attr = "rtl" if is_rtl else "ltr"
    page_url = f"{BASE}/" if lang_code == "en" else f"{BASE}/{lang_code}/"
    t_local = dict(t)
    t_local["_lang_code"] = lang_code
    faqs = [(t[f"q{i}"], t[f"a{i}"]) for i in range(1, 11)]

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": t["brand_name"], "url": f"{BASE}/", "inLanguage": href_code},
            {"@type": "ImageObject", "@id": f"{BASE}/#ogimage", "url": f"{BASE}/og-image.png", "width": 1200, "height": 630},
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": t["title"],
                "inLanguage": href_code,
                "isPartOf": {"@id": f"{BASE}/#website"},
                "primaryImageOfPage": {"@id": f"{BASE}/#ogimage"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": t["description"],
            },
            {
                "@type": "WebApplication",
                "@id": f"{page_url}#app",
                "name": f'{t["brand_name"]} Online Image Combiner',
                "url": page_url,
                "applicationCategory": "MultimediaApplication",
                "applicationSubCategory": "SoftwareApplication",
                "operatingSystem": "All",
                "browserRequirements": "Requires HTML5 Canvas and JavaScript",
                "featureList": [
                    "Join 2 photos side by side, top and bottom, 2-in-1 square (1:1), or ID card front and back",
                    "Auto-Match Seam proportional scaling, Original Pixels, and Equal Cropped Tiles",
                    "Per-photo 90-degree rotation, horizontal flip, swap slots, Ctrl+V paste, and optional captions",
                    "Local JPG, transparent PNG, WebP export, and target max KB binary-search compression",
                ],
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "description": t["description"],
            },
            {
                "@type": "HowTo",
                "@id": f"{page_url}#howto",
                "name": "How to Join 2 Photos Into One Image Online Free",
                "step": [
                    {"@type": "HowToStep", "position": 1, "name": "Load Two Photos", "text": "Drop, select, or paste (Ctrl+V) Photo 1 and Photo 2 into the two browser upload slots."},
                    {"@type": "HowToStep", "position": 2, "name": "Choose Layout and Seam Scaling", "text": "Select Side by Side, Top & Bottom, 2-in-1 Square, or ID Card Front & Back, plus gap, corner radius, and background color."},
                    {"@type": "HowToStep", "position": 3, "name": "Download or Copy Combined Image", "text": "Pick JPG, PNG, or WebP, optionally set a max KB file size limit, and click Download Combined Image or Copy Image."},
                ],
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{page_url}#breadcrumb",
                "itemListElement": [{"@type": "ListItem", "position": 1, "name": t["nav_home"], "item": page_url}],
            },
            {
                "@type": "FAQPage",
                "@id": f"{page_url}#faq",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in faqs
                ],
            },
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="{href_code}" dir="{dir_attr}" data-theme="day">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{html_lib.escape(t['title'])}</title>
  <meta name="description" content="{html_lib.escape(t['description'])}">
  <meta name="theme-color" content="#c2410c">
  <meta name="google-site-verification" content="{GSC_META}">
  <link rel="canonical" href="{page_url}">
{hreflang_block()}
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html_lib.escape(t['title'])}">
  <meta property="og:description" content="{html_lib.escape(t['description'])}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:image" content="{BASE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(t['title'])}">
  <meta name="twitter:description" content="{html_lib.escape(t['description'])}">
  <meta name="twitter:image" content="{BASE}/og-image.png">
{head_icons_html()}
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body data-page="home" class="has-sticky-bar">
{header_html("home", lang_code, t_local, is_home=True)}
  <main class="container">
{home_workbench_html(t_local)}
{home_editorial_and_faqs_html(t_local)}
  </main>
  <div id="mobile-sticky-bar" class="mobile-sticky-bar" aria-live="polite">
    <div class="mobile-sticky-info">
      <strong id="mobile-dims-val" class="num">2030 x 978 px</strong>
      <span id="mobile-size-sub" class="mobile-sticky-sub" data-mobile-size>{html_lib.escape(t['mobile_ready_sub'])}</span>
    </div>
    <a href="#result-card" class="mobile-sticky-cta">{html_lib.escape(t['mobile_see_result'])} &darr;</a>
  </div>
{footer_html(t_local)}
{SITE_SCRIPTS}
</body>
</html>
"""


def build_split_pages(en):
    splits = [
        {
            "slug": "combine-2-photos-to-pdf",
            "page_attr": "pdf",
            "active_key": "pdf",
            "crumb": "Photo to PDF",
            "title": "Combine 2 Photos Into 1 PDF Free | Merge JPG & ID Cards to PDF",
            "description": "Free client-side tool to combine 2 photos into one PDF page offline in your browser. Supports A4 Portrait, A4 Landscape, US Letter, and exact 85.6 x 54 mm ID Card scale.",
            "eyebrow": "Zero-Upload Browser PDF Writer",
            "h1": "Combine 2 Photos Into 1 PDF Free",
            "subtitle": "Merge two JPG, PNG, or ID card front and back photos onto a single A4, US Letter, or actual-size 85.6 x 54 mm PDF page without uploading files.",
            "app_name": "Join2Photos Combine 2 Photos to PDF Converter",
            "widget_html": f"""    <section id="calculator" data-tool-mode="pdf" aria-label="Combine 2 Photos to PDF Tool">
      <div class="hero-strip">
        <h1>Combine 2 Photos Into 1 PDF Free</h1>
        <p class="hero-subtitle">Merge two JPG, PNG, or ID card front and back photos onto a single A4, US Letter, or actual-size 85.6 x 54 mm PDF page without uploading files.</p>
      </div>

      <div class="studio-grid">
        <div class="controls-panel">
          <div class="panel-title-row">
            <h2 class="panel-title">Upload 2 Images for PDF Sheet</h2>
            <span class="privacy-badge">Offline PDF 1.4 Engine</span>
          </div>

{slots_block_html(en, label_a_val="Front", label_b_val="Back", show_labels=True, slot_a_title="Photo 1 (Front / Top)", slot_b_title="Photo 2 (Back / Bottom)")}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">Photo Arrangement on Page</span>
              <div id="layout-pills" class="pill-group" role="group" aria-label="PDF photo arrangement">
                <button type="button" class="pill-btn active" data-layout="horizontal" aria-pressed="true">Side by Side</button>
                <button type="button" class="pill-btn" data-layout="vertical" aria-pressed="false">Top &amp; Bottom</button>
                <button type="button" class="pill-btn" data-layout="id-card" aria-pressed="false">ID Card Stack</button>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="pdf-paper">PDF Paper Size</label>
                <select id="pdf-paper" class="studio-select">
                  <option value="a4-portrait" selected>A4 Portrait (210 x 297 mm)</option>
                  <option value="a4-landscape">A4 Landscape (297 x 210 mm)</option>
                  <option value="letter-portrait">US Letter (8.5 x 11 in)</option>
                  <option value="id-actual">ID Card Actual Size (A4 85.6x54mm)</option>
                </select>
              </div>
              <div class="control-block">
                <label class="control-label" for="pdf-margin">Page Margin</label>
                <select id="pdf-margin" class="studio-select">
                  <option value="0">0 mm (Borderless)</option>
                  <option value="10" selected>10 mm (Standard Print Margin)</option>
                  <option value="20">20 mm (Wide Document Margin)</option>
                </select>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="gap-range">Spacing Between Photos</label>
                  <span id="gap-val" class="range-val">16px</span>
                </div>
                <input id="gap-range" class="studio-range" type="range" min="0" max="60" step="2" value="16">
              </div>
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="quality-range">PDF JPEG Quality</label>
                  <span id="quality-val" class="range-val">92%</span>
                </div>
                <input id="quality-range" class="studio-range" type="range" min="30" max="100" step="2" value="92">
              </div>
            </div>
          </div>
        </div>

        <div id="result-card">
          <div class="result-header">
            <h2 class="panel-title">PDF Page Preview</h2>
            <div class="result-meta">
              <span id="output-dims" class="meta-pill">A4 Portrait (595 x 842 pt)</span>
              <span id="output-size-est" class="meta-pill">~180 KB PDF</span>
            </div>
          </div>
          <div id="demo-notice">Showing sample front and back cards. Upload your own ID scans or two JPG photos to export a private single-page PDF.</div>
          <div class="preview-stage">
            <canvas id="preview-canvas" width="760" height="960" aria-label="Combined PDF sheet preview"></canvas>
          </div>
          <div class="export-actions">
            <button id="btn-download-pdf" type="button">Download PDF</button>
            <button id="btn-copy" type="button">Copy Sheet PNG</button>
          </div>
          <div id="export-status" class="export-status toast" hidden role="status">PDF generated locally and ready.</div>
        </div>
      </div>
    </section>""",
            "guide_h2": "How Client-Side Photo-to-PDF Merging & Exact ID Card Scaling Work",
            "body_html": """      <p>Most free JPG-to-PDF websites upload sensitive scans of passports, driver licenses, rental agreements, or tax forms onto remote servers just to wrap JPEG bytes inside a PDF container. Join2Photos runs a zero-dependency PDF 1.4 byte builder directly in JavaScript, writing exact cross-reference offsets and embedding your combined canvas image as a standard <code>/DCTDecode</code> XObject inside browser memory.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Paper Option</th>
              <th>Physical Dimensions</th>
              <th>PDF MediaBox (Points, 72 pt/in)</th>
              <th>Best Document Use Case</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>A4 Portrait</strong></td><td>210 x 297 mm</td><td>595.28 x 841.89 pt</td><td>Vertical front-and-back ID copies, two receipts, application forms</td></tr>
            <tr><td><strong>A4 Landscape</strong></td><td>297 x 210 mm</td><td>841.89 x 595.28 pt</td><td>Two wide photos side by side, horizontal comparison sheets</td></tr>
            <tr><td><strong>US Letter</strong></td><td>8.5 x 11 in (215.9 x 279.4 mm)</td><td>612 x 792 pt</td><td>North American office printers, legal packets, school handouts</td></tr>
            <tr><td><strong>ID Card Actual Size</strong></td><td>85.6 x 54 mm (ISO/IEC 7810 ID-1)</td><td>242.65 pt card width centered on A4</td><td>Printing driver licenses, PAN, or Aadhaar at true physical wallet size</td></tr>
          </tbody>
        </table>
      </div>

      <p>Need to compress a combined image below 50 KB instead of PDF, or join a passport photo with a signature? Switch to our <a href="/photo-and-signature-joiner/">Photo &amp; Signature Joiner</a> or return to the <a href="/">Main Join 2 Photos Studio</a> for PNG and WebP exports.</p>""",
            "faqs": [
                ("How do I combine 2 photos into 1 PDF page on one sheet?", "Upload Photo 1 and Photo 2, pick Top & Bottom or Side by Side, select A4 Portrait, A4 Landscape, or US Letter, choose a margin (0, 10, or 20 mm), and click Download PDF."),
                ("How does ID Card Actual Size print at real wallet dimensions?", "Standard CR80 / ISO 7810 ID-1 cards measure exactly 85.6 mm wide by 54 mm tall. Selecting ID Card Actual Size scales the combined card sheet to 242.65 PDF points wide centered on an A4 page so printers reproduce true physical card dimensions at 100% print scale."),
                ("Are my ID card front and back scans sent to any server?", "No. Both images are composited on a local HTML5 Canvas and packaged into PDF bytes strictly inside browser RAM. No upload occurs when previewing or clicking Download PDF."),
                ("Can I combine two PNG screenshots into one PDF?", "Yes. Upload PNG, JPG, or WebP images into the two slots. The PDF builder renders transparent areas onto a clean white sheet and embeds a high-quality JPEG XObject that opens in Adobe Acrobat, Chrome, Safari, and mobile PDF viewers."),
                ("Why should I pick 10 mm or 20 mm margins instead of 0 mm?", "Most home inkjet and office laser printers cannot print right to the paper edge and automatically shrink borderless PDFs slightly. A 10 mm margin prevents printers from clipping corners or captions."),
            ],
        },
        {
            "slug": "before-and-after-photo-maker",
            "page_attr": "before-after",
            "active_key": "ba",
            "crumb": "Before & After Maker",
            "title": "Before and After Photo Maker Free | Interactive Split Slider & Export",
            "description": "Free online before and after photo maker with zero watermark. Test an interactive split slider preview, customize Before/After badges, pick 1:1, 4:5, or 16:9 frames, and download locally.",
            "eyebrow": "Interactive Split & Social Framing",
            "h1": "Before and After Photo Maker Free",
            "subtitle": "Compare transformations with a live drag split slider, add crisp Before and After labels, and export clean 1:1, 4:5, or 16:9 images with zero watermark.",
            "app_name": "Join2Photos Before and After Photo Maker",
            "widget_html": f"""    <section id="calculator" data-tool-mode="before-after" aria-label="Before and After Photo Maker">
      <div class="hero-strip">
        <h1>Before and After Photo Maker Free</h1>
        <p class="hero-subtitle">Compare transformations with a live drag split slider, add crisp Before and After labels, and export clean 1:1, 4:5, or 16:9 images with zero watermark.</p>
      </div>

      <div class="studio-grid">
        <div class="controls-panel">
          <div class="panel-title-row">
            <h2 class="panel-title">Before &amp; After Photos</h2>
            <span class="privacy-badge">Zero Watermark Export</span>
          </div>

{slots_block_html(en, label_a_val="Before", label_b_val="After", show_labels=True, slot_a_title="Before Photo", slot_b_title="After Photo")}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">Export Layout</span>
              <div id="layout-pills" class="pill-group" role="group" aria-label="Before and After layout">
                <button type="button" class="pill-btn active" data-layout="ba-side" aria-pressed="true">Side by Side</button>
                <button type="button" class="pill-btn" data-layout="ba-stack" aria-pressed="false">Top &amp; Bottom</button>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="ba-badge-pos">Label Badge Style</label>
                <select id="ba-badge-pos" class="studio-select">
                  <option value="top-corners" selected>Top-Corner Pills (Before / After)</option>
                  <option value="bottom-bar">Bottom Caption Bar</option>
                  <option value="clean">Clean (No Text Badges)</option>
                </select>
              </div>
              <div class="control-block">
                <label class="control-label" for="ba-aspect">Social Frame Ratio</label>
                <select id="ba-aspect" class="studio-select">
                  <option value="auto" selected>Auto (Match Photos)</option>
                  <option value="1:1">1:1 Square (Instagram / Feed)</option>
                  <option value="4:5">4:5 Portrait (Instagram Post)</option>
                  <option value="16:9">16:9 Widescreen (YouTube / Web)</option>
                </select>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="gap-range">Split Gap (px)</label>
                  <span id="gap-val" class="range-val">8px</span>
                </div>
                <input id="gap-range" class="studio-range" type="range" min="0" max="48" step="2" value="8">
              </div>
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="radius-range">Corner Radius (px)</label>
                  <span id="radius-val" class="range-val">10px</span>
                </div>
                <input id="radius-range" class="studio-range" type="range" min="0" max="48" step="2" value="10">
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="export-format">Export Format</label>
                <select id="export-format" class="studio-select">
                  <option value="image/jpeg" selected>JPG (Social Ready)</option>
                  <option value="image/png">PNG (Lossless)</option>
                  <option value="image/webp">WebP (Lightweight)</option>
                </select>
              </div>
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="quality-range">Quality</label>
                  <span id="quality-val" class="range-val">92%</span>
                </div>
                <input id="quality-range" class="studio-range" type="range" min="20" max="100" step="1" value="92">
              </div>
            </div>
          </div>
        </div>

        <div id="result-card">
          <div class="result-header">
            <h2 class="panel-title">Comparison Preview</h2>
            <div class="result-meta">
              <span id="output-dims" class="meta-pill">1616 x 624 px</span>
              <span id="output-size-est" class="meta-pill">~140 KB</span>
            </div>
          </div>
          <div id="demo-notice">Showing sample daylight vs. warm studio edits. Drag the split slider or switch to Combined Export view to save your comparison.</div>

          <div class="ba-slider-controls">
            <button id="ba-view-toggle" class="btn-ghost" type="button" aria-pressed="true">View Mode: Interactive Split / Side / Stack</button>
          </div>

          <div id="ba-range-wrap" class="control-block" style="margin:0 0 10px">
            <input id="ba-slider-range" class="studio-range" type="range" min="0" max="100" value="50" aria-label="Slide Before and After split">
          </div>

          <div id="ba-export-stage" class="preview-stage ba-slider-wrap">
            <canvas id="preview-canvas" width="960" height="540" aria-label="Before and after split and export preview"></canvas>
            <div id="ba-slider-handle" role="slider" aria-label="Split comparison slider" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50" tabindex="0"></div>
          </div>

          <div class="export-actions">
            <button id="btn-download" type="button">Download Before &amp; After</button>
            <button id="btn-copy" type="button">Copy Image</button>
          </div>
          <div id="export-status" class="export-status toast" hidden role="status">Before and After image copied to clipboard.</div>
        </div>
      </div>
    </section>""",
            "guide_h2": "Best Aspect Ratios & Visual Tips for Before and After Photos",
            "body_html": """      <p>Clean before-and-after comparisons sell results faster than any caption, whether you are showcasing home renovations, hair styling, auto detailing, dental work, UI redesigns, or photo color grading. Keep lighting and camera distance consistent between shots, then frame both halves for the platform where viewers will see them.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Target Platform</th>
              <th>Aspect Ratio Setting</th>
              <th>Generated Frame Geometry</th>
              <th>Badge Recommendation</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Instagram Feed Portrait</strong></td><td>4:5 Portrait</td><td>1440 x 1800 px</td><td>Top-Corner Pills ("Before" / "After")</td></tr>
            <tr><td><strong>Instagram / WhatsApp Square</strong></td><td>1:1 Square</td><td>1440 x 1440 px</td><td>Top-Corner Pills or Bottom Caption Bar</td></tr>
            <tr><td><strong>YouTube Thumbnail / Blog Hero</strong></td><td>16:9 Widescreen</td><td>1440 x 810 px</td><td>Bottom Caption Bar with 8 px center gap</td></tr>
            <tr><td><strong>Exact Source Proportions</strong></td><td>Auto (Match Photos)</td><td>Height-matched or width-matched seam</td><td>Top-Corner Pills or Clean</td></tr>
          </tbody>
        </table>
      </div>

      <p>Need to merge two images into a printable PDF document or resize a portrait and signature under 50 KB? Jump directly to <a href="/combine-2-photos-to-pdf/">Combine 2 Photos to PDF</a> or our <a href="/photo-and-signature-joiner/">Photo &amp; Signature Joiner</a>.</p>""",
            "faqs": [
                ("How do I make a before and after photo side by side for free?", "Upload your Before image in slot 1 and After image in slot 2, keep Side by Side selected, choose Top-Corner Pills or Bottom Caption Bar, and click Download Before & After. No account or watermark is added."),
                ("How does the interactive split slider preview work?", "Click the Mode toggle above the preview canvas to inspect overlapping Before and After photos with a live draggable divider line, then switch back to Combined Export to download the side-by-side or stacked graphic."),
                ("What aspect ratio is best for Instagram before and after posts?", "Choose 4:5 Portrait for maximum vertical screen coverage in the Instagram feed, or 1:1 Square for balanced grid previews and multi-photo carousels."),
                ("Can I change the Before and After text to custom words?", "Yes. Type any wording you prefer into the Photo 1 and Photo 2 label fields, such as Day 1 and Day 90, Old and New, or Original and Edited."),
                ("Can I export a clean comparison with no text labels at all?", "Yes. Under Label Badge Style, choose Clean (No Text Badges) to render only the two aligned photos with optional gap and rounded corners."),
            ],
        },
        {
            "slug": "photo-and-signature-joiner",
            "page_attr": "signature",
            "active_key": "sig",
            "crumb": "Photo + Signature",
            "title": "Photo and Signature Joiner Online Free | Exact 20KB & 50KB Exam Resize",
            "description": "Join passport photo and signature into one image for SSC, UPSC, RTPS, and govt portals. Auto-whiten gray paper behind signatures and compress exactly under 20 KB, 50 KB, or 100 KB.",
            "eyebrow": "Exam & Govt Portal Compressor",
            "h1": "Photo and Signature Joiner Online Free",
            "subtitle": "Combine a passport photo and handwritten signature into one crisp sheet, clean gray paper backgrounds, and hit exact 20 KB, 50 KB, or 100 KB portal limits.",
            "app_name": "Join2Photos Photo and Signature Joiner",
            "widget_html": f"""    <section id="calculator" data-tool-mode="signature" aria-label="Photo and Signature Joiner">
      <div class="hero-strip">
        <h1>Photo and Signature Joiner Online Free</h1>
        <p class="hero-subtitle">Combine a passport photo and handwritten signature into one crisp sheet, clean gray paper backgrounds, and hit exact 20 KB, 50 KB, or 100 KB portal limits.</p>
      </div>

      <div class="studio-grid">
        <div class="controls-panel">
          <div class="panel-title-row">
            <h2 class="panel-title">Upload Photo &amp; Signature</h2>
            <span class="privacy-badge">100% Private Local Canvas</span>
          </div>

{slots_block_html(en, show_labels=False, slot_a_title="Passport Photo (Top / Left)", slot_b_title="Signature Image (Bottom / Right)")}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">Join Orientation</span>
              <div id="layout-pills" class="pill-group" role="group" aria-label="Photo and signature arrangement">
                <button type="button" class="pill-btn active" data-layout="sig-vertical" aria-pressed="true">Photo Top + Sign Bottom</button>
                <button type="button" class="pill-btn" data-layout="sig-horizontal" aria-pressed="false">Photo Left + Sign Right</button>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="sig-preset">Exam / Portal Dimension Preset</label>
                <select id="sig-preset" class="studio-select">
                  <option value="ssc-upsc" selected>SSC / UPSC Standard (560 x 960 px)</option>
                  <option value="passport-id">Passport / ID Sheet (800 x 1000 px)</option>
                  <option value="rtps-govt">RTPS / State Govt Form (500 x 650 px)</option>
                  <option value="custom">Custom / Auto-Match Source</option>
                </select>
              </div>
              <div class="control-block">
                <label class="control-label" for="export-format">Output Format</label>
                <select id="export-format" class="studio-select">
                  <option value="image/jpeg" selected>JPG (Required by Most Portals)</option>
                  <option value="image/png">PNG (Lossless)</option>
                </select>
              </div>
            </div>

            <div class="control-block">
              <label class="toggle-chip" for="sig-whiten">
                <input id="sig-whiten" type="checkbox" checked>
                <span>Clean Gray Paper Background (Whiten paper behind dark ink signature)</span>
              </label>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="target-kb">Target File Size Cap</label>
                <select id="target-kb" class="studio-select">
                  <option value="20">Max 20 KB</option>
                  <option value="50" selected>Max 50 KB</option>
                  <option value="100">Max 100 KB</option>
                  <option value="200">Max 200 KB</option>
                  <option value="custom">Custom KB Limit</option>
                </select>
              </div>
              <div id="custom-kb-wrap" class="control-block" hidden>
                <label class="control-label" for="custom-kb-input">Custom Max KB</label>
                <input id="custom-kb-input" class="studio-input" type="number" min="10" max="2000" step="5" value="40" hidden>
              </div>
            </div>

            <div class="control-block">
              <div class="control-label-row">
                <label class="control-label" for="gap-range">Divider Spacing (px)</label>
                <span id="gap-val" class="range-val">10px</span>
              </div>
              <input id="gap-range" class="studio-range" type="range" min="0" max="40" step="2" value="10">
            </div>
          </div>
        </div>

        <div id="result-card">
          <div class="result-header">
            <h2 class="panel-title">Verified Exam Sheet Preview</h2>
            <div class="result-meta">
              <span id="output-dims" class="meta-pill">560 x 960 px</span>
              <span id="output-size-est" class="meta-pill">~38 KB</span>
              <span id="verified-kb-badge">Verified &lt;= 50 KB</span>
            </div>
          </div>
          <div id="demo-notice">Showing a sample portrait and signature with gray-paper cleaning enabled. Upload your real photo and ink signature anytime.</div>
          <div class="preview-stage">
            <canvas id="preview-canvas" width="560" height="960" aria-label="Joined photo and signature preview"></canvas>
          </div>
          <div class="export-actions">
            <button id="btn-download" type="button">Download Photo + Signature</button>
            <button id="btn-copy" type="button">Copy Image</button>
          </div>
          <div id="export-status" class="export-status toast" hidden role="status">Joined photo and signature copied.</div>
        </div>
      </div>
    </section>""",
            "guide_h2": "Exam Portal Specifications, Paper Whitening & Binary-Search KB Math",
            "body_html": """      <p>Many recruitment, scholarship, and licensing portals require applicants to merge their passport photograph above their handwritten signature inside a single JPEG file under <strong>50 KB</strong> or <strong>20 KB</strong>. Taking a phone picture of a signature under indoor room lights usually turns white paper dingy gray, and compressing blindly makes the ink jagged or pushes the file slightly over the portal limit.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Preset / Application Type</th>
              <th>Canvas Dimensions</th>
              <th>Photo vs. Signature Split</th>
              <th>Typical KB Cap</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>SSC / UPSC Standard</strong></td><td>560 x 960 px</td><td>74% top photo / 26% bottom signature</td><td>20 KB to 50 KB JPG</td></tr>
            <tr><td><strong>Passport / ID Sheet</strong></td><td>800 x 1000 px</td><td>75% top photo / 25% bottom signature</td><td>50 KB to 100 KB JPG</td></tr>
            <tr><td><strong>RTPS / State Govt Form</strong></td><td>500 x 650 px</td><td>72% top photo / 28% bottom signature</td><td>20 KB to 50 KB JPG</td></tr>
            <tr><td><strong>Custom / Auto-Match</strong></td><td>Follows source pixel width</td><td>Proportional auto-match</td><td>Any custom KB cap (10 to 2000 KB)</td></tr>
          </tbody>
        </table>
      </div>

      <p>When <strong>Clean Gray Paper Background</strong> is checked, our pixel filter evaluates luminance across your signature image and promotes light neutral paper pixels cleanly to pure white (<code>#ffffff</code>) while preserving dark blue or black ink strokes. Next, our binary-search JPEG encoder tests quality steps between <code>0.95</code> and <code>0.12</code> (and downscales proportionally only if needed) until the final blob is verified strictly at or below your selected KB cap. Need two ID card sides in one printable PDF? Use <a href="/combine-2-photos-to-pdf/">Combine 2 Photos to PDF</a>.</p>""",
            "faqs": [
                ("How do I join a photo and signature together under 50 KB or 20 KB?", "Upload your passport photo in Slot 1 and your signature picture in Slot 2, pick your exam preset (such as SSC / UPSC or RTPS), select 50 KB or 20 KB under Target File Size Cap, and download the verified JPEG."),
                ("How does Clean Gray Paper Background fix dark phone signature scans?", "Phone cameras under yellow or dim indoor lighting capture white paper as light gray. Enabling the whitener shifts bright paper background pixels cleanly to pure #ffffff white while keeping dark blue or black ink crisp."),
                ("Why did my JPEG size stay slightly smaller than the 50 KB target?", "Portal validators enforce a strict maximum byte limit (for example <= 51,200 bytes for 50 KB). Our binary-search compressor picks the highest quality setting that stays safely at or under your exact limit."),
                ("Should I submit JPG or PNG for exam photo and signature portals?", "Almost every government, university, and exam portal requires JPG (.jpg / .jpeg) because PNG files are lossless and far larger. Keep JPG selected whenever targeting 20 KB to 100 KB."),
                ("Can I place the signature to the right of the photo instead of underneath?", "Yes. Click Photo Left + Sign Right under Join Orientation to merge the passport photograph and signature side by side."),
            ],
        },
    ]

    for sp in splits:
        url = f'{BASE}/{sp["slug"]}/'
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/", "inLanguage": "en"},
                {"@type": "ImageObject", "@id": f"{BASE}/#ogimage", "url": f"{BASE}/og-image.png", "width": 1200, "height": 630},
                {
                    "@type": "WebPage",
                    "@id": f"{url}#webpage",
                    "url": url,
                    "name": sp["title"],
                    "isPartOf": {"@id": f"{BASE}/#website"},
                    "primaryImageOfPage": {"@id": f"{BASE}/#ogimage"},
                    "datePublished": LAST_UPDATED_ISO,
                    "dateModified": LAST_UPDATED_ISO,
                    "description": sp["description"],
                },
                {
                    "@type": "WebApplication",
                    "@id": f"{url}#app",
                    "name": sp["app_name"],
                    "url": url,
                    "applicationCategory": "MultimediaApplication",
                    "applicationSubCategory": "SoftwareApplication",
                    "operatingSystem": "All",
                    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                    "description": sp["description"],
                },
                {
                    "@type": "BreadcrumbList",
                    "@id": f"{url}#breadcrumb",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Join 2 Photos", "item": f"{BASE}/"},
                        {"@type": "ListItem", "position": 2, "name": sp["crumb"], "item": url},
                    ],
                },
                {
                    "@type": "FAQPage",
                    "@id": f"{url}#faq",
                    "mainEntity": [
                        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                        for q, a in sp["faqs"]
                    ],
                },
            ],
        }
        sanity_check_text(sp["title"], sp["slug"])
        sanity_check_text(sp["description"], sp["slug"])
        sanity_check_text(sp["faqs"], sp["slug"])
        sanity_check_text(sp["body_html"], sp["slug"], is_html=True)
        faq_items = "\n".join(
            f'        <details class="faq-item"><summary>{html_lib.escape(q)}</summary><p>{html_lib.escape(a)}</p></details>'
            for q, a in sp["faqs"]
        )
        html = f"""<!DOCTYPE html>
<html lang="en" dir="ltr" data-theme="day">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{html_lib.escape(sp["title"])}</title>
  <meta name="description" content="{html_lib.escape(sp["description"])}">
  <meta name="theme-color" content="#c2410c">
  <link rel="canonical" href="{url}">
  <link rel="alternate" hreflang="en" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html_lib.escape(sp["title"])}">
  <meta property="og:description" content="{html_lib.escape(sp["description"])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{BASE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(sp["title"])}">
  <meta name="twitter:description" content="{html_lib.escape(sp["description"])}">
  <meta name="twitter:image" content="{BASE}/og-image.png">
{head_icons_html()}
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body data-page="{sp["page_attr"]}" class="has-sticky-bar">
{header_html(sp["active_key"], "en", en)}
  <main class="container">
{sp["widget_html"]}

    <article class="editorial-article">
      <h2>{html_lib.escape(sp["guide_h2"])}</h2>
{sp["body_html"]}
      <p><strong>Author &amp; Verification:</strong> Engineered and verified by <a href="/about/">Akshay Pimple</a>. Last updated {LAST_UPDATED}.</p>
    </article>

    <section class="section-card">
      <h2>Frequently Asked Questions</h2>
      <div class="faq-list">
{faq_items}
      </div>
    </section>
  </main>
  <div id="mobile-sticky-bar" class="mobile-sticky-bar" aria-live="polite">
    <div class="mobile-sticky-info">
      <strong id="mobile-dims-val" class="num">Ready</strong>
      <span id="mobile-size-sub" class="mobile-sticky-sub" data-mobile-size>Local canvas preview ready</span>
    </div>
    <a href="#result-card" class="mobile-sticky-cta">See Result &darr;</a>
  </div>
{footer_html(en)}
{SITE_SCRIPTS}
</body>
</html>
"""
        sanity_check_text(html, sp["slug"], is_html=True)
        write_file(f'{sp["slug"]}/index.html', html)
    return [sp["slug"] for sp in splits]


def build_legal_pages(en):
    def legal_shell(slug, nav_key, crumb, title, desc, schema_obj, body):
        url = f"{BASE}/{slug}/"
        return f"""<!DOCTYPE html>
<html lang="en" dir="ltr" data-theme="day">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{html_lib.escape(title)}</title>
  <meta name="description" content="{html_lib.escape(desc)}">
  <meta name="theme-color" content="#c2410c">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html_lib.escape(title)}">
  <meta property="og:description" content="{html_lib.escape(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{BASE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(title)}">
  <meta name="twitter:description" content="{html_lib.escape(desc)}">
  <meta name="twitter:image" content="{BASE}/og-image.png">
{head_icons_html()}
  <script type="application/ld+json">{json.dumps(schema_obj, ensure_ascii=False)}</script>
</head>
<body data-page="legal">
{header_html(nav_key, "en", en)}
  <main class="container">
    <section class="hero-strip">
      <div class="micro-nav"><a href="/" class="micro-pill">Join 2 Photos</a><span class="micro-pill active">{html_lib.escape(crumb)}</span></div>
    </section>
    <section class="section-card">
{body}
    </section>
  </main>
{footer_html(en)}
{SITE_SCRIPTS}
</body>
</html>
"""

    about_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "Person",
                "@id": f"{BASE}/#person",
                "name": "Akshay Pimple",
                "jobTitle": "Independent Web Utility Developer",
                "url": "https://akshaypimple8805.github.io/",
                "sameAs": [
                    "https://akshaypimple8805.github.io/",
                    "https://github.com/akshaypimple8805",
                    "https://www.instagram.com/_akshay_pimpale/?hl=en",
                    "https://mr.quora.com/profile/Akshay-Pimpale-14",
                ],
            },
            {
                "@type": "Organization",
                "@id": f"{BASE}/#organization",
                "name": en["brand_name"],
                "url": f"{BASE}/",
                "email": CONTACT_EMAIL,
                "founder": {"@id": f"{BASE}/#person"},
            },
            {
                "@type": "AboutPage",
                "@id": f"{BASE}/about/#webpage",
                "url": f"{BASE}/about/",
                "name": f'About Us | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "mainEntity": {"@id": f"{BASE}/#person"},
                "about": {"@id": f"{BASE}/#organization"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Meet Akshay Pimple, creator of Join2Photos. Learn how our client-side HTML5 Canvas image combiner, PDF writer, and KB compressor protect your privacy.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/about/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Join 2 Photos", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "About Us", "item": f"{BASE}/about/"},
                ],
            },
        ],
    }
    about_body = f"""      <h1>About {en["brand_name"]} Darkroom Studio &amp; Creator</h1>
      <p><em>Last updated: {LAST_UPDATED}</em></p>
      <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) was created by independent web developer <strong>Akshay Pimple</strong> so families, exam candidates, and sellers can stitch two photos cleanly in seconds without shipping private ID documents, wedding frames, or Before/After shots across unknown third-party servers.</p>

      <div class="studio-metrics-bar">
        <div class="studio-metric">
          <strong>Local Canvas Memory</strong>
          <span>Zero server queues, zero cloud retention, zero account sign-ups</span>
        </div>
        <div class="studio-metric">
          <strong>4 Specialized Tools</strong>
          <span>Photo Joiner, 2-to-PDF, Before/After Frame, Exam Photo+Sign</span>
        </div>
        <div class="studio-metric">
          <strong>Worldwide SLA</strong>
          <span>Remote developer support within 24 to 48 hours</span>
        </div>
      </div>

      <h2>How the 3-Stage Compositor Pipeline Works</h2>
      <div class="pipeline-steps">
        <div class="pipeline-step">
          <span class="pipeline-tag">Stage 01</span>
          <h3>Proportional Seam Matching</h3>
          <p><code>computeLayout()</code> scales two photos to matched heights, matched widths, equal-tile 1:1 covers, or native pixel resolution so portraits and front/back cards align cleanly without face stretching.</p>
        </div>
        <div class="pipeline-step">
          <span class="pipeline-tag">Stage 02</span>
          <h3>Paper Whitening &amp; Framing</h3>
          <p>Notebook shadow suppression turns dingy cream or gray signature scans crisp white before exporting exam sheets, rounded collage frames, or split Before/After comparisons.</p>
        </div>
        <div class="pipeline-step">
          <span class="pipeline-tag">Stage 03</span>
          <h3>PDF 1.4 &amp; Exact KB Writer</h3>
          <p>Our pure JavaScript PDF generator lays out A4, US Letter, and actual 85.6 x 54 mm CR80 ID cards while binary-search JPG encoding keeps files safely beneath strict 20 KB or 50 KB portal caps.</p>
        </div>
      </div>

      <h2>Why No-Watermark Independence Matters</h2>
      <p>Every utility runs free of charge with zero overlays or subscription locks. Hosting, maintenance, and 72-language coverage are sustained through clearly labeled Google AdSense placements. Reach Akshay Pimple via <a href="/contact/">Contact Us</a>, email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>, or connect on <a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Portfolio</a>, <a href="https://github.com/akshaypimple8805" target="_blank" rel="noopener">GitHub</a>, <a href="https://www.instagram.com/_akshay_pimpale/?hl=en" target="_blank" rel="noopener">Instagram</a>, and <a href="https://mr.quora.com/profile/Akshay-Pimpale-14" target="_blank" rel="noopener">Quora</a>.</p>"""
    sanity_check_text(about_body, "about", is_html=True)
    write_file("about/index.html", legal_shell("about", "", "About Us", f'About {en["brand_name"]} | Canvas Photo Combiner & Studio Specs', "Meet Akshay Pimple and explore the 3-stage browser HTML5 Canvas pipeline powering Join2Photos.", about_schema, about_body))

    contact_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "ContactPage",
                "@id": f"{BASE}/contact/#webpage",
                "url": f"{BASE}/contact/",
                "name": f'Contact Us | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": f"Reach Akshay Pimple at {CONTACT_EMAIL} for Join2Photos support, PDF card templates, or collage bug reports.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/contact/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Join 2 Photos", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Contact Us", "item": f"{BASE}/contact/"},
                ],
            },
        ],
    }
    contact_body = f"""      <h1>Studio Support &amp; Collage Feedback</h1>
      <p><em>Last updated: {LAST_UPDATED}</em></p>
      <p>Need a new collage ratio, exam signature size preset, or browser fix? Use the quick troubleshooting tips on the left or compose a direct message on the right.</p>

      <div class="studio-split-flip">
        <aside class="studio-panel" aria-label="Quick collage help and email details">
          <h2>Quick Studio Notes</h2>
          <p><strong>1. Uneven Seam Sizes?</strong> Toggle <em>Auto-Match Seam</em> or switch between Side-by-Side, Top-Bottom, and Cover Crop.</p>
          <p><strong>2. ID Card PDF Print Size?</strong> Pick <code>85.6 x 54 mm (ID Card)</code> inside <a href="/combine-2-photos-to-pdf/">Combine 2 Photos to PDF</a> for actual wallet-scale cards.</p>
          <p><strong>3. Privacy Rule:</strong> Never attach sensitive Aadhaar, driver licenses, or passports to emails.</p>
          <hr style="border:none;border-top:1px solid var(--border);margin:14px 0">
          <p style="margin-bottom:6px"><strong>Direct Desk:</strong> <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a><br><strong>Worldwide Support:</strong> 24 to 48 hour response SLA</p>
          <p style="margin-bottom:0"><a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Portfolio</a> &bull; <a href="https://github.com/akshaypimple8805" target="_blank" rel="noopener">GitHub</a> &bull; <a href="https://www.instagram.com/_akshay_pimpale/?hl=en" target="_blank" rel="noopener">Instagram</a></p>
        </aside>

        <div class="studio-panel">
          <h2>Draft Support Email Locally</h2>
          <form id="contact-form">
            <div class="field">
              <label for="cf-name">Your Name</label>
              <input id="cf-name" type="text" required placeholder="Enter your name">
            </div>
            <div class="field">
              <label for="cf-email">Reply Email</label>
              <input id="cf-email" type="email" required placeholder="you@example.com">
            </div>
            <div class="field field--full">
              <label for="cf-topic">Category</label>
              <select id="cf-topic">
                <option value="Photo Joiner Seam or Layout Quirk">Photo Joiner Seam or Layout Quirk</option>
                <option value="2 Photos to PDF / ID Card Sizing">2 Photos to PDF / ID Card Sizing</option>
                <option value="Before & After Frame Issue">Before &amp; After Frame Issue</option>
                <option value="Photo & Signature Exam Preset">Photo &amp; Signature Exam Preset</option>
                <option value="72-Language Translation Fix">72-Language Translation Fix</option>
              </select>
            </div>
            <div class="field field--full">
              <label for="cf-msg">Message Details</label>
              <textarea id="cf-msg" required placeholder="Share your device, browser, layout mode, and feedback..."></textarea>
            </div>
            <div class="field--full" style="display:flex;flex-wrap:wrap;gap:10px">
              <button type="submit" class="btn-primary">Open Email Draft</button>
              <button id="btn-copy-email" type="button" class="btn-secondary" data-copy-email="{CONTACT_EMAIL}">Copy Support Email</button>
            </div>
            <div id="cf-status" hidden role="status"></div>
          </form>
        </div>
      </div>
      <script>
      (function(){{
        var f=document.getElementById("contact-form"), s=document.getElementById("cf-status");
        if(!f||!s) return;
        f.addEventListener("submit",function(e){{
          e.preventDefault();
          var n=(document.getElementById("cf-name")||{{}}).value||"";
          var em=(document.getElementById("cf-email")||{{}}).value||"";
          var tp=(document.getElementById("cf-topic")||{{}}).value||"Feedback";
          var ms=(document.getElementById("cf-msg")||{{}}).value||"";
          var mail="mailto:{CONTACT_EMAIL}?subject="+encodeURIComponent("[Join2Photos] "+tp)+"&body="+encodeURIComponent("Name: "+n+"\\nReply-To: "+em+"\\n\\n"+ms);
          s.hidden=false;
          s.innerHTML='Prepared locally inside your browser. <a href="'+mail+'">Open in Email Client</a> or send to {CONTACT_EMAIL}.';
        }});
      }})();
      </script>"""
    sanity_check_text(contact_body, "contact", is_html=True)
    write_file("contact/index.html", legal_shell("contact", "contact", "Contact Us", f'Contact Us | {en["brand_name"]}', f"Reach Akshay Pimple at {CONTACT_EMAIL} for Join2Photos support and 24-48h Worldwide replies.", contact_schema, contact_body))

    priv_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/privacy-policy/#webpage",
                "url": f"{BASE}/privacy-policy/",
                "name": f'Privacy Policy | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "How Join2Photos merges images strictly inside local HTML5 Canvas memory, plus Google Partner Sites ad cookies, GDPR, CCPA/CPRA, and COPPA.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/privacy-policy/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Join 2 Photos", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Privacy Policy", "item": f"{BASE}/privacy-policy/"},
                ],
            },
        ],
    }
    priv_body = f"""      <h1>{en["brand_name"]} Privacy &amp; Local Canvas Guarantees</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p>Personal portraits, identity-card fronts and backs, and before/after frames deserve offline security. Here is exactly how image bytes and preferences behave when you visit <code>{BASE}/</code>.</p>

      <h2>Local Browser Compositing (Expanded Breakdown)</h2>
      <div class="faq-list" style="margin-bottom:20px">
        <details class="faq-item" open>
          <summary>Image Pairs, Clipboard Pastes &amp; PDF Documents</summary>
          <p>Both Photo A and Photo B decode locally via browser File/Blob APIs and paint onto an HTML5 Canvas inside device memory. No raw uploads, cropped previews, or generated A4/ID PDFs are transmitted to our hosting servers or stored in cloud buckets.</p>
        </details>
        <details class="faq-item" open>
          <summary>Theme &amp; Language Navigation Preferences</summary>
          <p>Switching between Light Daylight mode and Dark mode saves one tiny boolean key in your own browser <code>localStorage</code>. Changing languages navigates directly to static localized folders without tracking profiles.</p>
        </details>
        <details class="faq-item" open>
          <summary>Google AdSense &amp; Third-Party Cookies</summary>
          <p>Third-party vendors, including Google, use cookies (such as the DoubleClick cookie) to serve ads based on a visitor's prior visits to this site or other sites across the web. Review how Google handles partner data at <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">https://policies.google.com/technologies/partner-sites</a> and adjust ad personalization anytime via <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>.</p>
        </details>
      </div>

      <h2>Regional Rights Summary (GDPR, CCPA/CPRA &amp; COPPA)</h2>
      <div class="clause-grid">
        <div class="clause-box">
          <h3>EEA / UK GDPR &amp; Direct Email Control</h3>
          <p>We store zero account databases. Visitors in the EEA or UK control ad-cookie consent natively in browser/consent tools and may email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> to erase any optional support threads.</p>
        </div>
        <div class="clause-box">
          <h3>California CCPA / CPRA &amp; Children (&lt; 13)</h3>
          <p>{en["brand_name"]} never sells or brokers personal data. Per COPPA guidelines, our photo-stitching utilities are built for general audiences and do not knowingly gather personal details from anyone under age 13.</p>
        </div>
      </div>"""
    sanity_check_text(priv_body, "privacy-policy", is_html=True)
    write_file("privacy-policy/index.html", legal_shell("privacy-policy", "", "Privacy Policy", f'Privacy Policy | {en["brand_name"]}', "Privacy guarantees covering local HTML5 Canvas image joining, Google Partner Sites disclosure, GDPR, CCPA, and COPPA.", priv_schema, priv_body))

    disc_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/disclaimer/#webpage",
                "url": f"{BASE}/disclaimer/",
                "name": f'Disclaimer | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Print margin notices, exam portal dimension limits, and independent non-affiliation disclosure for Join2Photos.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/disclaimer/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Join 2 Photos", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Disclaimer", "item": f"{BASE}/disclaimer/"},
                ],
            },
        ],
    }
    disc_body = f"""      <h1>Studio Print, Scan &amp; Portal Disclaimer</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) supplies client-side canvas merging, PDF layout, and file optimization utilities free of charge.</p>

      <div class="clause-grid">
        <div class="clause-box">
          <h3>ID &amp; Print Margin Verification</h3>
          <p>Desktop and shop printers apply hardware margins or "fit-to-page" scaling unless set to <em>Actual Size (100%)</em>. Always verify physical dimensions before cutting laminated ID cards or submitting scanned A4 forms.</p>
        </div>
        <div class="clause-box">
          <h3>Exam Signature &amp; KB Rules</h3>
          <p>Government boards update pixel width, aspect ratio, and file-size caps periodically. Inspect merged photos and signatures visually and verify file properties prior to final portal submission.</p>
        </div>
      </div>

      <h2>Independent Tool Status &amp; Non-Affiliation</h2>
      <p>{en["brand_name"]} is independently operated by Akshay Pimple and is <strong>not affiliated with, endorsed by, or partnered with Google, Apple, Microsoft, Adobe, Canva, PineTools, IMGonline, SSC, UPSC, or any passport, tax, or testing agency</strong>.</p>"""
    sanity_check_text(disc_body, "disclaimer", is_html=True)
    write_file("disclaimer/index.html", legal_shell("disclaimer", "", "Disclaimer", f'Disclaimer | {en["brand_name"]}', "Studio print notices, exam upload verification rules, and non-affiliation statement for Join2Photos.", disc_schema, disc_body))

    terms_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/terms/#webpage",
                "url": f"{BASE}/terms/",
                "name": f'Terms & Conditions | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Studio Terms of Use, creative copyright ownership, and governing law of India for Join2Photos.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/terms/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Join 2 Photos", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Terms & Conditions", "item": f"{BASE}/terms/"},
                ],
            },
        ],
    }
    terms_body = f"""      <h1>{en["brand_name"]} Terms of Use</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p>Using <strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) constitutes acceptance of these Terms alongside our <a href="/privacy-policy/">Privacy Policy</a> and <a href="/disclaimer/">Disclaimer</a>.</p>

      <div class="clause-grid">
        <div class="clause-box">
          <h3>01. Full Image Copyright Ownership</h3>
          <p>You keep 100% ownership and creative rights over every collage, before/after comparison, ID sheet, and PDF generated locally on your screen. We impose zero watermarks or commercial royalty restrictions.</p>
        </div>
        <div class="clause-box">
          <h3>02. No Mirroring or Scraping</h3>
          <p>Automated scraping, hotlinking JS/CSS modules, cloning source files into mirror portals, or illegal forgery using merged ID layouts is strictly forbidden.</p>
        </div>
        <div class="clause-box">
          <h3>03. As-Is Export Warranty</h3>
          <p>All canvas combiners and PDF encoders operate <strong>"as is"</strong> and <strong>"as available"</strong> without liability for browser memory limits, rejected uploads, or print shop variances.</p>
        </div>
        <div class="clause-box">
          <h3>04. Governing Law (India) &amp; Support</h3>
          <p>These Terms are governed under the <strong>laws of India</strong>. Worldwide user support and legal inquiries are handled via <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>
        </div>
      </div>"""
    sanity_check_text(terms_body, "terms", is_html=True)
    write_file("terms/index.html", legal_shell("terms", "", "Terms & Conditions", f'Terms & Conditions | {en["brand_name"]}', "Terms of Use, ownership guarantees, and governing law of India for Join2Photos.", terms_schema, terms_body))

    return ["about", "contact", "privacy-policy", "disclaimer", "terms"]


def build_root_files(split_slugs, legal_slugs, rendered_locales):
    write_file("CNAME", "join2photos.maharashtraboardsolutions.net\n")
    write_file("ads.txt", "google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0\n")

    robots = f"""User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

Sitemap: {BASE}/sitemap.xml
"""
    write_file("robots.txt", robots)

    llms = f"""# Join2Photos
> Free 100% client-side browser tool to join 2 photos side by side, top and bottom, into a single PDF, as a Before & After comparison, or as a Photo + Signature sheet under exact KB caps with zero server uploads.

## Core Tools
- [Join 2 Photos Studio]({BASE}/): Side by side, vertical, 2-in-1 square (1:1), and ID card front and back merging with Auto-Match Seam scaling, rounded corners, PNG/JPG/WebP, and max KB compression.
- [Combine 2 Photos to PDF]({BASE}/combine-2-photos-to-pdf/): Pure JavaScript PDF 1.4 writer supporting A4 Portrait, A4 Landscape, US Letter, and actual 85.6 x 54 mm ID Card size.
- [Before and After Photo Maker]({BASE}/before-and-after-photo-maker/): Interactive split slider preview and exportable 1:1, 4:5, and 16:9 Before/After frames with zero watermark.
- [Photo and Signature Joiner]({BASE}/photo-and-signature-joiner/): SSC/UPSC/RTPS/Passport presets with gray-paper whitener and binary-search 20 KB / 50 KB / 100 KB compression.

## Policies
- Zero server uploads: all HTML5 Canvas and PDF work runs locally in browser RAM.
- Contact: {CONTACT_EMAIL}
- Legal pages: /about/, /contact/, /privacy-policy/, /disclaimer/, /terms/
"""
    write_file("llms.txt", llms)

    sw_js = """const CACHE_NAME = "join2photos-__VER__";
const PRECACHE = [
  "/",
  "/styles.css?v=__VER__",
  "/js/canvas-engine.js?v=__VER__",
  "/js/photo-ui.js?v=__VER__",
  "/site.webmanifest"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;

  const isVersionedAsset =
    url.search.includes("v=") ||
    url.pathname.endsWith(".png") ||
    url.pathname.endsWith(".svg") ||
    url.pathname.endsWith(".ico") ||
    url.pathname.endsWith(".webmanifest");

  if (isVersionedAsset && event.request.mode !== "navigate") {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        if (cached) return cached;
        return fetch(event.request).then((res) => {
          if (res && res.status === 200) {
            const clone = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return res;
        });
      })
    );
    return;
  }

  event.respondWith(
    fetch(event.request)
      .then((res) => {
        if (res && res.status === 200) {
          const clone = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
        }
        return res;
      })
      .catch(() => caches.match(event.request))
  );
});
""".replace("__VER__", ASSET_VER)
    write_file("sw.js", sw_js)

    urls = [f"{BASE}/"]
    urls.extend(f"{BASE}/{s}/" for s in split_slugs)
    urls.extend(f"{BASE}/{s}/" for s in legal_slugs)
    for code in rendered_locales:
        if code != "en":
            urls.append(f"{BASE}/{code}/")

    url_entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{LAST_UPDATED_ISO}</lastmod></url>" for u in urls
    )
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_entries}
</urlset>
"""
    write_file("sitemap.xml", sitemap)


def render_locales(en):
    """Render valid lang/*.json locales into /<code>/index.html, skipping missing files."""
    rendered = ["en"]
    for code, href, _, is_rtl in LANGUAGES:
        if code == "en":
            continue
        loc_path = os.path.join(ROOT, "lang", f"{code}.json")
        if not os.path.isfile(loc_path):
            continue
        loc_data = dict(en)
        with open(loc_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            for k, v in loaded.items():
                if isinstance(v, str) and v.strip():
                    loc_data[k] = v
        html = render_homepage_html(code, href, is_rtl, loc_data)
        sanity_check_text(html, f"{code}/index.html", is_html=True)
        write_file(f"{code}/index.html", html)
        rendered.append(code)
    return rendered


def main():
    parser = argparse.ArgumentParser(description="Build Join2Photos static site.")
    parser.add_argument("--render-locales", action="store_true", help="Render completed locale homepages from lang/*.json.")
    args = parser.parse_args()

    en = load_en()
    home_html = render_homepage_html("en", "en", False, en)
    sanity_check_text(home_html, "index.html", is_html=True)
    write_file("index.html", home_html)

    split_slugs = build_split_pages(en)
    legal_slugs = build_legal_pages(en)

    rendered_locales = ["en"]
    if args.render_locales:
        rendered_locales = render_locales(en)

    build_root_files(split_slugs, legal_slugs, rendered_locales)
    print(
        f"Built /index.html, {len(split_slugs)} split tools, {len(legal_slugs)} legal pages, "
        f"{len(rendered_locales)} locale homepages, and root infra (v={ASSET_VER})."
    )


if __name__ == "__main__":
    main()
