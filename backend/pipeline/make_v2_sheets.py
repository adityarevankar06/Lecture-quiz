import json, csv, random
from pathlib import Path

d = Path("backend/data")
final = json.load(open(d / "lecture1_questions_final_candidates.json"))
judged = json.load(open(d / "lecture1_questions_judged.json"))
segs = {s["id"]: s["text"] for s in json.load(open(d / "lecture1_segments.json"))}

random.seed(7)
sample = sorted(random.sample(final, min(30, len(final))), key=lambda q: q["segment_id"])
with open(d / "lecture1_rating_v2.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "segment", "statement", "answer", "relevant", "clear", "correct", "conceptual", "note"])
    for i, q in enumerate(sample):
        w.writerow([i, q["segment_id"], q["statement"], q["answer"], "", "", "", "", ""])

rescued = [q for q in judged if q["judge_agrees"] and not q["nli_pass"]]
random.seed(11)
check = random.sample(rescued, min(10, len(rescued)))
with open(d / "nli_false_rejection_check.txt", "w") as f:
    for i, q in enumerate(check):
        f.write(f"#{i} | segment {q['segment_id']} | generator label: {q['answer']} | NLI flag: {q['flag']}\n")
        f.write(f"STATEMENT: {q['statement']}\nSEGMENT: {segs[q['segment_id']]}\n\n")

print(f"rating sheet: {len(sample)} questions -> lecture1_rating_v2.csv")
print(f"false-rejection check: {len(check)} questions -> nli_false_rejection_check.txt")
