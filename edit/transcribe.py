import json, glob, os, sys
import numpy as np
from scipy.io import wavfile
from faster_whisper import WhisperModel
base = '/tmp/claude-0/s/176651119975/scratchpad'
m = WhisperModel('large-v3', device='cpu', compute_type='int8', cpu_threads=4)
out = {}
for f in sorted(glob.glob(base + '/wav/*.wav')):
    name = os.path.basename(f)[:-4]
    sr,a=wavfile.read(f); a=a.astype(np.float32)/32768.0
    segs, info = m.transcribe(a, language='ms', word_timestamps=True, vad_filter=True, beam_size=5,
                              initial_prompt='Majlis Penyerahan Bendera Kontinjen Malaysia ke ASEAN University Games 2026, insentif atlet, Yang Berhormat, Menteri, universiti.')
    L = []
    for s in segs:
        L.append({'start': s.start, 'end': s.end, 'text': s.text, 'nsp': s.no_speech_prob, 'lp': s.avg_logprob,
                  'words': [[w.start, w.end, w.word, w.probability] for w in (s.words or [])]})
    out[name] = L
    print(name, ' | '.join(f"[{x['start']:.1f}-{x['end']:.1f}]{x['text']}" for x in L), flush=True)
    json.dump(out, open(base + '/transcripts.json', 'w'), ensure_ascii=False, indent=1)
