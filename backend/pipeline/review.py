import json, sys, csv, random
from pathlib import Path

src = Path(sys.argv[1])
qs = json.load(open(src))

for i, q in enumerate(qs):
    print(f"{i:02d} [seg {q['segment_id']:>2}] {str(q['answer']):5} {q.get('difficulty',''):6} | {q['statement']}")

random.seed(42)
sample = sorted(random.sample(range(len(qs)), min(30, len(qs))))
out = src.with_name(src.stem.replace("_questions_raw", "") + "_rating_sheet.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "segment", "statement", "answer", "relevant", "clear", "correct", "conceptual"])
    for i in sample:
        q = qs[i]
        w.writerow([i, q["segment_id"], q["statement"], q["answer"], "", "", "", ""])
print(f"\nRating sheet with {len(sample)} questions saved to {out}")
