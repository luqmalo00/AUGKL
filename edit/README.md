# AUG 2026 flag-handover highlight — edit project

Final film: `../AUG2026_Highlight_9x16.mp4` (60 s, 1080x1920, 30 fps, H.264 + AAC, -14 LUFS).

- `transcribe.py` — Whisper large-v3 transcription of all raw clips (Malay).
- `music.py` — original synthesized hybrid-orchestral score (96 BPM, D minor; sections at 0/5/15/35/50 s).
- `edl.py` — edit decision list: shots, reframing keyframes, speed ramps, speech excerpts, titles, subtitles.
- `render.py` — frame-by-frame compositor (reframe, transitions, grade, grain, typography).
- `mix.py` — speech + score (auto-ducking) + native ambience + transition SFX.

Raw footage: 28 Sony XAVC clips (C00xx, 1920x1080 50p) and 25 DJI clips (1728x3072), from the event Drive folder.
