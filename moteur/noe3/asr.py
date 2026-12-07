import sys, json
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8")
import numpy as np, wave
wf = wave.open(sys.argv[1]); aud = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
segs, _ = m.transcribe(aud, language="fr", word_timestamps=True)
words = [(w.start, w.end, w.word) for s in segs for w in s.words]
json.dump(words, open(sys.argv[2], "w"), ensure_ascii=False)
print(" ".join(f"[{a:.2f}]{w}" for a, b, w in words))
