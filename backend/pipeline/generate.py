import json, re, sys
from pathlib import Path
import ollama

MODEL = "qwen2.5:7b"
N_QUESTIONS = 5

PROMPT = """You are creating assessment questions from one part of a video lecture.

Summary of the lecture so far: __SUMMARY__

Current lecture segment:
\"\"\"__SEGMENT__\"\"\"

Tasks:
1. Write a one-sentence summary of the current segment.
2. Write __N__ True/False statements that test understanding of HOW or WHY something works, not recall of labels or examples.

Rules:
- Use only facts and ideas explained in this segment. Never rely on outside knowledge (for example, which real products use which system).
- Prefer cause and effect, roles of components, consequences ("without X, then Y"), and comparisons between two ideas.
- About half should be true and half false.
- A false statement must contain a plausible misconception that someone could believe after a careless listen. Typical forms: swapping the roles of two components, reversing cause and effect, or claiming a consequence that does not follow. Do NOT make a statement false by changing a name or a category label.
- Do NOT use absolute words such as only, exclusively, solely, always, never, all, none, regardless, entirely, or "in any way". Use ordinary qualified wording.
- A true statement must restate the idea in new words and must not copy a sentence from the segment.
- Each statement must stand alone. Do not mention "the lecturer", "the segment" or "the video". Skip greetings and course logistics.

Return only JSON in this shape:
{"summary": "...", "questions": [{"statement": "...", "answer": true, "explanation": "...", "concept": "...", "difficulty": "easy|medium|hard"}]}"""

BANNED = re.compile(r"\b(only|exclusively|solely|always|never|all|none|regardless|entirely|completely|any way)\b", re.I)

def tokens(s):
    return set(re.findall(r"[a-z]+", s.lower()))

def too_similar(a, b, thr=0.7):
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / max(1, len(ta | tb)) >= thr

src = Path(sys.argv[1])
segments = json.load(open(src))
summary, kept, rejected = "This is the start of the lecture.", [], []

for seg in segments:
    prompt = (PROMPT.replace("__SUMMARY__", summary)
                    .replace("__SEGMENT__", seg["text"])
                    .replace("__N__", str(N_QUESTIONS)))
    try:
        resp = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}],
                           format="json", options={"temperature": 0.4})
        data = json.loads(resp["message"]["content"])
    except Exception as e:
        print(f"[{seg['id']}] failed: {e}")
        continue
    summary = (summary + " " + data.get("summary", "")).strip()[-600:]
    n_ok = 0
    for q in data.get("questions", []):
        q.update(segment_id=seg["id"], start=seg["start"], end=seg["end"])
        stmt = q.get("statement", "")
        if BANNED.search(stmt):
            q["reject_reason"] = "absolute word"; rejected.append(q); continue
        if any(too_similar(stmt, k["statement"]) for k in kept):
            q["reject_reason"] = "duplicate"; rejected.append(q); continue
        kept.append(q); n_ok += 1
    print(f"[{seg['id']}] {n_ok} kept of {len(data.get('questions', []))}")

stem = src.stem.replace("_segments", "")
json.dump(kept, open(src.with_name(stem + "_questions_v2.json"), "w"), indent=2)
json.dump(rejected, open(src.with_name(stem + "_rejected_v2.json"), "w"), indent=2)
print(f"\nKept {len(kept)}, rejected {len(rejected)} by rule filter")
for q in kept[:8]:
    print(f"\n[{q['segment_id']}] {q['answer']} | {q['statement']}")
