# AUG 2026 Highlight: CapCut workfile

Everything lines up at 00:00:00. Project settings: **9:16, 1080 × 1920, 30 fps**, length **60.00 s**.

## 1. Set up the project (about 2 minutes)
1. CapCut → New project → Import the whole `video`, `audio` and `overlays` folders.
2. **Main track:** drag `video/AUG2026_Textless_9x16.mp4` to 00:00. It is the full graded edit with every cut, transition and slow-motion effect, but no text. Then **mute this clip**, because its audio is a reference copy only.
3. **Audio:** drag the stems onto separate audio tracks, all starting at 00:00:
   | File | What it is | Tip |
   |---|---|---|
   | `2_Dialogue_Minister.wav` | the 3 speech excerpts | keep at 0 dB |
   | `3_Music_ducked.wav` | original score, already lowered under speech | the default choice |
   | `4_Music_no-ducking.wav` | same score at full level everywhere | use this instead of #3 if you want to set the ducking yourself |
   | `5_Ambience_crowd.wav` | real crowd sound from the footage | raise it for more applause |
   | `6_SFX_whooshes.wav` | transition whooshes | lower it or delete it |
   | `1_Full_mix.wav` | the finished mix | use **only this** if you don't want to rebalance anything |
4. **Captions:** Text → Local captions → Import → `subtitles/Subtitles_Malay+English.srt`. Malay-only and English-only versions are included too. You can then edit captions as normal CapCut text and apply any caption style.
5. **Titles:** put each PNG from `overlays/` on its own overlay track at the time below, set it to fill the canvas (1080 × 1920, centred), then add any CapCut in/out animation you like.

## 2. Overlay timeline
| Start | End | File | Notes |
|---|---|---|---|
| 11.40 | 13.70 | `01_ONE_NATION.png` | over the wide shot of the standing hall |
| 17.55 | 20.40 | `04_NameTag_Minister.png` | Minister's name and title (as shown on the event LED screen) |
| 30.70 | 32.90 | `02_ONE_SPIRIT.png` | flag line-up |
| 35.05 | 37.40 | `03_ONE_MISSION.png` | music drop / cheque presentations |
| 55.25 | 60.00 | `05a_EndCard_AUG2026.png` | end card, line 1 |
| 55.60 | 60.00 | `05b_EndCard_MALAYSIA.png` | end card, main word |
| 56.30 | 60.00 | `05c_EndCard_EventTitle.png` | full official event title + rule |
| 56.70 | 60.00 | `05d_EndCard_Venue.png` | venue and date |
| 55.25 | 60.00 | `05_EndCard_full.png` | (alternative: all end-card text as one layer) |

The video already fades to black from 59.2 s, and the end-card background is already darkened and softened from 55 s.

## 3. Edit map (for retiming or swapping shots)
Beat = 0.625 s (96 BPM). Section changes land exactly on music hits:
**0.0 Hook · 5.0 Build-up · 15.0 Mission (flag handover) · 35.0 Climax (incentives) · 49.375 one beat of black · 50.0 Legacy · 55.0 End card · 57.5 final music hit.**

Speech (original audio, pauses tightened, words unchanged):
- 0.25–5.10: "Di belakangnya tertulis ini, iaitulah negara Malaysia kita."
- 15.50–20.85: "Dan itulah yang saudara-saudari bawa untuk saudara berjuang dalam sukan ini nanti."
- 21.75–30.95: "Saudara-saudari semua, akan mengembalikan Malaysia di tempat yang pertama dalam AUG pada kali ini."
- 33.35–34.20: "Boleh?"

## 4. Fonts
`fonts/` contains the typefaces used (all SIL Open Font License, free to use): **Anton** (big titles), **Oswald** Medium/Light (end card, name tag), **Inter** SemiBold/Regular (subtitles). Install them on your computer to use them in CapCut desktop.

## Notes
- The music is an original composition made for this film, so there is no copyright claim risk.
- The textless video and stems are high-bitrate, so touch-ups won't visibly degrade quality on export.
- In CapCut export use 1080p, 30 fps, "Higher" bitrate.
