import json, sys
from pathlib import Path
from sentence_transformers import SentenceTransformer

name = sys.argv[1]
MIN_GAP = float(sys.argv[2]) if len(sys.argv) > 2 else 180   # minimum seconds between stops
PER_STOP = int(sys.argv[3]) if len(sys.argv) > 3 else 3      # questions asked at each stop
SIM_LIMIT = 0.75                                              # reject near-duplicates above this

d = Path("backend/data")
cands = json.load(open(d / f"{name}_questions_final_candidates.json"))
segs = sorted(json.load(open(d / f"{name}_segments.json")), key=lambda s: s["end"])

model = SentenceTransformer("all-MiniLM-L6-v2")
E = model.encode([q["statement"] for q in cands], normalize_embeddings=True)

# 1. Stops happen at the end of a segment, at least MIN_GAP after the previous stop.
#    Each stop covers every segment since the previous one.
groups, pending, last_time = [], [], segs[0]["start"]
for seg in segs:
    pending.append(seg)
    if seg["end"] - last_time >= MIN_GAP:
        groups.append(pending)
        pending, last_time = [], seg["end"]
if pending:
    if groups and pending[-1]["end"] - last_time < MIN_GAP / 2:
        groups[-1].extend(pending)      # tiny tail: merge into the last stop
    else:
        groups.append(pending)          # final stop at the end of the video

# 2. Pick questions for each stop
chosen = []

def pick(seg_ids, k):
    picked = []

    def ok(i):
        return all(float(E[i] @ E[j]) < SIM_LIMIT for j in chosen + picked)

    def score(i):
        q = cands[i]
        s = 2 if q.get("flag") is None else 0                   # also passed the NLI check
        s += 1 if q.get("difficulty") == "medium" else 0
        trues = sum(1 for j in picked if cands[j]["answer"])
        if picked and q["answer"] == (trues * 2 <= len(picked)):  # keep true/false mixed
            s += 1
        return s

    by_seg = {sid: [i for i, q in enumerate(cands) if q["segment_id"] == sid] for sid in seg_ids}
    n = len(seg_ids)
    if n > k:                                                    # spread over the covered segments
        idx = sorted({round(j * (n - 1) / max(1, k - 1)) for j in range(k)})
        first = [seg_ids[j] for j in idx]
    else:
        first = seg_ids
    for sid in first:                                            # first pass: one per segment
        if len(picked) >= k:
            break
        for i in sorted(by_seg[sid], key=score, reverse=True):
            if ok(i):
                picked.append(i)
                break
    rest = [i for sid in seg_ids for i in by_seg[sid] if i not in picked]
    for i in sorted(rest, key=score, reverse=True):              # second pass: fill up
        if len(picked) >= k:
            break
        if ok(i):
            picked.append(i)
    return picked

stops = []
for n, grp in enumerate(groups, 1):
    ids = [s["id"] for s in grp]
    picked = pick(ids, PER_STOP)
    if not picked:
        continue
    chosen.extend(picked)
    stops.append({
        "id": f"{name}-stop-{len(stops) + 1}",
        "time": grp[-1]["end"],
        "seg_start": grp[0]["start"],
        "segment_ids": ids,
        "questions": [{
            "id": f"{name}-q{i}", "segment_id": cands[i]["segment_id"],
            "statement": cands[i]["statement"], "answer": cands[i]["answer"],
            "explanation": cands[i].get("explanation", ""),
            "concept": cands[i].get("concept", ""),
            "difficulty": cands[i].get("difficulty", ""),
        } for i in picked],
    })

json.dump(stops, open(d / f"{name}_quiz.json", "w"), indent=2)
Path("frontend/public/data").mkdir(parents=True, exist_ok=True)
json.dump(stops, open(f"frontend/public/data/{name}_quiz.json", "w"), indent=2)

total = sum(len(s["questions"]) for s in stops)
print(f"{len(stops)} stops, {total} questions (min gap {MIN_GAP:.0f}s, {PER_STOP} per stop)\n")
for s in stops:
    print(f"Stop at {s['time']:.0f}s (segments {s['segment_ids']})")
    for q in s["questions"]:
        print(f"   {str(q['answer']):5} | {q['statement']}")
