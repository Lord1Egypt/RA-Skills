# Dental Insurance Maximizer

**Squeeze a $1,000–$2,000 annual dental maximum: schedules crowns, implants, and fillings across plan years so the patient share is minimal — the December/January split, priced exactly.**

## The problem
US dental insurance is a coupon with a ceiling: an annual maximum frozen in 1970s dollars, a deductible, and 100/80/50 coverage classes. Patients with real treatment plans (an implant and crown is instantly $3,000+) routinely lose $500–$1,500 by doing everything inside one calendar year — the max exhausts, the rest spills over at 100% patient cost. Meanwhile front desks "check with insurance" and report one number, nobody models the year boundary, and December appointments book out weeks before the benefit resets. On the other side, millions quietly pay $40–$60/month premiums for plans their usage never justifies.

## What this skill does
- **Prices each procedure** under plan mechanics: class coinsurance, deductible application (waived for preventive), allowed-amount/UCR gap for out-of-network
- **Optimizes across the plan-year boundary**: greedy max-consumption split that fills this year's remaining maximum with the best plan-dollar items and moves the rest to a fresh year (fresh max, fresh deductible)
- **Compares all scenarios** (one-year / split / defer) with explicit patient out-of-pocket per scenario
- **Waiting-period and missing-tooth flags** for newer plans
- **Premium audit**: expected benefit vs premium at your real usage — keep or drop

## Quick example
```bash
python3 scripts/dental_plan_optimizer.py --demo
# Implant (D6010 $1,950) + crown (D2740 $1,450) + 2 fillings on a $1,500-max plan:
# all-in-one-year: you pay $2,370 — split across Dec/Jan: $1,859 → SPLIT SAVES $511
```

## Who needs this
- Anyone handed a $2,000+ treatment plan with an annual-max dental plan behind it
- October–December patients with unused benefits facing the January reset
- Open-enrollment deciders comparing plans against expected real treatment
- People wondering if their dental premium is worth it at 2 cleanings/year

## Install
Python 3.9+, stdlib only, offline.

```bash
git clone https://github.com/voronindenis5/dental-insurance-maximizer
cd dental-insurance-maximizer
python3 scripts/dental_plan_optimizer.py --demo
```

## Disclaimer
Educational model with typical plan shapes; verify mechanics against your Summary of Plan Description. ADA codes are approximated into classes — carriers occasionally reclassify.

## License
MIT © Denis Voronin
