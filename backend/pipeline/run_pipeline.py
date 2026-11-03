import subprocess, sys

name = sys.argv[1]   # e.g. lecture2
d, p = "backend/data", "backend/pipeline"
py = sys.executable
steps = [
    [py, f"{p}/transcribe.py", f"{d}/{name}.mp4"],
    [py, f"{p}/segment.py", f"{d}/{name}_transcript.json"],
    [py, f"{p}/generate.py", f"{d}/{name}_segments.json"],
    [py, f"{p}/validate.py", f"{d}/{name}_questions_v2.json", f"{d}/{name}_segments.json"],
    [py, f"{p}/validate_llm.py", f"{d}/{name}_questions_validated.json",
         f"{d}/{name}_questions_flagged.json", f"{d}/{name}_segments.json"],
]
for s in steps:
    print("\n>>", " ".join(s[1:]))
    subprocess.run(s, check=True)
print(f"\nDone. Final questions: {d}/{name}_questions_final_candidates.json")
