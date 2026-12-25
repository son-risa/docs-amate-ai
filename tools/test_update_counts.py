#!/usr/bin/env python3
"""Tests of tools/update_counts.py and the counts table. No network: python3 tools/test_update_counts.py"""
import http.client, io, json, shutil, sys, tempfile, unittest, urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build, update_counts as u

P = {"_about": "x", "A-1": {"state": "active"}, "A-2": {"state": "current"}, "A-3": {"state": "retired"}, "A-4": {"state": "candidate"}}
M = [{"promise": "A-1"}, {"promise": ["A-1", "A-3"]}, {}]
ONE = {"active": 2, "retired": 1, "candidate": 1, "with_target": 1, "targets": 3}


def tree(d: str) -> Path:
    """A copy of this repository without .git."""
    to = Path(d) / "t"
    shutil.copytree(u.ROOT, to, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    return to


def edit(f: Path, a: str, b: str) -> None:
    s = f.read_text()
    assert s.count(a) >= 1, a
    f.write_text(s.replace(a, b, 1))


class Count(unittest.TestCase):
    def test_counts_states_and_active_promises_with_a_target(self):
        self.assertEqual(u.count("r", P, M), ONE)

    def test_a_candidate_turned_down_is_in_no_promise_number(self):
        self.assertEqual(u.count("r", dict(P, **{"A-5": {"state": "rejected"}}), M + [{"promise": "A-5"}]), dict(ONE, targets=4))

    def test_unknown_shape_is_an_error(self):
        for p, m in (({"A": {"state": "odd"}}, []), ({"A": 1}, []), ([], []), ({}, {}), ({}, [1]),
                     ({"A": {"state": ["active"]}}, []), ({}, [{"promise": 1}]), ({}, [{"promise": [[]]}])):
            with self.assertRaises(u.LedgerError):
                u.count("r", p, m)


class Fetch(unittest.TestCase):
    def read(self, *answers):
        """What fetch gives when the reads answer in this order, and how many reads and waits it made."""
        with mock.patch.object(u.urllib.request, "urlopen", side_effect=list(answers)) as o, mock.patch.object(u.time, "sleep") as s:
            try:
                got = u.fetch("r", "promises")
            except u.LedgerError:
                got = "error"
            return got, o.call_count, s.call_count

    def test_a_passing_failure_is_read_again_and_any_other_is_not(self):
        status = lambda code: urllib.error.HTTPError("u", code, "x", {}, None)
        good = lambda: io.BytesIO(b'{"a": 1}')
        self.assertEqual(self.read(status(503), good()), ({"a": 1}, 2, 1))
        self.assertEqual(self.read(urllib.error.URLError("reset"), TimeoutError(), good()), ({"a": 1}, 3, 2))
        self.assertEqual(self.read(status(503), status(503), status(503), good()), ("error", 3, 2))
        self.assertEqual(self.read(http.client.IncompleteRead(b"{"), good()), ({"a": 1}, 2, 1))
        self.assertEqual(self.read(status(404), good()), ("error", 1, 0))
        self.assertEqual(self.read(io.BytesIO(b"{"), good()), ("error", 1, 0))


class Update(unittest.TestCase):
    def test_one_failed_read_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            t = tree(d)
            before = (t / "data/counts.json").read_bytes()
            last = json.loads(before)["systems"][-1]["repo"]

            def get(repo, name):
                if repo == last:
                    raise u.LedgerError("503")
                return P if name == "promises" else M
            with self.assertRaises(u.LedgerError):
                u.update(t, "2030-01-02", get)
            self.assertEqual((t / "data/counts.json").read_bytes(), before)

    def test_same_numbers_leave_the_date_alone(self):
        with tempfile.TemporaryDirectory() as d:
            t = tree(d)
            get = lambda repo, name: P if name == "promises" else M
            self.assertIn("| amate |", u.update(t, "2030-01-02", get))
            after = (t / "data/counts.json").read_bytes()
            self.assertEqual(json.loads(after)["counted"], "2030-01-02")
            self.assertEqual(u.update(t, "2030-01-03", get), "")
            self.assertEqual((t / "data/counts.json").read_bytes(), after)

    def test_zero_and_a_large_fall_ask_for_a_person(self):
        old = {"s": dict(ONE, active=100, with_target=100, targets=100)}
        self.assertEqual(u.concerns(old, {"s": dict(old["s"], active=90, targets=101)}), [])
        self.assertEqual(len(u.concerns(old, {"s": dict(old["s"], active=89, targets=0)})), 2)
        for f in u.FIELDS:
            many = {"s": dict.fromkeys(u.FIELDS, 100)}
            for now in (0, 50, 89):
                self.assertEqual(len(u.concerns(many, {"s": dict(many["s"], **{f: now})})), 1, (f, now))
        none = {"s": dict(ONE, retired=0, candidate=0)}
        self.assertEqual(u.concerns(none, none), [])
        self.assertIn("A person must look: s: targets is 0", u.report(old, {"s": dict(old["s"], targets=0)}, ["s: targets is 0"]))


class OnlyCounts(unittest.TestCase):
    def changed(self, *edits) -> list:
        with tempfile.TemporaryDirectory() as d:
            t = tree(d)
            for rel, a, b in edits:
                edit(t / rel, a, b)
            return u.other_changes(u.ROOT, t)

    def test_new_numbers_pass(self):
        n = json.loads((u.ROOT / "data/counts.json").read_text())["systems"][0]["targets"]
        self.assertEqual(self.changed(("data/counts.json", f'"targets": {n}', f'"targets": {n + 1}'),
                                      ("index.html", f"<td>{n:,}</td>", f"<td>{n + 1:,}</td>")), [])

    def test_anything_else_does_not(self):
        for rel, a, b in (("index.html", "Promises</th>", "Promise</th>"), ("README.md", "docs", "doc"),
                          ("data/counts.json", '"repo": "son-risa/amate"', '"repo": "x/amate"'),
                          ("data/counts.json", '"targets": ', '"targets": "x", "was": '), ("tools/build.py", "import", "import os,")):
            self.assertEqual(len(self.changed((rel, a, b))), 1, (rel, a))

    def test_an_added_or_removed_file_does_not(self):
        with tempfile.TemporaryDirectory() as d:
            t = tree(d)
            (t / "new.html").write_text("x")
            (t / "top.js").unlink()
            self.assertEqual(u.other_changes(u.ROOT, t), ["new.html", "top.js"])


class MayMerge(unittest.TestCase):
    def stops(self, field, value, *edits) -> list:
        with tempfile.TemporaryDirectory() as d:
            t = tree(d)
            f = t / "data/counts.json"
            data = json.loads(f.read_text())
            data["systems"][0][field] = value(data["systems"][0][field])
            f.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
            for e in edits:
                edit(t / e[0], *e[1:])
            return u.stops(u.ROOT, t)

    def test_a_small_change_may_go(self):
        self.assertEqual(self.stops("targets", lambda n: n + 3), [])

    def test_the_rest_waits_for_a_person(self):
        for field in u.FIELDS:
            if json.loads((u.ROOT / "data/counts.json").read_text())["systems"][0][field]:
                self.assertEqual(len(self.stops(field, lambda n: 0)), 1, field)
        self.assertEqual(len(self.stops("targets", lambda n: n // 2)), 1)
        self.assertEqual(self.stops("targets", lambda n: n), ["no number changed"])
        self.assertIn("README.md", self.stops("targets", lambda n: n + 3, ("README.md", "docs", "doc"))[0])


class Table(unittest.TestCase):
    def test_cells(self):
        self.assertEqual(build.promise_cell("en", ONE), "2 active (1 retired, 1 candidate, 4 in all)")
        self.assertEqual(build.promise_cell("ja", ONE), "有効 2（引退 1、候補 1、計 4）")
        self.assertEqual(build.promise_cell("en", dict(ONE, active=1234, retired=0, candidate=0)), "1,234 active")
        self.assertEqual(build.counted_on("en", "2026-12-08"), "December 8, 2026")
        self.assertEqual(build.counted_on("ja", "2026-12-08"), "2026 年 12 月 8 日")


if __name__ == "__main__":
    unittest.main()
