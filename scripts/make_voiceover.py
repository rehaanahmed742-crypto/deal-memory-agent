"""Generate TTS narration timed to record_demo.py events; mux with the recording."""
import json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = Path("/tmp/opencode/voice")
WORK.mkdir(parents=True, exist_ok=True)
DATA = json.loads(Path("/tmp/opencode/demo-events.json").read_text())
VIDEO = DATA["video"]
FINAL = ROOT / "content" / "demo-video.mp4"

LINES = {
    "intro": "Hi, I'm Rehaan Ahmed. This is DealMemory, a sales agent that retains every call into a per-deal Hindsight memory bank, and recalls it before answering, briefing, or writing.",
    "problem": "Here is the problem with a stateless agent. Same question, no memory: generic advice. Check the budget, check the stakeholders. True, and completely useless. It does not know Priya, it does not know LegacySuite renewed at a discount, and it does not know CFO Marc signs anything over thirty thousand dollars.",
    "with_memory": "Now, memory on. The LegacySuite pricing objection, straight from the December email, recalled from the Acme Retail bank. Every fact on the right was retained from a real interaction: discovery call, stakeholder call, and email thread.",
    "brief": "One click generates a pre-call brief: objections, stakeholders like Tom Becker and his SOC2 concern, the competitive landscape, and the full timeline, in seconds.",
    "followup": "And the follow-up email drafts itself around the remembered objection, instead of saying, per our earlier discussion.",
    "retain": "New information goes in the same way. I am logging that the CFO approved the budget after the SOC2 review passed. Watch: retained as a fact, and a retain event appears in the inspector.",
    "ask": "Now ask about it. The agent recalls the new fact from memory, not from this conversation, and answers with the name and the approval.",
    "wrap": "What surprised me: the generic answer was not wrong, it was forgettable. Memory did not make the agent smarter. It made it specific. And specific is what closes deals.",
}


def ffprobe_dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)], text=True)
    return float(out.strip())


def tts(text, dest):
    subprocess.run([str(ROOT / ".venv/bin/edge-tts"), "--voice", "en-US-ChristopherNeural",
                    "--rate=-4%", "--text", text, "--write-media", str(dest)], check=True)


clips = []
prev_end = 0.0
for ev in DATA["events"]:
    mp3 = WORK / f"{ev['key']}.mp3"
    if not mp3.exists():
        tts(LINES[ev["key"]], mp3)
    dur = ffprobe_dur(mp3)
    start = max(ev["t"], prev_end + 0.3)  # never overlap the previous line
    prev_end = start + dur
    print(f"{ev['key']}: event_t={ev['t']} effective_start={start:.1f} dur={dur:.1f} end={prev_end:.1f}")
    clips.append((start, mp3))

end_all = max(t + ffprobe_dur(p) for t, p in clips) + 1.0
inputs, filt = [], []
for i, (t, p) in enumerate(clips):
    inputs += ["-i", str(p)]
    ms = int(t * 1000)
    filt.append(f"[{i+1}:a]adelay={ms}|{ms},apad[a{i}]")
mix = "".join(f"[a{i}]" for i in range(len(clips)))
filt.append(f"{mix}amix=inputs={len(clips)}:normalize=0,atrim=0:{end_all:.1f}[voice]")

cmd = ["ffmpeg", "-y", "-v", "error", "-i", VIDEO, *inputs,
       "-filter_complex", ";".join([f"[0:v]tpad=stop_mode=clone:stop_duration={max(0, end_all-ffprobe_dur(VIDEO)+2):.1f},fps=30,scale=1920:1080:flags=lanczos,format=yuv420p[vout]"] + filt),
       "-map", "[vout]", "-map", "[voice]", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-c:a", "aac", "-b:a", "160k", "-t", f"{end_all:.1f}", str(FINAL)]
subprocess.run(cmd, check=True)
print("FINAL:", FINAL, "duration", round(ffprobe_dur(FINAL), 1))
