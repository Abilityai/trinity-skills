#!/usr/bin/env python3
"""Append-only log for reputation-watch.

The log is a JSON-lines file. This script only ever opens it for appending:
it never rewrites, sorts or trims what is there.

  watchlog.py add    --log PATH --json '{"place": ..., "claim": ..., "grade": 3, ...}'
  watchlog.py event  --log PATH --kind alert|hold-set|hold-lifted --id R-12 [--note TEXT]
  watchlog.py mark   --log PATH --id R-12 --said useful|noise --by NAME
  watchlog.py claims --log PATH            # earlier claim keys and their highest grade
  watchlog.py seen   --log PATH --link URL # 1 if this link is already logged, else 0
  watchlog.py stats  --log PATH [--days 30]
"""
import argparse, json, statistics, sys
from datetime import datetime, timedelta, timezone


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    print(f"warning: line {n} is not JSON, kept as is and skipped", file=sys.stderr)
    except FileNotFoundError:
        pass
    return rows


def append(path, row):
    row.setdefault("logged_at", now())
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(row, ensure_ascii=False))


def parse_ts(s):
    if not s or s == "unknown":
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def main():
    p = argparse.ArgumentParser(description="append-only log for reputation-watch")
    p.add_argument("cmd", choices=["add", "event", "mark", "claims", "seen", "stats"])
    p.add_argument("--log", required=True)
    p.add_argument("--json")
    p.add_argument("--kind", choices=["alert", "hold-set", "hold-lifted"])
    p.add_argument("--id")
    p.add_argument("--note")
    p.add_argument("--said", choices=["useful", "noise"])
    p.add_argument("--by")
    p.add_argument("--link")
    p.add_argument("--days", type=int, default=30)
    a = p.parse_args()
    rows = read(a.log)
    findings = [r for r in rows if r.get("type") == "finding"]

    if a.cmd == "add":
        if not a.json:
            sys.exit("add needs --json")
        row = json.loads(a.json)
        row["type"] = "finding"
        row.setdefault("id", f"R-{len(findings) + 1}")
        row.setdefault("first_seen", now())
        append(a.log, row)
    elif a.cmd == "event":
        if not (a.kind and a.id):
            sys.exit("event needs --kind and --id")
        append(a.log, {"type": a.kind, "id": a.id, "at": now(), "note": a.note})
    elif a.cmd == "mark":
        if not (a.id and a.said and a.by):
            sys.exit("mark needs --id, --said and --by (who said it)")
        if a.id not in {r.get("id") for r in findings}:
            sys.exit(f"no finding {a.id} in the log")
        append(a.log, {"type": "mark", "id": a.id, "said": a.said, "by": a.by})
    elif a.cmd == "claims":
        best = {}
        for r in findings:
            k = r.get("claim")
            if k:
                best[k] = max(best.get(k, 0), int(r.get("grade") or 0))
        print(json.dumps(best, ensure_ascii=False, indent=1))
    elif a.cmd == "seen":
        print(1 if a.link and any(r.get("link") == a.link for r in findings) else 0)
    elif a.cmd == "stats":
        since = datetime.now(timezone.utc) - timedelta(days=a.days)
        by_id = {r["id"]: r for r in findings if "id" in r}
        alerts = {r["id"]: parse_ts(r.get("at")) for r in rows if r.get("type") == "alert"}
        marks = {}
        for r in rows:
            if r.get("type") == "mark":
                marks[r["id"]] = r["said"]
        hours = []
        for fid, at in alerts.items():
            f = by_id.get(fid)
            posted = parse_ts(f.get("posted_at")) if f else None
            if at and posted and at >= since:
                hours.append((at - posted).total_seconds() / 3600)
        caught = 0
        for fid, f in by_id.items():
            if int(f.get("grade") or 0) == 3 and marks.get(fid) == "useful":
                earlier_grade4 = [g for g in findings if g.get("claim") == f.get("claim")
                         and int(g.get("grade") or 0) >= 4
                         and (parse_ts(g.get("first_seen")) or since) <= (parse_ts(f.get("first_seen")) or since)]
                if not earlier_grade4:
                    caught += 1
        noise = sum(1 for fid in alerts if marks.get(fid) == "noise")
        out = {
            "hours_to_alert_median": round(statistics.median(hours), 1) if hours else "not measured yet",
            "alerts_with_post_time": len(hours),
            "caught_early": caught if marks else "not measured yet (no finding marked by a person)",
            "alerts": len(alerts),
            "alerts_marked_noise": noise,
            "alerts_marked": sum(1 for fid in alerts if fid in marks),
        }
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
