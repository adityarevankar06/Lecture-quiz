import json, csv, random
from pathlib import Path

d = Path("backend/data")
v1 = json.load(open(d / "lecture1_questions_v1.json"))
v2 = json.load(open(d / "lecture1_questions_final_candidates.json"))
segs = {s["id"]: s["text"] for s in json.load(open(d / "lecture1_segments.json"))}

random.seed(21)
items = [("v1", q) for q in random.sample(v1, 20)] + [("v2", q) for q in random.sample(v2, 20)]
random.shuffle(items)

with open(d / "rating_blind.csv", "w", newline="") as f, open(d / "blind_key.csv", "w", newline="") as k:
    w, kw = csv.writer(f), csv.writer(k)
    w.writerow(["id", "statement", "answer", "segment_text", "relevant", "clear", "correct", "conceptual", "note"])
    kw.writerow(["id", "version"])
    for i, (ver, q) in enumerate(items):
        w.writerow([i, q["statement"], q["answer"], segs[q["segment_id"]], "", "", "", "", ""])
        kw.writerow([i, ver])
print("40 questions (20 v1, 20 v2, shuffled) -> rating_blind.csv; key -> blind_key.csv (don't share the key)")
