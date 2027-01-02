#!/usr/bin/env python3
"""page_behaviour_test.py - the scripts in the pages do what a reader relies on.

Serves the repo tree on localhost and drives real pages in headless Chrome: the EN/繁中 switch, the paper
cards, the theme button, the language carried between pages, and the analytics opt-out. Analytics calls are captured in the page, so nothing is sent.
Usage: python3 .smoke/page_behaviour_test.py     (fails, never skips, without Chrome)
"""
import functools
import glob
import html
import http.server
import importlib.util
import json
import os
import re
import sys
import threading
import unittest
import urllib.parse

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

spec = importlib.util.spec_from_file_location("check_site", os.path.join(HERE, "check-site.py"))
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

# Runs before the page's own scripts. `sent` holds every analytics event the page tried to send.
BEFORE = """<script>
var sent = [], errors = [];
window.addEventListener('error', function (e) { errors.push(e.message) });
window.fetch = function (u, o) { sent = sent.concat(JSON.parse(o.body).batch); return Promise.resolve(new Response('')) };
Object.defineProperty(navigator, 'sendBeacon', { value: undefined });
%s
</script>"""
AFTER = """<pre id="probe"></pre><script>
var probe = (function () { %s })();
Promise.resolve(probe).then(function (value) {
  document.getElementById('probe').textContent = JSON.stringify({ value: value, errors: errors });
});
</script>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    scripts = ("", "")

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if not path.endswith(".html"):
            return super().do_GET()
        with open(os.path.join(ROOT, path.lstrip("/")), encoding="utf-8") as f:
            doc = f.read()
        doc = doc.replace("<head>", "<head>" + BEFORE % self.scripts[0], 1)
        doc = doc.replace("</body>", AFTER % self.scripts[1] + "</body>", 1)
        body = doc.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class PageBehaviour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chrome = site.find_chrome()
        if not cls.chrome:
            raise RuntimeError("no Chrome found: nothing was tested")
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_page(self, page, after, before=""):
        """Load a page with `before` run first and `after` run last; return what `after` returned."""
        Handler.scripts = (before, after)
        dom = site.render("http://127.0.0.1:%d/%s" % (self.server.server_port, page), self.chrome)
        m = re.search(r'<pre id="probe">(\{.*?\})</pre>', dom or "", re.S)
        self.assertTrue(m, "%s: the probe did not run" % page)
        out = json.loads(html.unescape(m.group(1)))
        self.assertEqual(out["errors"], [], page)
        return out["value"]

    SWITCH = """
      function look() { return { lang: document.documentElement.lang,
        on: [].map.call(document.querySelectorAll('.lang-switch [aria-pressed=true]'), b => b.dataset.lang),
        saved: localStorage.getItem('openpaper-lang'),
        text: (document.querySelector('[data-i18n=goalT]') || document.querySelector('[data-back]')).textContent } }
      function press(l) { document.querySelector('.lang-switch [data-lang=' + l + ']').click(); return look() }
      """

    def test_hall_switches_language_and_remembers_it(self):
        r = self.run_page("index.html", self.SWITCH + "return [look(), press('zh'), press('en')]")
        self.assertEqual([(s["lang"], s["on"], s["saved"]) for s in r],
                         [("en", ["en"], None), ("zh-Hant", ["zh"], "zh"), ("en", ["en"], "en")])
        self.assertNotEqual(r[0]["text"], r[1]["text"])
        self.assertEqual(r[0]["text"], r[2]["text"])

    def test_hall_opens_in_the_saved_language(self):
        for saved, want in (("zh", "zh-Hant"), ("en", "en"), ("junk", "en")):
            with self.subTest(saved):
                r = self.run_page("index.html", self.SWITCH + "return look()",
                                  "localStorage.setItem('openpaper-lang', '%s')" % saved)
                self.assertEqual(r["lang"], want)

    def test_hall_works_when_storage_is_blocked(self):
        r = self.run_page("index.html", """document.querySelector('.lang-switch [data-lang=zh]').click();
            return [document.documentElement.lang, document.querySelectorAll('.paper').length]""",
                          "Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked') } })")
        self.assertEqual(r[0], "zh-Hant")
        self.assertGreater(r[1], 0)

    def test_every_label_exists_in_both_languages(self):
        r = self.run_page("index.html", """return { en: Object.keys(I18N.en).sort(), zh: Object.keys(I18N.zh).sort(),
            empty: ['en', 'zh'].flatMap(l => Object.keys(I18N[l]).filter(k => !I18N[l][k])),
            used: [].map.call(document.querySelectorAll('[data-i18n]'), e => e.dataset.i18n) }""")
        self.assertEqual(r["en"], r["zh"])
        self.assertEqual(r["empty"], [])
        self.assertTrue(r["used"])
        self.assertEqual(set(r["used"]) - set(r["en"]), set())

    def test_hall_has_one_card_per_paper_page(self):
        cards = self.run_page("index.html", """return [].map.call(document.querySelectorAll('.paper'), c => ({
            title: c.querySelector('h3 a').getAttribute('href'), read: c.querySelector('.read').getAttribute('href'),
            texts: [].map.call(c.querySelectorAll('h3, .status, p, .read, .kicker span'), e => e.textContent) }))""")
        files = ["/papers/" + os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "papers", "*.html"))]
        self.assertEqual(sorted(c["title"] for c in cards), sorted(files))
        for c in cards:
            with self.subTest(c["title"]):
                self.assertEqual(c["title"], c["read"])
                self.assertTrue(all(t.strip() and "undefined" not in t for t in c["texts"]), c["texts"])

    def test_card_never_claims_a_different_review_status_than_its_paper(self):
        cards = self.run_page("index.html", "return DAWN.concat(PACK).map(p => [p.slug, p.se + ' ' + p.sz, p.sc])")
        for slug, status, style in cards:
            with self.subTest(slug):
                with open(os.path.join(ROOT, "papers", slug + ".html"), encoding="utf-8") as f:
                    page = re.search(r'class="status[^"]*"[^>]*>(.*?)</span>', f.read(), re.S)
                self.assertTrue(page, "the paper page shows no status")
                for word in ("preprint", "已刊登", "查證中"):
                    self.assertEqual(word in status, word in page.group(1), word)
                self.assertEqual(style == "peer", "已刊登" in status)

    def test_every_paper_page_switches_its_labels(self):
        for path in sorted(glob.glob(os.path.join(ROOT, "papers", "*.html"))):
            page = "papers/" + os.path.basename(path)
            with self.subTest(page):
                first, zh, en = self.run_page(page, self.SWITCH + "return [look(), press('zh'), press('en')]")
                self.assertIn(first, (dict(zh), dict(en)))
                self.assertEqual((zh["lang"], zh["on"], zh["text"]), ("zh-Hant", ["zh"], "← 全部論文"))
                self.assertEqual((en["lang"], en["on"], en["text"]), ("en", ["en"], "← All papers"))

    # The shared language and theme scripts finish their work after load, so look then.
    LOADED = """return new Promise(done => addEventListener('load', () => setTimeout(async () => {
        const settle = () => new Promise(r => setTimeout(r, 50));
        done(await (async () => { %s })()) }, 50)))"""

    def test_language_picked_in_the_hall_is_saved_for_every_dawn_page(self):
        r = self.run_page("index.html", self.SWITCH + self.LOADED % """press('zh'); await settle();
            return localStorage.getItem('dawn-lang')""")
        self.assertEqual(r, "zh")

    def test_pages_open_in_the_language_the_reader_came_with(self):
        look = self.SWITCH + self.LOADED % "return look()"
        for page in ("index.html", "papers/cold-gas-giant.html", "papers/auto-grading-lifecycle.html"):
            for saved, query, want in (("zh", "", "zh-Hant"), ("en", "", "en"), ("en", "?lang=zh", "zh-Hant"),
                                       ("zh", "?lang=en", "en")):
                with self.subTest(page, saved=saved, query=query):
                    r = self.run_page(page + query, look, "localStorage.setItem('dawn-lang', '%s')" % saved)
                    self.assertEqual((r["lang"], r["on"]), (want, [want[:2]]))

    THEME = """function look() { return [document.documentElement.dataset.theme, localStorage.getItem('dawn-theme'),
            document.querySelector('meta[name=theme-color]').content] }"""

    def test_theme_opens_as_saved_and_dark_otherwise(self):
        for page in ("index.html", "papers/cold-gas-giant.html"):
            for saved, want in (("light", ("light", "#f6f1e6")), ("dark", ("dark", "#0a0a0b")), ("junk", ("dark", "#0a0a0b"))):
                with self.subTest(page, saved=saved):
                    r = self.run_page(page, self.THEME + "return look()", "localStorage.setItem('dawn-theme', '%s')" % saved)
                    self.assertEqual((r[0], r[2]), want)

    def test_theme_button_switches_and_remembers(self):
        for page in ("index.html", "papers/cold-gas-giant.html"):
            with self.subTest(page):
                r = self.run_page(page, self.THEME + self.LOADED % """const b = document.querySelector('[data-theme-toggle]');
                    b.click(); const one = look(); b.click(); return [one, look()]""")
                self.assertEqual(r, [["light", "light", "#f6f1e6"], ["dark", "dark", "#0a0a0b"]])

    ANALYTICS = """DA.flush(); return { events: sent, enabled: DA._state.enabled,
        anon: localStorage.getItem('dawn-anon-id') }"""

    def test_analytics_sends_a_pageview_with_no_personal_fields(self):
        r = self.run_page("index.html", self.ANALYTICS)
        self.assertEqual([e["event"] for e in r["events"]], ["session_start", "pageview"])
        self.assertEqual({e["distinct_id"] for e in r["events"]}, {r["anon"]})
        allowed = {"game", "product_type", "game_version", "lang", "session_id", "is_returning", "platform",
                   "$lib", "$lib_version", "page"}
        for e in r["events"]:
            self.assertEqual(set(e["properties"]) - allowed, set())
            self.assertEqual(e["properties"]["game"], "openpaper")

    def test_analytics_is_silent_after_opt_out_or_do_not_track(self):
        for name, before in (("opt-out", "localStorage.setItem('dawn-analytics-off', '1')"),
                             ("do not track", "Object.defineProperty(navigator, 'doNotTrack', { value: '1' })")):
            with self.subTest(name):
                r = self.run_page("index.html", "DA.track('x');" + self.ANALYTICS, before)
                self.assertEqual(r, {"events": [], "enabled": False, "anon": None})

    def test_outbound_click_sends_only_the_host(self):
        r = self.run_page("index.html", """DA.flush(); var before = sent.length;
            document.addEventListener('click', e => e.preventDefault());
            ['https://example.org/private?q=secret', '/papers/cold-gas-giant'].forEach(function (h) {
              var a = document.createElement('a'); a.href = h; document.body.appendChild(a); a.click() });
            DA.flush(); return sent.slice(before).map(e => [e.event, e.properties.dest, JSON.stringify(e).includes('secret')])""")
        self.assertEqual(r, [["outbound", "example.org", False]])

    # Known bug (found 2027-01-01): endSession() turns sending off before it flushes, so session_end, and
    # everything queued since the last 5s flush, is never sent. Fixed = "unexpected success": drop the decorator.
    @unittest.expectedFailure
    def test_leaving_the_page_sends_what_is_queued(self):
        r = self.run_page("index.html", """window.dispatchEvent(new Event('pagehide'));
            return sent.map(e => e.event)""")
        self.assertEqual(r, ["session_start", "pageview", "session_end"])

    def test_opting_out_mid_visit_stops_events_and_forgets_the_id(self):
        r = self.run_page("index.html", """DA.flush(); DA.setOptOut(true); var before = sent.length;
            DA.track('after'); DA.flush();
            return { last: sent[before - 1].event, more: sent.length - before,
                     anon: localStorage.getItem('dawn-anon-id'), off: localStorage.getItem('dawn-analytics-off') }""")
        self.assertEqual(r, {"last": "analytics_optout", "more": 0, "anon": None, "off": "1"})


if __name__ == "__main__":
    unittest.main()
