import csv, sys
lines = open(sys.argv[1], encoding="utf-8-sig").read().splitlines()
start = next(i for i, l in enumerate(lines) if l.lower().startswith("id,"))
rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        for r in csv.DictReader(lines[start:])]
cols = ("relevant", "clear", "correct", "conceptual")
val = lambda x: int(float(x)) if x.replace(".", "", 1).isdigit() else None
good = [r for r in rows if all(val(r[c]) in (0, 1) for c in cols)]
print(f"{len(good)} of {len(rows)} rows fully rated")
for c in cols:
    print(f"{c:11}: {sum(val(r[c]) for r in good) / len(good):.0%}")
print(f"all four   : {sum(all(val(r[c]) for c in cols) for r in good) / len(good):.0%}")
