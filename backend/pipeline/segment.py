import json, sys
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer

WINDOW = 3          # lines compared on each side of a candidate boundary
MIN_WORDS = 120     # no chunk smaller than this
MAX_WORDS = 350     # force a split beyond this
SKIP_SECONDS = 55   # skip course-intro chatter at the start
K = 0.5             # lower = more boundaries

src = Path(sys.argv[1])
lines = [l for l in json.load(open(src)) if l["start"] >= SKIP_SECONDS]
texts = [l["text"] for l in lines]

model = SentenceTransformer("all-MiniLM-L6-v2")
emb = model.encode(texts, normalize_embeddings=True)

sims = []
for i in range(WINDOW, len(texts) - WINDOW + 1):
    left = emb[i - WINDOW:i].mean(axis=0)
    right = emb[i:i + WINDOW].mean(axis=0)
    sims.append((i, float(np.dot(left, right) / (np.linalg.norm(left) * np.linalg.norm(right)))))

vals = np.array([s for _, s in sims])
threshold = vals.mean() - K * vals.std()
cands = {i for k, (i, s) in enumerate(sims)
         if s < threshold and s <= vals[max(0, k - 2):k + 3].min()}

chunks, cur = [], []
for i, l in enumerate(lines):
    cur.append(l)
    words = sum(len(x["text"].split()) for x in cur)
    if (i + 1 in cands and words >= MIN_WORDS) or words >= MAX_WORDS:
        chunks.append(cur)
        cur = []
if cur:
    if chunks and sum(len(x["text"].split()) for x in cur) < MIN_WORDS:
        chunks[-1].extend(cur)   # merge a tiny tail into the previous chunk
    else:
        chunks.append(cur)

out = [{"id": n, "start": c[0]["start"], "end": c[-1]["end"],
        "text": " ".join(x["text"] for x in c)} for n, c in enumerate(chunks)]

target = src.with_name(src.stem.replace("_transcript", "") + "_segments.json")
json.dump(out, open(target, "w"), indent=2)

print(f"{len(out)} segments saved to {target}")
for o in out:
    print(f"[{o['id']}] {o['start']:.0f}s-{o['end']:.0f}s, {len(o['text'].split())} words: {o['text'][:90]}...")
