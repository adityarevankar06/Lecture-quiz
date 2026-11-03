import json, sys
from pathlib import Path
d = Path("backend/data")
def n(p):
    f = d / p
    return len(json.load(open(f))) if f.exists() else None
print(f"{'':10}{'lines':>7}{'segments':>10}{'kept v2':>9}{'rule-rej':>10}{'NLI pass':>10}{'judge pass':>12}")
for name in sys.argv[1:]:
    print(f"{name:10}{str(n(name+'_transcript.json')):>7}{str(n(name+'_segments.json')):>10}"
          f"{str(n(name+'_questions_v2.json')):>9}{str(n(name+'_rejected_v2.json')):>10}"
          f"{str(n(name+'_questions_validated.json')):>10}{str(n(name+'_questions_final_candidates.json')):>12}")
