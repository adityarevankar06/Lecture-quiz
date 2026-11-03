import json, re, sys
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL = "cross-encoder/nli-deberta-v3-small"
tok = AutoTokenizer.from_pretrained(MODEL)
nli = AutoModelForSequenceClassification.from_pretrained(MODEL).eval()
labels = {int(k): v.lower() for k, v in nli.config.id2label.items()}

ABSOLUTE = re.compile(r"\b(any|every)\b", re.I)

def windows(text, size=3):
    sents = re.split(r"(?<=[.!?])\s+", text.strip())
    return [" ".join(sents[i:i + size]) for i in range(max(1, len(sents) - size + 1))]

def nli_scores(segment, statement):
    prem = windows(segment)
    enc = tok(prem, [statement] * len(prem), return_tensors="pt",
              padding=True, truncation=True, max_length=256)
    with torch.no_grad():
        probs = torch.softmax(nli(**enc).logits, dim=-1)
    return {labels[i]: round(probs[:, i].max().item(), 3) for i in range(probs.shape[1])}

qfile, sfile = Path(sys.argv[1]), Path(sys.argv[2])
questions = json.load(open(qfile))
segments = {s["id"]: s["text"] for s in json.load(open(sfile))}

ok, flagged = [], []
for q in questions:
    s = nli_scores(segments[q["segment_id"]], q["statement"])
    q["nli"] = s
    if ABSOLUTE.search(q["statement"]):
        q["flag"] = "absolute word"
    elif q["answer"]:
        q["flag"] = None if s["entailment"] >= 0.5 else "true statement not supported by lecture"
    else:
        if s["entailment"] >= 0.5:
            q["flag"] = "marked false but lecture seems to support it"
        elif s["contradiction"] >= 0.5:
            q["flag"] = None
        else:
            q["flag"] = "false statement not clearly contradicted (check manually)"
    (flagged if q["flag"] else ok).append(q)

stem = qfile.stem.replace("_questions_v2", "")
json.dump(ok, open(qfile.with_name(stem + "_questions_validated.json"), "w"), indent=2)
json.dump(flagged, open(qfile.with_name(stem + "_questions_flagged.json"), "w"), indent=2)

print(f"Validated {len(ok)}, flagged {len(flagged)} of {len(questions)}")
reasons = {}
for q in flagged:
    reasons[q["flag"]] = reasons.get(q["flag"], 0) + 1
for r, n in reasons.items():
    print(f"  {n:3d}  {r}")
print("\nSample of flagged questions:")
for q in flagged[:8]:
    print(f"[{q['segment_id']}] {q['answer']} | {q['statement']}\n      -> {q['flag']} {q['nli']}")
