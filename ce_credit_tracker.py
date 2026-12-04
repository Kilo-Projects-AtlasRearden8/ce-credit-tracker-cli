#!/usr/bin/env python3
"""ce-credit-tracker: local-first CLI for tracking continuing-education credits."""

import argparse
import datetime as dt
import json
import os
import sys
import uuid
from pathlib import Path

DEFAULT_DATA_FILE = os.environ.get("CE_TRACKER_DATA_FILE", "ce_credits.json")


def today_iso():
    return dt.date.today().isoformat()


def parse_date(value):
    return dt.date.fromisoformat(value)


def is_expired_date(value):
    return parse_date(value) < dt.date.today()


def days_until(value):
    return (parse_date(value) - dt.date.today()).days


def load_data(path):
    if not os.path.exists(path):
        return {"licenses": {}, "credits": []}
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def save_data(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")


def new_id():
    return str(uuid.uuid4())[:8]


def cmd_init(args):
    data = load_data(args.file)
    save_data(args.file, data)
    print(f"Initialized {args.file}")


def cmd_add_license(args):
    data = load_data(args.file)
    license_id = args.id or new_id()
    if license_id in data["licenses"]:
        print(f"License {license_id} already exists", file=sys.stderr)
        return 1
    data["licenses"][license_id] = {
        "holder": args.holder,
        "number": args.number,
        "renewal_deadline": args.renewal_deadline,
        "required_hours": float(args.required_hours),
        "category_requirements": {},
    }
    save_data(args.file, data)
    print(f"Added license {license_id}")
    return 0


def cmd_add_credit(args):
    data = load_data(args.file)
    if args.license not in data["licenses"]:
        print(f"License {args.license} not found", file=sys.stderr)
        return 1
    credit = {
        "id": new_id(),
        "license_id": args.license,
        "title": args.title,
        "hours": float(args.hours),
        "category": args.category,
        "earned_date": args.earned_date,
        "expiry_date": args.expiry_date,
        "pdf_path": args.pdf or "",
        "added_at": today_iso(),
    }
    data["credits"].append(credit)
    save_data(args.file, data)
    print(f"Added credit {credit['id']} for license {args.license}")
    return 0


def credits_for(data, license_id):
    return [c for c in data["credits"] if c["license_id"] == license_id]


def total_hours(credits):
    return round(sum(float(c["hours"]) for c in credits), 2)


def hours_by_category(credits):
    totals = {}
    for c in credits:
        totals[c["category"]] = round(totals.get(c["category"], 0.0) + float(c["hours"]), 2)
    return totals


def expired_credits(credits):
    return [c for c in credits if is_expired_date(c["expiry_date"])]


def cmd_list_credits(args):
    data = load_data(args.file)
    credits = credits_for(data, args.license) if args.license else data["credits"]
    if not credits:
        print("No credits found.")
        return 0
    print(f"{'ID':<9} {'License':<12} {'Title':<30} {'Hours':<7} {'Category':<18} {'Expires':<11} {'PDF'}")
    for c in credits:
        expired = "EXPIRED" if is_expired_date(c["expiry_date"]) else ""
        print(f"{c['id']:<9} {c['license_id']:<12} {c['title'][:28]:<30} {c['hours']:<7} {c['category']:<18} {c['expiry_date']:<11} {c.get('pdf_path','')} {expired}")
    return 0


def license_summary(data, license_id):
    lic = data["licenses"][license_id]
    credits = credits_for(data, license_id)
    total = total_hours(credits)
    by_cat = hours_by_category(credits)
    expired = expired_credits(credits)
    days_left = days_until(lic["renewal_deadline"])
    return {
        "license": lic,
        "credits": credits,
        "total_hours": total,
        "by_category": by_cat,
        "required_hours": lic["required_hours"],
        "hours_left": round(max(0.0, lic["required_hours"] - total), 2),
        "expired": expired,
        "days_until_renewal": days_left,
        "renewal_overdue": days_left < 0,
    }


def cmd_summary(args):
    data = load_data(args.file)
    if args.license not in data["licenses"]:
        print(f"License {args.license} not found", file=sys.stderr)
        return 1
    s = license_summary(data, args.license)
    lic = s["license"]
    print(f"License: {args.license} ({lic['number']}) holder: {lic['holder']}")
    print(f"Renewal deadline: {lic['renewal_deadline']} ({s['days_until_renewal']} days)")
    if s["renewal_overdue"]:
        print("STATUS: RENEWAL OVERDUE")
    elif s["days_until_renewal"] <= 30:
        print("STATUS: RENEWAL DUE SOON")
    else:
        print("STATUS: OK")
    print(f"Required hours: {lic['required_hours']}, completed: {s['total_hours']}, left: {s['hours_left']}")
    print("By category:")
    for cat, hrs in s["by_category"].items():
        req = lic.get("category_requirements", {}).get(cat)
        mark = ""
        if req is not None:
            mark = f" (need {req})"
        print(f"  {cat}: {hrs} hours{mark}")
    if s["expired"]:
        print("Expired credits:")
        for c in s["expired"]:
            print(f"  {c['id']} {c['title']} expired {c['expiry_date']}")
    return 0


def cmd_expiring(args):
    data = load_data(args.file)
    threshold = int(args.days)
    results = []
    for lic_id, lic in data["licenses"].items():
        days = days_until(lic["renewal_deadline"])
        if days <= threshold:
            results.append(("license", lic_id, lic["renewal_deadline"], days))
    for c in data["credits"]:
        days = days_until(c["expiry_date"])
        if days <= threshold:
            results.append(("credit", c["id"], c["expiry_date"], days))
    results.sort(key=lambda r: r[3])
    print(f"Items expiring within {threshold} days:")
    if not results:
        print("  None.")
        return 0
    for kind, ident, date_val, days in results:
        flag = "OVERDUE" if days < 0 else f"{days} days"
        print(f"  {kind} {ident}: {date_val} ({flag})")
    return 0


def cmd_remove_credit(args):
    data = load_data(args.file)
    before = len(data["credits"])
    data["credits"] = [c for c in data["credits"] if c["id"] != args.id]
    if len(data["credits"]) == before:
        print(f"Credit {args.id} not found", file=sys.stderr)
        return 1
    save_data(args.file, data)
    print(f"Removed credit {args.id}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="ce-credit-tracker", description="Track CE credits, renewal deadlines, and certificate PDFs locally.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new data file")
    p_init.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_init.set_defaults(func=cmd_init)

    p_lic = sub.add_parser("add-license", help="Register a professional license")
    p_lic.add_argument("id")
    p_lic.add_argument("--holder", required=True)
    p_lic.add_argument("--number", required=True)
    p_lic.add_argument("--renewal-deadline", required=True)
    p_lic.add_argument("--required-hours", required=True, type=float)
    p_lic.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_lic.set_defaults(func=cmd_add_license)

    p_cr = sub.add_parser("add-credit", help="Add a continuing-education credit")
    p_cr.add_argument("license")
    p_cr.add_argument("--title", required=True)
    p_cr.add_argument("--hours", required=True, type=float)
    p_cr.add_argument("--category", required=True)
    p_cr.add_argument("--earned-date", required=True)
    p_cr.add_argument("--expiry-date", required=True)
    p_cr.add_argument("--pdf", default="")
    p_cr.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_cr.set_defaults(func=cmd_add_credit)

    p_list = sub.add_parser("list-credits", help="List credits")
    p_list.add_argument("license", nargs="?")
    p_list.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_list.set_defaults(func=cmd_list_credits)

    p_sum = sub.add_parser("summary", help="Show license progress and deadline status")
    p_sum.add_argument("license")
    p_sum.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_sum.set_defaults(func=cmd_summary)

    p_exp = sub.add_parser("expiring", help="Show items expiring soon")
    p_exp.add_argument("--days", type=int, default=90)
    p_exp.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_exp.set_defaults(func=cmd_expiring)

    p_rm = sub.add_parser("remove-credit", help="Remove a credit by id")
    p_rm.add_argument("id")
    p_rm.add_argument("--file", default=DEFAULT_DATA_FILE)
    p_rm.set_defaults(func=cmd_remove_credit)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
