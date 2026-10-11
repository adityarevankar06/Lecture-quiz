import json, sys, subprocess
from pathlib import Path
import mlx_whisper

video = Path(sys.argv[1])
audio = video.with_suffix(".wav")
subprocess.run(["ffmpeg", "-y", "-i", str(video), "-ac", "1", "-ar", "16000", str(audio)], check=True)

result = mlx_whisper.transcribe(
    str(audio),
    path_or_hf_repo="mlx-community/whisper-small-mlx",
)
out = [{"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()}
       for s in result["segments"]]

target = video.with_name(video.stem + "_transcript.json")
json.dump(out, open(target, "w"), indent=2)
print(f"Saved {len(out)} lines to {target}")
