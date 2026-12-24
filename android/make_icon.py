# ऐप का आइकन बनाता है: लकड़ी का बल्ला और हरी टेनिस गेंद।  चलाएँ: python3 make_icon.py
from playwright.sync_api import sync_playwright
import os
ART = '''<defs><linearGradient id="w" x1="0" x2="1"><stop offset="0" stop-color="#f7dfa6"/><stop offset=".5" stop-color="#e9bf74"/><stop offset="1" stop-color="#c98f45"/></linearGradient>
<radialGradient id="b" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#f0ff7a"/><stop offset=".55" stop-color="#c8e02c"/><stop offset="1" stop-color="#86a013"/></radialGradient></defs>
<g transform="rotate(38 54 54)" stroke="#4a1a10" stroke-width="2.4" stroke-linejoin="round"><rect x="50.6" y="17.5" width="6.8" height="25" rx="3" fill="#1f6f73"/><path d="M51 24.5h6M51 29.5h6M51 34.5h6" stroke="#fff" stroke-width="1.5" fill="none"/>
<path d="M45.5 46q0-6 5.5-7h6q5.5 1 5.5 7v35q0 7-8.500 7t-8.500-7z" fill="url(#w)"/><path d="M54 48v36" stroke="#a86d2c" stroke-width="1.6" opacity=".7"/><path d="M46.7 55h14.600v5H46.700z" fill="#d43a26" stroke="none"/></g>
<g stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".92"><path d="M79.500 73l5 5M73 79.500l4 4M84 66l4 4"/></g>
<circle cx="67.500" cy="65" r="13" fill="url(#b)" stroke="#4a1a10" stroke-width="2.400"/><path d="M57.500 58.500q9 5.500 8.500 18.800M77.300 57q-3.500 9 2.300 14" fill="none" stroke="#fff" stroke-width="2.200" stroke-linecap="round"/>'''
BG = '<defs><linearGradient id="g" x2="0" y2="1"><stop offset="0" stop-color="#ffc94a"/><stop offset=".5" stop-color="#f58a2c"/><stop offset="1" stop-color="#d8402a"/></linearGradient></defs>'
here = os.path.dirname(os.path.abspath(__file__))
with sync_playwright() as p:
  b = p.chromium.launch(); g = b.new_page()
  def shot(svg, n, path):
    os.makedirs(os.path.dirname(path), exist_ok=True); g.set_viewport_size({'width': n, 'height': n}); g.set_content(f'<body style="margin:0;background:none">{svg}</body>'); g.screenshot(path=path, omit_background=True)
  for d, k in (('mdpi', 1), ('hdpi', 1.5), ('xhdpi', 2), ('xxhdpi', 3), ('xxxhdpi', 4)):
    shot(f'<svg width="{108*k}" height="{108*k}" viewBox="0 0 108 108" style="display:block"><g transform="translate(54 54) scale(.86) translate(-54 -53)">{ART}</g></svg>', int(108 * k), f'{here}/res/mipmap-{d}/icon_fg.png')
    shot(f'<svg width="{48*k}" height="{48*k}" viewBox="14 14 80 80" style="display:block">{BG}<rect x="16" y="16" width="76" height="76" rx="18" fill="url(#g)"/>{ART}</svg>', int(48 * k), f'{here}/res/mipmap-{d}/icon.png')
  shot(f'<svg width="512" height="512" viewBox="14 14 80 80" style="display:block">{BG}<rect x="14" y="14" width="80" height="80" fill="url(#g)"/>{ART}</svg>', 512, f'{here}/store/icon-512.png')
  b.close()
