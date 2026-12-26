#!/usr/bin/env python3
"""Counts promises and mutation targets in each public ledger and writes them to data/counts.json.

  python3 tools/update_counts.py --date YYYY-MM-DD [--report FILE]
  python3 tools/update_counts.py --only-counts BASE_DIR
  python3 tools/update_counts.py --may-merge BASE_DIR

The first form reads promises.json and mutations.json of every system in data/counts.json from the public
repositories. If no number changed it writes nothing. If any ledger cannot be read or has a shape this file does not
know, it writes nothing and exits 1, so a page never mixes new numbers with a failed read.
--report writes the pull request's text: every change, and the reasons a person must look (a number that became 0, or
fell by more than a tenth). Run tools/build.py afterwards to rebuild the pages.

The second form compares this tree with BASE_DIR (a checkout of main) and exits 1 if anything other than the counts
differs: a file other than data/counts.json and the two home pages, a character outside a counts span, a system added,
removed or relinked.

The third form answers whether this tree may go out without a person: only the counts differ from BASE_DIR, and no count
became 0 or fell by more than a tenth. It reads the numbers themselves, not the pull request's title or text.
"""
import argparse, http.client, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = "https://raw.githubusercontent.com/{repo}/main/.vicara/ledger/{name}.json"
# amate writes "current" where the other ledgers write "active"
STATES = {"active": "active", "current": "active", "retired": "retired", "candidate": "candidate"}
# A candidate that was turned down never was a promise in force. The ledger keeps its record; it is in none of the promise numbers
NOT_COUNTED = {"rejected"}
TRIES = 3
WAIT = 20  # seconds between two reads
FIELDS = ("active", "retired", "candidate", "with_target", "targets")
MAY_CHANGE = {"data/counts.json", "index.html", "ja/index.html"}
SPAN = re.compile(r"(<!--gen:counts-[a-z-]+-->).*?(<!--/gen-->)", re.S)
DROP = 0.10


class LedgerError(Exception):
    pass


def fetch(repo: str, name: str):
    """One ledger file. A server error (5xx) or a broken connection is read again, up to TRIES times in all."""
    for n in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(RAW.format(repo=repo, name=name), timeout=60) as r:
                return json.load(r)
        except (OSError, ValueError, http.client.HTTPException) as e:
            passing = e.code >= 500 if isinstance(e, urllib.error.HTTPError) else not isinstance(e, ValueError)
            if not passing or n == TRIES:
                raise LedgerError(f"{repo} {name}.json: {e}") from e
            time.sleep(WAIT)


def count(repo: str, promises, targets) -> dict:
    """The five numbers of one ledger. An unknown shape is an error, not a smaller number."""
    if not isinstance(promises, dict) or not isinstance(targets, list):
        raise LedgerError(f"{repo}: unknown ledger shape")
    n = dict.fromkeys(FIELDS, 0)
    active = set()
    for pid, p in promises.items():
        if pid.startswith("_"):
            continue
        state = p.get("state") if isinstance(p, dict) else None
        if isinstance(state, str) and state in NOT_COUNTED:
            continue
        if not isinstance(state, str) or state not in STATES:
            raise LedgerError(f"{repo} {pid}: unknown state {state!r}")
        n[STATES[state]] += 1
        if STATES[state] == "active":
            active.add(pid)
    watched = set()
    for t in targets:
        if not isinstance(t, dict):
            raise LedgerError(f"{repo}: a mutation target is not an object")
        p = t.get("promise") or []
        if not isinstance(p, str) and not (isinstance(p, list) and all(isinstance(x, str) for x in p)):
            raise LedgerError(f"{repo}: a mutation target names its promise in an unknown shape")
        watched.update([p] if isinstance(p, str) else p)
    n["with_target"] = len(active & watched)
    n["targets"] = len(targets)
    return n


def concerns(old: dict, new: dict) -> list:
    """Why a person must look before the new numbers go out."""
    out = []
    for sid, n in new.items():
        for f in FIELDS:
            a, b = old[sid][f], n[f]
            if b == a:
                continue
            if b == 0:
                out.append(f"{sid}: {f} is 0 (was {a})")
            elif b < a * (1 - DROP):
                out.append(f"{sid}: {f} fell from {a} to {b}")
    return out


def report(old: dict, new: dict, why: list) -> str:
    rows = ["The numbers below were counted again in each public ledger. Nothing else on the page changes.", "",
            "| System | Number | Before | Now |", "|---|---|---|---|"]
    rows += [f"| {sid} | {f} | {old[sid][f]:,} | {n[f]:,} |" for sid, n in new.items() for f in FIELDS if old[sid][f] != n[f]]
    rows += ["", "A person must look: " + "; ".join(why) if why else "No number became 0 or fell by more than a tenth."]
    return "\n".join(rows) + "\n"


def update(root: Path, date: str, get=fetch) -> str:
    """Write the new counts and return the report; return "" and write nothing when no number changed."""
    f = root / "data/counts.json"
    data = json.loads(f.read_text())
    old = {s["id"]: {k: s[k] for k in FIELDS} for s in data["systems"]}
    new = {s["id"]: count(s["repo"], get(s["repo"], "promises"), get(s["repo"], "mutations")) for s in data["systems"]}
    if new == old:
        return ""
    for s in data["systems"]:
        s.update(new[s["id"]])
    data["counted"] = date
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    return report(old, new, concerns(old, new))


def files(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(root).parts and "__pycache__" not in p.parts}


def blank(rel: str, body: bytes):
    """The file with its counts taken out: what must be the same on both sides."""
    text = body.decode()
    if rel != "data/counts.json":
        return SPAN.sub(r"\1\2", text)
    data = json.loads(text)
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(data.get("counted"))):
        raise ValueError("counted is not a date")
    data["counted"] = ""
    for s in data["systems"]:
        for k in FIELDS:
            if type(s[k]) is not int or s[k] < 0:
                raise ValueError(f"{s.get('id')}: {k} is not a count")
            s[k] = 0
    return data


def other_changes(base: Path, root: Path) -> list:
    a, b = files(base), files(root)
    bad = []
    for rel in sorted(a.keys() | b.keys()):
        if a.get(rel) == b.get(rel):
            continue
        if rel not in MAY_CHANGE or rel not in a or rel not in b:
            bad.append(rel)
            continue
        try:
            same = blank(rel, a[rel]) == blank(rel, b[rel])
        except (ValueError, KeyError, TypeError) as e:
            bad.append(f"{rel} ({e})")
            continue
        if not same:
            bad.append(rel)
    return bad


def table(root: Path) -> dict:
    return {s["id"]: {k: s[k] for k in FIELDS} for s in json.loads((root / "data/counts.json").read_text())["systems"]}


def stops(base: Path, root: Path) -> list:
    """Why this tree must not be merged without a person."""
    bad = other_changes(base, root)
    if bad:
        return ["changed outside the counts: " + ", ".join(bad)]
    old, new = table(base), table(root)
    return concerns(old, new) if new != old else ["no number changed"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--only-counts", type=Path, metavar="BASE_DIR")
    ap.add_argument("--may-merge", type=Path, metavar="BASE_DIR")
    a = ap.parse_args()
    if a.may_merge:
        why = stops(a.may_merge.resolve(), ROOT)
        print("A person must look: " + "; ".join(why) if why else "may be merged without a person")
        return 1 if why else 0
    if a.only_counts:
        bad = other_changes(a.only_counts.resolve(), ROOT)
        print("changed outside the counts: " + ", ".join(bad) if bad else "only the counts changed")
        return 1 if bad else 0
    if not a.date or not re.fullmatch(r"\d{4}-\d\d-\d\d", a.date):
        ap.error("--date YYYY-MM-DD is required")
    try:
        text = update(ROOT, a.date)
    except LedgerError as e:
        print(f"nothing written: {e}", file=sys.stderr)
        return 1
    if a.report:
        a.report.write_text(text)
    print(text or "no number changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
