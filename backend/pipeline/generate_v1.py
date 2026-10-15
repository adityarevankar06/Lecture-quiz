import json, sys
from pathlib import Path
import ollama

MODEL = "qwen2.5:7b"
N_QUESTIONS = 5   # generate extra, validation will filter later

PROMPT = """You are creating assessment questions from one part of a video lecture.

Summary of the lecture so far: __SUMMARY__

Current lecture segment:
\"\"\"__SEGMENT__\"\"\"

Tasks:
1. Write a one-sentence summary of the current segment.
2. Write __N__ True/False statements that test conceptual understanding, not memory of exact wording.
   - About half should be true and half false.
   - A false statement must be a plausible misconception (swapped condition, reversed cause and effect, wrong role of a component), not a simple negation with "not".
   - Each statement must be self-contained and answerable from the segment. Do not mention "the lecturer", "the segment" or "the video".
   - Skip course logistics and greetings.

Return only JSON in this shape:
{"summary": "...", "questions": [{"statement": "...", "answer": true, "explanation": "...", "concept": "...", "difficulty": "easy|medium|hard"}]}"""

src = Path(sys.argv[1])
segments = json.load(open(src))
summary, results = "This is the start of the lecture.", []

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
    for q in data.get("questions", []):
        q.update(segment_id=seg["id"], start=seg["start"], end=seg["end"])
        results.append(q)
    print(f"[{seg['id']}] {len(data.get('questions', []))} questions")

target = src.with_name(src.stem.replace("_segments", "") + "_questions_raw.json")
json.dump(results, open(target, "w"), indent=2)
print(f"\nSaved {len(results)} questions to {target}")
for q in results[:8]:
    print(f"\n[{q['segment_id']}] {q['answer']} | {q['statement']}")
