#!/usr/bin/env python3
"""Append-only review log: one JSON line per review, per escaped defect, and one baseline.

  reviewlog.py --log reviews/log.jsonl add --change <id> --level <low|ordinary|high> --verdict <v> --findings <n> --ran <run|read|none> [--minutes <n>] [--lesson "<text>"]
  reviewlog.py --log … escape --change <id> --what "<the defect found after merge>"
  reviewlog.py --log … baseline --defects-per-month <n|unknown> --minutes-per-change <n|unknown> --source "<who said it>"
  reviewlog.py --log … stats
  reviewlog.py --log … lessons [--last 20]

The file is opened for appending only. Nothing here rewrites, sorts or trims it.
"""
import argparse, datetime, json, os, sys

VERDICTS = ["approve", "no blocker in what was shown", "request changes", "needs a person's ruling", "stopped"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(log):
    if not os.path.exists(log):
        return []
    out = []
    for line in open(log, encoding="utf-8"):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({"kind": "unreadable"})
    return out


def append(log, rec):
    os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("logged", rec["kind"], rec.get("change", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--change", required=True); a.add_argument("--level", required=True, choices=["low", "ordinary", "high", "none"])
    a.add_argument("--verdict", required=True, choices=VERDICTS); a.add_argument("--findings", type=int, required=True)
    a.add_argument("--ran", required=True, choices=["run", "read", "none"]); a.add_argument("--minutes", type=float, help="a person's review minutes, only when given; never this agent's run time")
    a.add_argument("--lesson", default="")
    e = sub.add_parser("escape")
    e.add_argument("--change", required=True); e.add_argument("--what", required=True)
    b = sub.add_parser("baseline")
    b.add_argument("--defects-per-month", required=True); b.add_argument("--minutes-per-change", required=True)
    b.add_argument("--source", required=True)
    sub.add_parser("stats")
    ls = sub.add_parser("lessons")
    ls.add_argument("--last", type=int, default=20)
    x = ap.parse_args()
    recs = read(x.log)
    if x.cmd == "add":
        append(x.log, {"kind": "review", "ts": now(), "change": x.change, "level": x.level, "verdict": x.verdict,
                       "findings": x.findings, "ran": x.ran, "minutes": x.minutes, "lesson": x.lesson})
    elif x.cmd == "escape":
        rev = [r for r in recs if r.get("kind") == "review" and r.get("change") == x.change]
        last = rev[-1] if rev else {}
        append(x.log, {"kind": "escape", "ts": now(), "change": x.change, "what": x.what,
                       "review_level": last.get("level", "not reviewed here"), "review_verdict": last.get("verdict", "not reviewed here")})
    elif x.cmd == "baseline":
        if any(r.get("kind") == "baseline" for r in recs):
            print("baseline already recorded; the log keeps the first one")
            return 0
        append(x.log, {"kind": "baseline", "ts": now(), "defects_per_month": x.defects_per_month,
                       "minutes_per_change": x.minutes_per_change, "source": x.source})
    elif x.cmd == "lessons":
        rows = [r for r in recs if r.get("kind") == "review" and r.get("lesson")]
        esc = [r for r in recs if r.get("kind") == "escape"]
        for r in rows[-x.last:]:
            print(f"{r['ts'][:10]} {r['level']} {r['change']}: {r['lesson']}")
        for r in esc[-x.last:]:
            print(f"{r['ts'][:10]} ESCAPED after a {r.get('review_level')} review, {r['change']}: {r['what']}")
        if not rows and not esc:
            print("no lessons recorded yet")
    else:
        rev = [r for r in recs if r.get("kind") == "review"]
        esc = [r for r in recs if r.get("kind") == "escape"]
        base = next((r for r in recs if r.get("kind") == "baseline"), None)
        cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
        mins = [r["minutes"] for r in rev if r.get("minutes") is not None]
        print(f"reviews {len(rev)} · " + " · ".join(f"{v} {sum(1 for r in rev if r.get('verdict') == v)}" for v in VERDICTS))
        print("by level: " + " · ".join(f"{l} {sum(1 for r in rev if r.get('level') == l)}" for l in ["low", "ordinary", "high", "none"]))
        print(f"defects found after merge, last 30 days: {sum(1 for r in esc if r['ts'] >= cutoff) if esc or rev else 'not measured yet'}"
              + (" · by the level they were reviewed at: " + ", ".join(f"{l} {sum(1 for r in esc if r.get('review_level') == l)}" for l in ["low", "ordinary", "high", "not reviewed here"]) if esc else ""))
        print(f"reviewer minutes per change: {round(sum(mins) / len(mins), 1) if mins else 'not measured yet'} ({len(mins)} of {len(rev)} reviews timed)")
        print("baseline: " + (f"{base['defects_per_month']} defects a month, {base['minutes_per_change']} minutes a change ({base['source']}, {base['ts'][:10]})" if base else "not recorded"))
        if any(r.get("kind") == "unreadable" for r in recs):
            print("WARNING: the log holds unreadable lines; they are kept, not counted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
