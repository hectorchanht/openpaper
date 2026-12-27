#!/usr/bin/env python3
"""card_overflow_test.py - no page paints past a 320px phone (Dawn canon conv-684, No Stretch).

Renders every page of the repo tree in headless Chrome inside a 320px wide frame and fails when the
page scrolls sideways, or when text or a box reaches past the view without a scroller of its own.
Usage: python3 .smoke/card_overflow_test.py [page.html ...]     Exit: 0 pass, 1 overflow, 2 no Chrome.
"""
import glob
import html
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKERS = 3

# A frame, because headless Chrome will not open a window as narrow as 320px.
WRAPPER = """<!DOCTYPE html><meta charset="utf-8">
<iframe id="f" style="width:320px;height:640px;border:0" srcdoc="%s"></iframe><pre id="out"></pre>
<script>
document.getElementById('f').addEventListener('load', e => {
  const d = e.target.contentDocument, w = e.target.contentWindow, W = 320, bad = []
  const held = el => { for (let p = el; p && p !== d.body && p !== d.documentElement; p = p.parentElement)
    if (w.getComputedStyle(p).overflowX !== 'visible') { const r = p.getBoundingClientRect(); if (r.right <= W + 1 && r.left >= -1) return true }
    return false }
  const tw = d.createTreeWalker(d.body, NodeFilter.SHOW_TEXT), rg = d.createRange()
  let n = 0
  for (let t; (t = tw.nextNode());) {
    const p = t.parentElement
    if (!t.data.trim() || p.closest('script,style,svg,[aria-hidden=true]')) continue
    rg.selectNodeContents(t); const r = rg.getBoundingClientRect()
    if (r.width < 2) continue
    n++
    if (r.right > W + 1 && !held(p)) bad.push(p.tagName.toLowerCase() + ' to ' + Math.round(r.right) + 'px: ' + t.data.trim().slice(0, 60))
  }
  document.getElementById('out').textContent = JSON.stringify({ view: w.innerWidth, scroll: d.documentElement.scrollWidth, texts: n, bad })
})
</script>"""


def chrome():
    spec = importlib.util.spec_from_file_location("check_site", os.path.join(HERE, "check-site.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.find_chrome()


def measure(exe, page):
    with open(page, encoding="utf-8") as f:
        src = f.read()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        wrap = os.path.join(tmp, "wrap.html")
        with open(wrap, "w", encoding="utf-8") as f:
            f.write(WRAPPER % html.escape(src, quote=True))
        out = subprocess.run(
            [exe, "--headless", "--disable-gpu", "--no-sandbox", "--no-first-run", "--window-size=800,900",
             "--user-data-dir=" + os.path.join(tmp, "p"), "--virtual-time-budget=4000", "--dump-dom", "file://" + wrap],
            capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
    m = re.search(r'<pre id="out">(\{.*?\})</pre>', out, re.S)
    return json.loads(html.unescape(m.group(1))) if m else None


def main():
    exe = chrome()
    if not exe:
        print("no Chrome found: nothing was measured")
        return 2
    pages = sys.argv[1:] or [os.path.join(ROOT, "index.html")] + sorted(glob.glob(os.path.join(ROOT, "papers", "*.html")))
    failed = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for page, r in zip(pages, pool.map(lambda p: measure(exe, p), pages)):
            # an empty measurement is a failure, never a pass
            ok = bool(r) and r["view"] == 320 and r["texts"] > 10 and r["scroll"] <= 320 and not r["bad"]
            failed += not ok
            print("%s %s %s" % ("PASS" if ok else "FAIL", os.path.basename(page),
                                "not measured" if not r else "page %dpx, %d texts, %d past the view" % (r["scroll"], r["texts"], len(r["bad"]))))
            for b in (r or {}).get("bad", [])[:3]:
                print("     " + b)
    print("RESULT:", "FAIL (%d of %d pages)" % (failed, len(pages)) if failed else "PASS (%d pages)" % len(pages))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
