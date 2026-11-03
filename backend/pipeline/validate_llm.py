import json, sys
from pathlib import Path
import ollama

MODEL = "qwen2.5:7b"

PROMPT = """Read the lecture segment, then judge the statement using ONLY the segment.

Segment:
\"\"\"__SEG__\"\"\"

Statement: __STMT__

Answer TRUE if the segment supports the statement, including as a direct consequence of what the segment explains.
Answer FALSE if the segment contradicts the statement, or the statement describes a misconception about what the segment explains.
Answer NOT_STATED if the segment gives no basis to decide.

Return only JSON: {"verdict": "TRUE|FALSE|NOT_STATED", "evidence": "one short sentence in your own words"}"""

vfile, ffile, sfile = map(Path, sys.argv[1:4])
questions = json.load(open(vfile)) + json.load(open(ffile))
segments = {s["id"]: s["text"] for s in json.load(open(sfile))}

for n, q in enumerate(questions):
    prompt = PROMPT.replace("__SEG__", segments[q["segment_id"]]).replace("__STMT__", q["statement"])
    try:
        resp = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}],
                           format="json", options={"temperature": 0})
        data = json.loads(resp["message"]["content"])
        q["judge"] = str(data.get("verdict", "")).upper()
        q["evidence"] = data.get("evidence", "")
    except Exception as e:
        q["judge"], q["evidence"] = "ERROR", str(e)
    q["judge_agrees"] = q["judge"] == ("TRUE" if q["answer"] else "FALSE")
    q["nli_pass"] = q.get("flag") is None
    print(f"{n + 1}/{len(questions)}", end="\r")

out_dir = sfile.parent
json.dump(questions, open(out_dir / (vfile.name.replace("_questions_validated.json", "") + "_questions_judged.json"), "w"), indent=2)
final = [q for q in questions if q["judge_agrees"]]
json.dump(final, open(out_dir / (vfile.name.replace("_questions_validated.json", "") + "_questions_final_candidates.json"), "w"), indent=2)

total = len(questions)
print(f"\nJudge agrees with generator label: {len(final)} of {total}")
both = sum(q["judge_agrees"] and q["nli_pass"] for q in questions)
j_only = sum(q["judge_agrees"] and not q["nli_pass"] for q in questions)
n_only = sum(q["nli_pass"] and not q["judge_agrees"] for q in questions)
neither = total - both - j_only - n_only
print(f"  judge yes, NLI yes: {both}")
print(f"  judge yes, NLI flagged: {j_only}   (possible NLI false rejections)")
print(f"  judge no,  NLI yes: {n_only}")
print(f"  judge no,  NLI flagged: {neither}")
print("\nJudge disagreed with the label (first 8):")
for q in [q for q in questions if not q["judge_agrees"]][:8]:
    print(f"[{q['segment_id']}] label={q['answer']} judge={q['judge']} | {q['statement']}\n      {q['evidence']}")
