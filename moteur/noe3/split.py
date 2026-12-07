"""Découpe un MP3 ElevenLabs en N répliques aux N-1 plus longs silences."""
import subprocess, sys, re, os
src, n, prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
log = subprocess.run(["ffmpeg", "-v", "info", "-i", src, "-af", "silencedetect=noise=-40dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
gaps = [(e - s, s, e) for s, e in zip(st, en) if s > 0.2 and e < dur - 0.2]
cuts = sorted(sorted(gaps, reverse=True)[:n - 1], key=lambda g: g[1])
bounds = [0.0] + [((s + e) / 2) for _, s, e in cuts] + [dur]
for i in range(n):
    out = f"{prefix}{i + 1:02d}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ss", f"{bounds[i]:.3f}", "-to", f"{bounds[i + 1]:.3f}", "-ac", "1", "-ar", "44100", out], check=True)
    print(out, round(bounds[i + 1] - bounds[i], 2))
