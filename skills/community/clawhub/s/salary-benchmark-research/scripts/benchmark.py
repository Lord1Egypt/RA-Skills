"""Aggregate a single user-selected cohort locally. No individual rows are printed."""
import argparse
import json
import math
import statistics
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--currency", required=True, type=str.upper)
parser.add_argument("--country", required=True, type=int)
parser.add_argument("--family", required=True)
parser.add_argument("--level")
parser.add_argument("--years", type=int, nargs=2, metavar=("MIN", "MAX"))
parser.add_argument("--company")
parser.add_argument("--location")
parser.add_argument("--perspective", default="employee")
parser.add_argument("--employment", default="full_time")
args = parser.parse_args()
if not args.level and not args.years:
    parser.error("supply a level or experience range")
if args.years and not 0 <= args.years[0] <= args.years[1]:
    parser.error("invalid experience range")
criteria = dict(country_id=args.country, job_family_slug=args.family, level=args.level,
                company_slug=args.company, location=args.location, salary_format="gross",
                employment_type=args.employment, comp_perspective=args.perspective)
values = {"base_salary": [], "total_compensation": []}
seen = set()
partial = 0
try:
    rows = json.load(sys.stdin)["data"]["rows"]
    if not isinstance(rows, list):
        parser.error("expected a salary row list")
    for row in rows:
        if row.get("hidden") or not row.get("uuid"):
            continue
        if any(value is not None and row.get(key) != value for key, value in criteria.items()):
            continue
        if args.years:
            experience = row.get("years_of_experience")
            years = experience.get("number") if isinstance(experience, dict) else experience
            if type(years) not in (float, int) or not args.years[0] <= years <= args.years[1]:
                continue
        if row.get("base_salary_currency") != args.currency or row.get("user_currency") != args.currency:
            continue
        if row["uuid"] in seen:
            continue
        seen.add(row["uuid"])
        partial += int(bool(row.get("is_redacted")))
        for field, amounts in values.items():
            amount = row.get(field)
            if type(amount) in (float, int) and math.isfinite(amount) and amount > 0:
                amounts.append(amount)
    result = dict(currency=args.currency, received=len(rows), matched=len(seen), partially_redacted=partial)
    for field, amounts in values.items():
        summary = {"n": len(amounts)}
        if len(amounts) >= 5:
            low, middle, high = statistics.quantiles(amounts, n=4, method="inclusive")
            summary.update(p25=low, median=middle, p75=high)
        result[field] = summary
    print(json.dumps(result))
except (TypeError, ValueError, KeyError, AttributeError) as error:
    parser.error(f"invalid salary response: {error}")
