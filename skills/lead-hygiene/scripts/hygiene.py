#!/usr/bin/env python3
"""Lead-list hygiene: counted, never estimated. Reads; never changes a record.

Modes
  weekly  --export <csv|->  duplicates, set-asides, stale leads, test duplicate
  fields  --export <csv|-> | --fill-table <csv>   quarterly field fill against last quarter
  mark    --group <ids> --as confirmed|namesake|not-duplicate|merged   a person's mark
  stats   the two outcome numbers and their counter-numbers from the log
  selftest

Every mode that reads a list prints JSON (default) or --md markdown. With --log the
run appends one line to the append-only log; nothing else is ever written.
Standard library only.
"""
import argparse, csv, datetime as dt, io, json, os, re, sys

DEFAULTS = {
    "top_tier": ["A"],            # tier values that count as top tier
    "new_status": ["new"],
    "contacted_status": ["contacted"],
    "top_tier_days": 14,          # the card's defaults, not a finding
    "new_days": 30,
    "contacted_days": 60,
    "cap": 25,
    "dead_below_pct": 5,
    "drop_points": 20,
    "important_fields": [],
    "placeholders": ["n/a", "na", "-", "--", "none", "null", "test", "unknown", "tbd", "?", "x"],
    "role_mailboxes": ["info", "sales", "hello", "contact", "office", "admin", "team",
                       "support", "enquiries", "inquiries", "marketing", "events", "accounts"],
    "test_duplicate": None,       # {"ids": [..]} or {"email": ".."} or {"name": "..", "company": ".."}
    "columns": {},                # our name -> the export's header, when they differ
    "reply_activity_types": ["reply", "replied", "meeting", "call held", "demo"],
}
FIELDS = ["id", "name", "company", "email", "event", "tier", "status", "created",
          "last_activity", "activity_type", "source"]
ALIASES = {
    "id": ["id", "lead id", "record id", "lead_id"],
    "name": ["name", "full name", "contact", "contact name", "full_name"],
    "company": ["company", "account", "organisation", "organization", "company name"],
    "email": ["email", "e-mail", "email address", "address"],
    "event": ["event", "campaign event", "event name"],
    "tier": ["tier", "priority", "grade", "rating"],
    "status": ["status", "lead status", "stage"],
    "created": ["created", "created date", "created at", "create date", "date created"],
    "last_activity": ["last_activity", "last activity", "last activity date", "last touched", "last contacted"],
    "activity_type": ["activity_type", "last activity type", "activity type"],
    "source": ["source", "lead source"],
}


def norm(s):
    return " ".join((s or "").strip().lower().split())


def norm_email(s):
    return "".join((s or "").split()).lower()


def date(s):
    s = (s or "").strip()
    if not s:
        return None
    for f in ("%Y-%m-%d", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return dt.datetime.strptime(s[:10], f).date()
        except ValueError:
            pass
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return "bad"


def load_settings(path):
    s = dict(DEFAULTS)
    if path and os.path.exists(path):
        with open(path) as f:
            s.update(json.load(f))
    return s


def read_csv(path):
    text = sys.stdin.read() if path == "-" else open(path, newline="", encoding="utf-8-sig").read()
    rows = list(csv.DictReader(io.StringIO(text.strip("\n"))))
    headers = list(rows[0].keys()) if rows else []
    return rows, headers


def map_columns(headers, settings):
    low = {norm(h): h for h in headers if h}
    found = {}
    for f in FIELDS:
        want = settings["columns"].get(f)
        if want and want in headers:
            found[f] = want
            continue
        for a in ALIASES.get(f, [f]):
            if norm(a) in low:
                found[f] = low[norm(a)]
                break
    return found


def get(r, cols, f):
    h = cols.get(f)
    return (r.get(h) or "").strip() if h else ""


def merge_groups(groups):
    merged = []
    for g in groups:
        s = set(g["ids"])
        kinds = set(g["why"])
        for m in merged[:]:
            if m["ids"] & s:
                s |= m["ids"]
                kinds |= m["why"]
                merged.remove(m)
        merged.append({"ids": s, "why": kinds})
    return merged


def weekly(rows, cols, settings, today):
    out = {"rows_read": len(rows), "not_run": [], "duplicate_groups": [], "set_aside": [],
           "stale_top_tier": [], "stale_new": [], "stale_contacted": [], "unreadable_dates": []}
    missing = [f for f in ("id", "email", "name", "company") if f not in cols]
    has_event = "event" in cols
    idx = {}
    for i, r in enumerate(rows):
        idx[get(r, cols, "id") or f"row{i + 2}"] = r
    rid = {id(r): k for k, r in idx.items()}

    # 1. set-asides first, then the two rules
    groups = []
    if "email" in cols:
        by_email = {}
        for r in rows:
            e = norm_email(get(r, cols, "email"))
            if e:
                by_email.setdefault(e, []).append(r)
        for e, g in by_email.items():
            if len(g) < 2:
                continue
            names = {norm(get(r, cols, "name")) for r in g}
            local = e.split("@")[0]
            if len(names) > 1:
                out["set_aside"].append({"ids": sorted(rid[id(r)] for r in g),
                                         "why": "shared address, different people" +
                                         (" (role mailbox)" if local in settings["role_mailboxes"] else "")})
            sub = {}
            for r in g:
                key = (norm(get(r, cols, "name")), norm(get(r, cols, "event")) if has_event else "")
                sub.setdefault(key, []).append(rid[id(r)])
            for (_, ev), ids in sub.items():
                if len(ids) > 1:
                    groups.append({"ids": ids, "why": {"same address"}})
            per_name = {}
            for (n, ev) in sub:
                per_name.setdefault(n, set()).add(ev)
            for n, evs in per_name.items():
                if has_event and len(evs) > 1:
                    ids = sorted(rid[id(r)] for r in g if norm(get(r, cols, "name")) == n)
                    same_ev = any(len(v) > 1 for (n2, _), v in sub.items() if n2 == n)
                    out["set_aside"].append({"ids": ids, "why": "one person, several events: one lead per event"
                                             + (" (rows for the same event among them are in the duplicate list)" if same_ev else "")})
    if "company" in cols and "name" in cols:
        by_cn = {}
        for r in rows:
            c, n = norm(get(r, cols, "company")), norm(get(r, cols, "name"))
            if c and n:
                ev = norm(get(r, cols, "event")) if has_event else ""
                by_cn.setdefault((c, n, ev), []).append(r)
        for k, g in by_cn.items():
            if len({norm_email(get(r, cols, "email")) for r in g}) > 1:
                groups.append({"ids": [rid[id(r)] for r in g],
                               "why": {"same company and name, other address: check same person or namesake"}})
    top_t = set(settings["top_tier"])
    for m in merge_groups(groups):
        ids = sorted(m["ids"], key=_k)
        tiers = [get(idx[i], cols, "tier") for i in ids if i in idx]
        dates = [d for d in (date(get(idx[i], cols, "created")) for i in ids if i in idx) if isinstance(d, dt.date)]
        out["duplicate_groups"].append({"ids": ids, "why": sorted(m["why"]),
                                        "top_tier": any(t in top_t for t in tiers),
                                        "oldest": min(dates).isoformat() if dates else None})
    out["duplicate_groups"].sort(key=lambda g: (not g["top_tier"], g["oldest"] or "9999", _k(g["ids"][0])))
    if missing:
        out["not_run"].append("duplicates partly: no column for " + ", ".join(missing))

    # 2. stale, strictly older than the threshold
    t = today
    top, new_s, cont = set(settings["top_tier"]), set(map(norm, settings["new_status"])), set(map(norm, settings["contacted_status"]))
    for need, what in (("status", "all stale lists"), ("created", "stale new leads"), ("tier", "the top-tier list")):
        if need not in cols:
            out["not_run"].append(f"{what}: no {need} column")
    if "last_activity" not in cols:
        out["not_run"].append("stale contacted leads: no last-activity column")
    for k, r in idx.items():
        st = norm(get(r, cols, "status"))
        c = date(get(r, cols, "created"))
        if st in new_s and "created" in cols and not isinstance(c, dt.date):
            out["unreadable_dates"].append(k)
        if st in new_s and isinstance(c, dt.date):
            age = (t - c).days
            if "tier" in cols and get(r, cols, "tier") in top and age > settings["top_tier_days"]:
                out["stale_top_tier"].append({"id": k, "days_new": age, "tier": get(r, cols, "tier")})
            elif age > settings["new_days"]:
                out["stale_new"].append({"id": k, "days_new": age, "tier": get(r, cols, "tier")})
        elif st in cont and "last_activity" in cols:
            la = date(get(r, cols, "last_activity"))
            if isinstance(la, dt.date) and (t - la).days > settings["contacted_days"]:
                out["stale_contacted"].append({"id": k, "days_quiet": (t - la).days, "tier": get(r, cols, "tier")})
            elif la == "bad":
                out["unreadable_dates"].append(k)
            elif la is None:
                out["stale_contacted"].append({"id": k, "days_quiet": None, "tier": get(r, cols, "tier"),
                                               "note": "contacted, no activity date"})
    for key, f in (("stale_top_tier", "days_new"), ("stale_new", "days_new"), ("stale_contacted", "days_quiet")):
        out[key].sort(key=lambda x: (x.get("tier") not in top, -(x[f] or 10 ** 6)))

    # 3. the test duplicate
    out["test_duplicate"] = canary(settings.get("test_duplicate"), out["duplicate_groups"], idx, cols)
    return out


def _k(x):
    return (0, int(x)) if str(x).isdigit() else (1, str(x))


def canary(spec, groups, idx, cols):
    if not spec:
        return {"state": "none named"}
    ids = {str(i) for i in spec.get("ids", [])}
    for g in groups:
        gi = {str(i) for i in g["ids"]}
        if ids and ids <= gi:
            return {"state": "found", "ids": sorted(gi, key=_k)}
        if not ids:
            rs = [idx[i] for i in g["ids"] if i in idx]
            if spec.get("email") and any(norm_email(get(r, cols, "email")) == norm_email(spec["email"]) for r in rs):
                return {"state": "found", "ids": g["ids"]}
            if spec.get("name") and any(norm(get(r, cols, "name")) == norm(spec["name"]) and
                                        norm(get(r, cols, "company")) == norm(spec.get("company", get(r, cols, "company")))
                                        for r in rs):
                return {"state": "found", "ids": g["ids"]}
    return {"state": "missing"}


def filled(v, placeholders):
    v = norm(v)
    return bool(v) and v not in placeholders


def fields_from_export(rows, headers, settings):
    ph = set(map(norm, settings["placeholders"]))
    n = len(rows) or 1
    return {h: round(100.0 * sum(filled(r.get(h), ph) for r in rows) / n, 1) for h in headers if h}


def fields_split(rows, headers, settings, today, days=91):
    """Fill rate for records created in the last `days` against older ones, where the export has a created date."""
    cols = map_columns(headers, settings)
    if "created" not in cols:
        return None
    recent, older = [], []
    for r in rows:
        c = date(r.get(cols["created"]))
        if isinstance(c, dt.date):
            (recent if (today - c).days <= days else older).append(r)
    if not recent or not older:
        return None
    return {"recent_n": len(recent), "older_n": len(older),
            "recent": fields_from_export(recent, headers, settings),
            "older": fields_from_export(older, headers, settings)}


def fields(this, last, settings, split=None):
    out = {"dead": [], "broken_intake": [], "fill": [], "split": split}
    imp = set(map(norm, settings["important_fields"]))
    if split:
        for f in this:
            r_, o_ = split["recent"].get(f), split["older"].get(f)
            if norm(f) in imp and r_ is not None and o_ is not None and o_ - r_ >= settings["drop_points"]:
                out.setdefault("broken_intake_recent", []).append({"field": f, "recent": r_, "older": o_,
                                                                    "change": round(r_ - o_, 1)})
    for f, pct in this.items():
        prev = last.get(f) if last else None
        d = None if prev is None else round(pct - prev, 1)
        out["fill"].append({"field": f, "this": pct, "last": prev, "change": d})
        if pct < settings["dead_below_pct"]:
            out["dead"].append({"field": f, "this": pct})
        if d is not None and norm(f) in imp and -d >= settings["drop_points"]:
            out["broken_intake"].append({"field": f, "this": pct, "last": prev, "change": d})
    out["compared"] = bool(last)
    return out


def read_fill_table(path):
    rows, headers = read_csv(path)
    hs = {norm(h): h for h in headers}
    fh = hs.get("field") or headers[0]
    th = next((hs[k] for k in ("this", "this quarter", "this_quarter", "now") if k in hs), headers[-1])
    lh = next((hs[k] for k in ("last", "last quarter", "last_quarter", "previous") if k in hs), None)
    num = lambda v: float(str(v).strip().rstrip("%")) if str(v).strip() not in ("", "-") else None
    this = {r[fh].strip(): num(r[th]) for r in rows if num(r[th]) is not None}
    last = {r[fh].strip(): num(r[lh]) for r in rows if lh and num(r[lh]) is not None} if lh else {}
    return this, last


LOG_SKIPPED = [0]


def read_log(path):
    if not path or not os.path.exists(path):
        return []
    out = []
    for line in open(path):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                LOG_SKIPPED[0] += 1
    return out


def append_log(path, entry):
    if not path:
        return
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")


def merged_in_log(log, ids):
    ids = {str(i) for i in ids}
    return any(e.get("kind") == "mark" and e.get("as") == "merged" and ids <= {str(i) for i in e.get("ids", [])}
               for e in log)


def outcome(out, log, today):
    prev = next((e for e in reversed(log) if e.get("kind") == "weekly"), None)
    tw = len(out["stale_top_tier"])
    do = len(out["duplicate_groups"])
    res = {"top_tier_waiting": tw, "duplicates_open": do,
           "baseline": prev is None,
           "change_top_tier_waiting": None if prev is None else tw - prev.get("top_tier_waiting", 0),
           "change_duplicates_open": None if prev is None else do - prev.get("duplicates_open", 0),
           "since": None if prev is None else prev.get("date")}
    # counter-number, stale side: of the leads that left the stale list since the last run,
    # how many by a reply or meeting against a logged touch only
    if prev is not None:
        now_ids = {x["id"] for k in ("stale_top_tier", "stale_new", "stale_contacted") for x in out[k]}
        left = [i for i in prev.get("stale_ids", []) if i not in now_ids]
        res["left_stale"] = len(left)
        res["left_by_reply"] = out.get("_left_by_reply", {}).get("reply")
        res["left_by_touch_only"] = out.get("_left_by_reply", {}).get("touch")
        if res["left_by_reply"] is None:
            res["left_counter"] = "not measurable: the export has no activity-type column"
    return res


def left_by_kind(prev_ids, rows, cols, settings):
    if "activity_type" not in cols:
        return {}
    reply = set(map(norm, settings["reply_activity_types"]))
    c = {"reply": 0, "touch": 0}
    ids = set(prev_ids)
    for r in rows:
        if get(r, cols, "id") in ids:
            c["reply" if norm(get(r, cols, "activity_type")) in reply else "touch"] += 1
    return c


def precision(log):
    marks = {}
    for e in log:
        if e.get("kind") == "mark":
            marks[",".join(sorted(map(str, e["ids"]), key=_k))] = e["as"]
    reviewed = [v for v in marks.values() if v in ("confirmed", "namesake", "not-duplicate", "merged")]
    confirmed = sum(v in ("confirmed", "merged") for v in reviewed)
    listed = set()
    for e in log:
        if e.get("kind") == "weekly":
            listed |= {",".join(sorted(map(str, g), key=_k)) for g in e.get("groups", [])}
    return {"reviewed": len(reviewed), "confirmed": confirmed,
            "unreviewed": len(listed - set(marks)),
            "flag_precision_pct": round(100.0 * confirmed / len(reviewed), 1) if reviewed else None}


def cap_list(lst, cap):
    return lst[:cap], max(0, len(lst) - cap)


def md_weekly(out, oc, prec, settings, today):
    L = [f"# Lead-list check, {today.isoformat()}", ""]
    td = out["test_duplicate"]
    if td["state"] == "missing":
        L.append("**The check is broken this week:** the known test duplicate is missing and no merge of it "
                 "is recorded. The duplicate list below cannot be trusted until a person looks.")
    n = len(out["stale_top_tier"])
    L.append(f"**Act on this week:** {n} top-tier lead(s) still new past {settings['top_tier_days']} days"
             + (", listed first." if n else "."))
    if oc["baseline"]:
        L.append(f"Top-tier waiting: {oc['top_tier_waiting']} · duplicate groups open: {oc['duplicates_open']} "
                 "(first run: this is the baseline).")
    else:
        L.append(f"Top-tier waiting: {oc['top_tier_waiting']} ({oc['change_top_tier_waiting']:+d} since {oc['since']}) · "
                 f"duplicate groups open: {oc['duplicates_open']} ({oc['change_duplicates_open']:+d}).")
    if out["not_run"]:
        L.append("Not checked: " + "; ".join(out["not_run"]) + ".")
    if out["unreadable_dates"]:
        L.append(f"Left out of the stale lists, date not readable: {len(out['unreadable_dates'])} row(s) ("
                 + ", ".join(map(str, out["unreadable_dates"][:10])) + ").")
    if LOG_SKIPPED[0]:
        L.append(f"Log lines that could not be read and were skipped: {LOG_SKIPPED[0]}.")
    L.append("")
    cap = settings["cap"]
    for key, title, f, act in (("stale_top_tier", "Top-tier leads still new", "days_new", "a person decides who calls it"),
                               ("stale_new", "Other leads still new", "days_new", "a person assigns it or re-verifies it"),
                               ("stale_contacted", "Contacted, no activity since", "days_quiet", "stop sending or re-verify")):
        shown, rest = cap_list(out[key], cap)
        L.append(f"## {title} ({len(out[key])})")
        if key == "stale_contacted" and any("last-activity" in x for x in out["not_run"]):
            L.append("Not checked: no last-activity column.")
        for x in shown:
            L.append(f"- {x['id']} · tier {x.get('tier') or '?'} · {x[f] if x[f] is not None else 'no date'} days · {act}")
        if rest:
            L.append(f"- and {rest} more: next week's batch")
        L.append("")
    shown, rest = cap_list(out["duplicate_groups"], cap)
    L.append(f"## Duplicate groups ({len(out['duplicate_groups'])}) — a person merges; a merge may not be undoable, take a snapshot first")
    for g in shown:
        L.append(f"- {', '.join(map(str, g['ids']))} · {'; '.join(g['why'])}")
    if rest:
        L.append(f"- and {rest} more: next week's batch")
    L.append("")
    L.append(f"## Set aside, not duplicates ({len(out['set_aside'])})")
    kinds = {}
    for s in out["set_aside"]:
        kinds.setdefault(s["why"], []).append(s["ids"])
    for why, gs in kinds.items():
        L.append(f"- {len(gs)} × {why}: " + "; ".join(", ".join(map(str, g)) for g in gs[:cap]))
    L.append("")
    L.append(f"Test duplicate: {td['state']}" + (f" ({', '.join(map(str, td['ids']))})" if td.get("ids") else "")
             + " — it shows the rules ran, not that nothing was missed.")
    if prec["reviewed"]:
        L.append(f"Flag precision: {prec['confirmed']} of {prec['reviewed']} reviewed groups confirmed "
                 f"({prec['flag_precision_pct']}%); {prec['unreviewed']} listed groups not reviewed.")
    else:
        L.append("Flag precision: not measured yet (no group marked by a person).")
    if not oc["baseline"]:
        if oc.get("left_counter"):
            L.append(f"Left the stale lists since {oc['since']}: {oc['left_stale']}; by a reply or a logged touch: {oc['left_counter']}.")
        else:
            L.append(f"Left the stale lists since {oc['since']}: {oc['left_stale']} ({oc['left_by_reply']} by a reply or meeting, "
                     f"{oc['left_by_touch_only']} by a logged touch only).")
    d = settings
    L.append(f"Thresholds: top tier {d['top_tier_days']} days new, any lead {d['new_days']}, contacted {d['contacted_days']} quiet "
             + ("(the defaults, not a finding)." if (d['top_tier_days'], d['new_days'], d['contacted_days']) == (14, 30, 60) else "(the business's own)."))
    L.append("Nothing was merged, assigned, changed or deleted: a person does that, in the business's own system.")
    return "\n".join(L)


def md_fields(fo, settings, today):
    L = [f"# Field fill, {today.isoformat()}", ""]
    if fo["broken_intake"]:
        L.append("**Act on this quarter:** broken intake on " + ", ".join(
            f"{x['field']} ({x['last']}% → {x['this']}%, {x['change']:+} points)" for x in fo["broken_intake"]) + ".")
    else:
        L.append("**Act on this quarter:** no broken intake found" + ("" if fo["compared"] else
                 " (no last quarter to compare: this audit is the baseline)") + ".")
    if fo.get("broken_intake_recent"):
        sp = fo["split"]
        L.append(f"Records created in the last 91 days ({sp['recent_n']}) against older ones ({sp['older_n']}): "
                 + ", ".join(f"{x['field']} {x['older']}% → {x['recent']}%" for x in fo["broken_intake_recent"])
                 + " — new records arrive emptier: an intake is likely broken now.")
    if fo["dead"]:
        L.append("Dead fields (under %s%% filled): " % settings["dead_below_pct"] + ", ".join(
            f"{x['field']} ({x['this']}%)" for x in fo["dead"]) + ". A person decides whether to remove them.")
    if not settings["important_fields"]:
        L.append("No important fields named: a drop is reported, never called a broken intake.")
    L.append("")
    sp = fo.get("split")
    L.append("| field | last | this | change |" + (" created last 91 days | older |" if sp else ""))
    L.append("|---|---|---|---|" + ("---|---|" if sp else ""))
    for x in fo["fill"]:
        L.append(f"| {x['field']} | {'' if x['last'] is None else x['last']} | {x['this']} | {'' if x['change'] is None else x['change']} |"
                 + (f" {sp['recent'].get(x['field'], '')} | {sp['older'].get(x['field'], '')} |" if sp else ""))
    L.append("")
    L.append("Placeholder values (" + ", ".join(settings["placeholders"][:6]) + ", …) count as empty.")
    return "\n".join(L)


def selftest():
    rows = [
        "id,name,company,email,event,tier,status,created,last_activity,source",
        "1,Ann Lee,North Co,ann@north.example.com,Fair,A,new,2026-11-01,,form",
        "2,Ann Lee,North Co,ann@north.example.com,Webinar,A,new,2026-11-01,,form",
        "3,Bo Kim,East Co,bo@east.example.com,,B,new,2026-10-01,,form",
        "4,Bo  Kim,East Co,b.kim@eastmail.example.com,,B,new,2026-12-10,,form",
        "5,Cy Dunn,West Co, CY@west.example.com ,,C,contacted,2026-07-01,2026-08-01,form",
        "6,Cy Dunn,West Co,cy@west.example.com,,C,new,2026-12-12,,form",
        "7,Di Roe,South Co,info@south.example.com,,B,contacted,2026-11-01,2026-12-01,form",
        "8,Ed Fox,South Co,info@south.example.com,,B,new,2026-12-01,,form",
        "9,Bo Kim,Other Co,bo@other.example.com,,B,new,2026-12-10,,form",
        "10,Gil Ray,Ray Co,gil@ray.example.com,,B,new,someday,,form",
    ]
    r = list(csv.DictReader(io.StringIO("\n".join(rows))))
    s = dict(DEFAULTS)
    s["test_duplicate"] = {"ids": [3, 4]}
    cols = map_columns(list(r[0].keys()), s)
    o = weekly(r, cols, s, dt.date(2026, 12, 14))
    assert [g["ids"] for g in o["duplicate_groups"]] == [["5", "6"], ["3", "4"]], o["duplicate_groups"]
    sa = {s_["why"]: s_["ids"] for s_ in o["set_aside"]}
    assert sa["one person, several events: one lead per event"] == ["1", "2"], sa
    assert sa["shared address, different people (role mailbox)"] == ["7", "8"], sa
    assert [x["id"] for x in o["stale_top_tier"]] == ["1", "2"], o["stale_top_tier"]
    assert [x["id"] for x in o["stale_new"]] == ["3"], o["stale_new"]
    assert [x["id"] for x in o["stale_contacted"]] == ["5"], o["stale_contacted"]
    assert o["test_duplicate"]["state"] == "found"
    assert o["unreadable_dates"] == ["10"], o["unreadable_dates"]
    s["test_duplicate"] = {"ids": [98, 99]}
    assert weekly(r, cols, s, dt.date(2026, 12, 14))["test_duplicate"]["state"] == "missing"
    fo = fields({"source": 60.0, "fax": 2.0, "tier": 90.0}, {"source": 85.0, "fax": 3.0, "tier": 91.0},
                dict(DEFAULTS, important_fields=["source", "tier"]))
    assert [x["field"] for x in fo["dead"]] == ["fax"] and [x["field"] for x in fo["broken_intake"]] == ["source"], fo
    ph = fields_from_export([{"a": "n/a"}, {"a": "x1"}, {"a": " "}, {"a": "Unknown"}], ["a"], DEFAULTS)
    assert ph == {"a": 25.0}, ph
    hdr = ["id", "created", "source"]
    rr = [{"id": "1", "created": "2026-12-01", "source": ""}, {"id": "2", "created": "2026-12-05", "source": "n/a"},
          {"id": "3", "created": "2026-03-01", "source": "form"}, {"id": "4", "created": "2026-02-01", "source": "ad"}]
    sp = fields_split(rr, hdr, DEFAULTS, dt.date(2026, 12, 14))
    assert sp["recent"]["source"] == 0.0 and sp["older"]["source"] == 100.0, sp
    fo2 = fields(fields_from_export(rr, hdr, DEFAULTS), None, dict(DEFAULTS, important_fields=["source"]), sp)
    assert [x["field"] for x in fo2["broken_intake_recent"]] == ["source"], fo2
    print("SELFTEST-OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["weekly", "fields", "mark", "stats", "selftest"])
    ap.add_argument("--export")
    ap.add_argument("--fill-table")
    ap.add_argument("--last-export")
    ap.add_argument("--settings")
    ap.add_argument("--log")
    ap.add_argument("--today")
    ap.add_argument("--group")
    ap.add_argument("--as", dest="as_")
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args()
    if a.mode == "selftest":
        return selftest()
    s = load_settings(a.settings)
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    log = read_log(a.log)
    if a.mode == "mark":
        if not a.group or a.as_ not in ("confirmed", "namesake", "not-duplicate", "merged"):
            sys.exit("mark needs --group <id,id> and --as confirmed|namesake|not-duplicate|merged")
        e = {"kind": "mark", "date": today.isoformat(), "ids": sorted(a.group.split(","), key=_k), "as": a.as_}
        append_log(a.log, e)
        print(json.dumps(e))
        return
    if a.mode == "stats":
        weeks = [e for e in log if e.get("kind") == "weekly"]
        print(json.dumps({"runs": len(weeks), "last": weeks[-1] if weeks else None, "precision": precision(log),
                          "quarters": [e for e in log if e.get("kind") == "fields"][-2:]}, indent=1))
        return
    if a.mode == "weekly":
        if not a.export:
            sys.exit("weekly needs --export <csv file, or - for stdin>")
        rows, headers = read_csv(a.export)
        cols = map_columns(headers, s)
        out = weekly(rows, cols, s, today)
        td = out["test_duplicate"]
        if td["state"] == "missing" and s.get("test_duplicate") and merged_in_log(log, s["test_duplicate"].get("ids", [])):
            td["state"] = "merged by a person (recorded): name a new test duplicate"
        prev = next((e for e in reversed(log) if e.get("kind") == "weekly"), None)
        if prev is not None:
            now_ids = {x["id"] for k in ("stale_top_tier", "stale_new", "stale_contacted") for x in out[k]}
            out["_left_by_reply"] = left_by_kind([i for i in prev.get("stale_ids", []) if i not in now_ids], rows, cols, s)
        oc = outcome(out, log, today)
        out.pop("_left_by_reply", None)
        prec = precision(log)
        out["outcome"], out["precision"], out["columns_found"] = oc, prec, cols
        append_log(a.log, {"kind": "weekly", "date": today.isoformat(), "rows": len(rows),
                           "top_tier_waiting": oc["top_tier_waiting"], "duplicates_open": oc["duplicates_open"],
                           "groups": [g["ids"] for g in out["duplicate_groups"]],
                           "stale_ids": [x["id"] for k in ("stale_top_tier", "stale_new", "stale_contacted") for x in out[k]],
                           "test_duplicate": td["state"], "reviewed": prec["reviewed"], "confirmed": prec["confirmed"]})
        print(md_weekly(out, oc, prec, s, today) if a.md else json.dumps(out, indent=1, default=str))
        return
    if a.mode == "fields":
        if a.fill_table:
            this, last = read_fill_table(a.fill_table)
        elif a.export:
            rows, headers = read_csv(a.export)
            this, last = fields_from_export(rows, headers, s), None
            if a.last_export:
                lr, lh = read_csv(a.last_export)
                last = fields_from_export(lr, lh, s)
        else:
            sys.exit("fields needs --export <csv> (and optionally --last-export) or --fill-table <csv>")
        split = fields_split(rows, headers, s, today) if a.export and not a.fill_table else None
        if not last:
            prev = [e for e in log if e.get("kind") == "fields"]
            last = prev[-1]["fill"] if prev else None
        fo = fields(this, last, s, split)
        append_log(a.log, {"kind": "fields", "date": today.isoformat(), "fill": this,
                           "dead": [x["field"] for x in fo["dead"]], "broken_intake": [x["field"] for x in fo["broken_intake"]]})
        print(md_fields(fo, s, today) if a.md else json.dumps(fo, indent=1))


if __name__ == "__main__":
    main()
