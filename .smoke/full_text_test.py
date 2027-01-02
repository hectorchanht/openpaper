#!/usr/bin/env python3
"""full_text_test.py - the hall says the classics are filed in full, and the Dawn DB really holds them;
each page is labelled as what it is (full text or summary card).

The hall half runs anywhere. The Dawn DB half needs the vault (DAWN_VAULT, default ~/dawn-vault) and is
skipped by name where there is none, as in CI.
Usage: python3 .smoke/full_text_test.py
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT = os.environ.get("DAWN_VAULT") or os.path.expanduser("~/dawn-vault")
SHELF = os.path.join(VAULT, "📖 經典原文")
DIGITS = "一二三四五六七八九"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def chinese(n):
    tens, ones = divmod(n, 10)
    return ("" if tens < 2 else DIGITS[tens - 1]) + ("十" if tens else "") + (DIGITS[ones - 1] if ones else "")


class Hall(unittest.TestCase):
    def test_hall_says_the_tao_te_ching_is_filed_in_both_languages(self):
        text = json.loads(re.search(r"^var I18N = (\{.*\});$", read(os.path.join(ROOT, "index.html")), re.M).group(1))
        for lang, title, owed in (("en", "Tao Te Ching", "owed"), ("zh", "《道德經》", "欠")):
            for key in ("status", "aboutB"):
                with self.subTest(lang, key=key):
                    self.assertIn(title, text[lang][key])
                    self.assertNotIn(owed, text[lang][key])


class Labels(unittest.TestCase):
    """A page says "full text" only when it is one, and Paper 1 claims no more than its evidence."""

    def slugs(self, name):
        line = re.search(r"^var %s = \[(.*)\];$" % name, read(os.path.join(ROOT, "index.html")), re.M).group(1)
        return re.findall(r'slug:"([^"]+)"', line)

    def filed(self, page):
        return re.findall(r'filed:"([^"]*)"', page)

    def test_pack_pages_are_labelled_summary_cards(self):
        self.assertEqual(len(self.slugs("PACK")), 8)
        for slug in self.slugs("PACK"):
            with self.subTest(slug):
                page = read(os.path.join(ROOT, "papers", slug + ".html"))
                en, zh = self.filed(page)
                self.assertIn("Summary card", en)
                self.assertIn("提要卡", zh)
                self.assertNotIn("Full text", en)
                self.assertNotIn("全文卡", page)

    def test_dawn_papers_are_long_enough_to_be_full_texts(self):
        for slug in self.slugs("DAWN"):
            with self.subTest(slug):
                page = read(os.path.join(ROOT, "papers", slug + ".html"))
                body = re.sub(r"<[^>]+>", "", re.search(r'<article class="full">(.*?)</article>', page, re.S).group(1))
                self.assertGreater(len(body), 9000)
                self.assertRegex(self.filed(page)[0], "as filed in the Dawn DB")

    def test_hall_cards_link_to_a_summary_card_or_a_full_text(self):
        hall = read(os.path.join(ROOT, "index.html"))
        self.assertIn('groupKey === "groupPack" ? "readCard" : "read"', hall)
        text = json.loads(re.search(r"^var I18N = (\{.*\});$", hall, re.M).group(1))
        self.assertIn("summary card", text["en"]["readCard"])
        self.assertIn("提要卡", text["zh"]["readCard"])

    def test_paper_1_shows_its_misses_and_stays_in_verification(self):
        page = read(os.path.join(ROOT, "papers", "auto-grading-lifecycle.html"))
        box = re.search(r'id="evidence">(.*?)</section>', page, re.S).group(1)
        for fact in ("dry run", "0 of 49", "4 of 35", "Not tested yet", "stays 查證中"):
            self.assertIn(fact, box)
        rows = {r[0]: r[1:] for r in (re.findall(r"<td>(.*?)</td>", tr) for tr in re.findall(r"<tr>(.*?)</tr>", box)) if r}
        self.assertEqual(rows["Handpicks it would promote"], ["0 of 49", "0 of 49", "0 of 49"])
        self.assertEqual(rows["Demotions that hold a GOLD ruling"], ["4 of 35", "0 of 16", "0 of 12"])
        self.assertEqual(rows["Canon files cited by another canon file"], ["13 of 100", "82 of 101", "83 of 102"])
        self.assertEqual(rows["Promoted notes"][0], "4 of 10")
        self.assertEqual(rows["Demoted standing files"][0], "4 of 7")
        self.assertEqual([rows[k][0] for k in ("Notes it still promoted", "Notes that say they are temporary", "Canon that says it is standing")],
                         ["4 of 11", "8 of 9", "5 of 6"])
        self.assertIn("caught only 1 of 8 wrong promotions", box)
        self.assertNotIn("should stay fixed", box)
        self.assertIn("never fed in as a signal", box)
        self.assertIn("has not survived review yet", box)
        self.assertIn("zero by rule", box)
        self.assertRegex(page, r'class="status"[^>]*>[^<]*查證中')
        text = json.loads(re.search(r"^var I18N = (\{.*\});$", read(os.path.join(ROOT, "index.html")), re.M).group(1))
        for lang in ("en", "zh"):
            self.assertIn("#evidence", text[lang]["status"])
            self.assertIn("49", text[lang]["status"])


@unittest.skipUnless(os.path.isdir(VAULT), "no Dawn DB on this machine: %s" % VAULT)
class DawnDB(unittest.TestCase):
    def test_chinese_text_has_all_81_chapters(self):
        parts = re.split(r"^## 第(.+)章$", read(os.path.join(SHELF, "道德經 · 老子（原文）.md")), flags=re.M)
        self.assertEqual(parts[1::2], [chinese(n) for n in range(1, 82)])
        bodies = [re.sub(r"^#.*$", "", b, flags=re.M) for b in parts[2::2]]
        sizes = [len(re.findall(r"[\u3400-\u9fff]", b)) for b in bodies]
        self.assertGreaterEqual(min(sizes), 21)  # chapter 40, the shortest
        self.assertEqual(sum(sizes), 5285)
        for n, line in ((1, "道可道，非常道"), (8, "上善若水"), (64, "千里之行，始於足下"), (81, "信言不美，美言不信")):
            self.assertIn(line, bodies[n - 1])

    def test_english_text_has_all_81_chapters(self):
        text, want = read(os.path.join(SHELF, "Tao Te Ching · James Legge（English）.txt")), 1
        for n in re.findall(r"^\s*(?:Ch\. )?(\d+)\.\s", text, re.M):
            want += int(n) == want
        self.assertEqual(want - 1, 81)
        self.assertGreater(len(text), 55000)

    def test_meditations_is_there(self):
        self.assertGreater(len(read(os.path.join(SHELF, "Meditations · Marcus Aurelius（原文）.txt"))), 300000)


if __name__ == "__main__":
    unittest.main()
