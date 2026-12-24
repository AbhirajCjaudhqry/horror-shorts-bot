# Production Playbook — Cinematic 2D Animated Hindi Horror Short

This is the saved method used for the film **"रात के 3 बजे अलमारी से कौन बुला रहा था?"**
(YouTube: https://youtube.com/shorts/H0VAadtfF_0). Use the same method for every new short
unless the user asks for something different.

The daily GitHub Actions bot (`python -m shorts.main`) still makes the fast 7-scene
version. This playbook is the higher-quality, hand-built "film" pipeline for the
shorts made with Freebuff.

---

## 1. Locked rules (do not skip)

1. **One locked story before drawing.** Fix story, cast, room layout, props and the
   13-shot beat list first. Every shot must show what its narration line says.
2. **Animate actions fully**: start state -> movement -> finish state. No slideshow
   stills, no teleporting or disappearing props, no hard cuts inside an action.
3. **Consistent design bible**: same characters (face, hair, clothes, colours), same
   ghost design, same room layout (window / clock / bed / wardrobe positions), same
   wardrobe hinge side. Ghost stays a surprise until her reveal.
4. **No AI image or video models for art.** All art is flat 2D cut-out cartoon drawn
   in code with Pillow. No photoreal claims.
5. **Voice is the master timeline.** Synthesize one Gemini TTS voice *per line*
   (Charon by default), verify every line with Gemini STT, apply `atempo` (1.16 for a
   tight Short), then lock shot durations to the processed voice + pauses.
6. **Captions = exact spoken words.** Max 2 lines per card, 3-7 words per card where
   possible, no single-word cards, never overlapping, never longer than the audio,
   big white bold text + dark outline, key words highlighted in gold, mobile-safe
   margins (about 15% from the bottom, 6% from the sides). Burn Devanagari through
   ffmpeg `ass` (libass) because Pillow here has no `raqm` shaping.
7. **Sound**: SFX synced to the computed action events (knocks, creak while the door
   moves, steps, cloth, handle, booms, glass crack, pounds, slam), background music
   under the voice, no clipping, about -14 to -16 LUFS.
8. **Export**: `FINAL.mp4`, 1080x1920, 30 fps, H.264 High yuv420p CRF 18, AAC 192k
   44.1 kHz stereo, `+faststart`, no watermark, no black bars. Duration is driven by
   the voiceover (about 45-60 s).
9. **Honesty**: report only what was measured or viewed. Say clearly that the film
   was checked on sampled frames, not by watching/listening end to end.
10. **Upload only when the user asks.** Manual upload script is in section 8.

---

## 2. Files in this repo

| File | Role |
| --- | --- |
| `shorts/wardrobe_art.py` | Art engine: locked bedroom world, Rohan sprites (front, side, walk A/B, back, sit, lying + expressions), ghost (hollow/smile), wardrobe body + hinged left door, bundle, red cloth, old mirror (dull, reflection, trapped, back, ghost/hero reflections, cracks), fog/dust/vignette/flashlight/flash/fade overlays. `RENDER_SCALE = 2/3` renders internally at 720x1280. |
| `shorts/wardrobe_scenes.py` | 13 animated shots. `events(no, ctx)` returns action times (shared with SFX); `render_frame(no, t, ctx)` draws one frame. |
| `tools/wardrobe_voice.py` | Generates the 14 Hindi lines with Gemini TTS (Charon) into `tmp/wardrobe_voice/` and verifies each line with Gemini STT. Writes `voice.json`. |
| `tools/wardrobe_produce.py` | Full producer: voice processing -> timeline -> ASS captions/hook/title -> procedural SFX + music + loudness mix -> per-shot segment render -> concat + mux + Lanczos upscale + ASS burn-in -> QC frames. |
| `tools/test_wardrobe_art.py` | Asset test sheet (dev only, not in the final pipeline). |
| `state/state.json` | Story + upload memory. Add every uploaded short here. |

For a **new short**, copy these modules to new names (for example
`shorts/lift_art.py`, `shorts/lift_scenes.py`, `tools/lift_produce.py`,
`tools/lift_voice.py`) and change: story + 14 lines, design bible + world layout,
sprite parts, 13 shot functions, events, music/SFX signature, captions.
Do not try to reuse the wardrobe room for a different story.

---

## 3. The 13-shot beat sheet (proven structure)

1. Midnight hook: room, clock at 3:00, hero asleep, first knock; hook banner.
2. Reaction: hero wakes with a jolt, sits up, looks around.
3. Second sound from the almirah, hero freezes, throws off the blanket, feet on floor.
4. Hero walks to the almirah (walk cycle, steps visible).
5. Close-up: hand reaches and grips the cold handle.
6. The almirah door physically swings open (hinged, hand follows the handle).
7. Inside the shelf: red-cloth bundle is seen; hero peeks in.
8. Hand reaches in, grips the bundle, pulls it out of the almirah.
9. Bundle is held; red cloth is unwrapped and falls; an old bronze mirror is revealed.
10. Mirror POV: reflection shows hero, then the ghost woman in a white saree appears
    behind his reflected self.
11. Hero turns around holding the mirror: nobody is behind him; he turns back.
12. The mirror again: she is still there, closer; the glass cracks and her hand
    reaches out of the glass.
13. Twist + loop: the mirror pulls Rohan inside (trapped in the glass); the ghost
    steps out wrapped in the red cloth, wraps the mirror, puts it back on the shelf,
    closes the door; clock is 3:00 again, knocks start, ghost turns to camera.
    End title + fade.

Narration closes with the same words as the opening so the Short loops smoothly.

---

## 4. Step-by-step commands

Run everything from the project root with the venv Python (`.venv/bin/python`).
ffmpeg comes from `imageio_ffmpeg.get_ffmpeg_exe()`.

### 4.1 Story + script (Phase 1-2)
Write 14 short Devanagari lines (6-12 words each, first line a scroll-stopper, last
line echoes the first) and a 13-shot beat list where each line maps to one on-screen
action. Save them in the voice script or producer as the `LINES` table.

### 4.2 Voice (Phase 3)
```bash
.venv/bin/python tools/wardrobe_voice.py
```
- One Gemini TTS call per line, voice `Charon`, model from
  `GEMINI_TTS_MODEL` (default `gemini-3.8-flash-tts`). Do not synthesize all lines
  in one request (pause splitting mixes lines).
- Check every line with Gemini STT against the script text; all must pass.

### 4.3 Timeline (Phase 4)
`tools/wardrobe_produce.py` -> `build_timeline()`:
- Process voice: high-pass, presence EQ, compressor, light room echo, limiter,
  `atempo 1.16`.
- Each shot duration = VOICE_LEAD 0.18 s + line length + pause (dump/action beats).
- Shot 13 has line 13 at +0.30 s and line 14 later, with computed beats `cutA`,
  `cutB`, wrap, place, close, knocks, head turn.
- Timings are stored in `ctxs[i]`; `events(no, ctx)` exposes them to the SFX builder so
  sound and picture always share one clock.
- Word timings inside a line: `tts.estimate_words()` (weighted estimate; API gives no
  word timestamps).

### 4.4 Art + scenes (Phase 5-7)
- `shorts/wardrobe_art.py`: world coordinates in 1080x1920 logical space, cached
  resize/paste helpers, layered sprites drawn with Pillow primitives. Check the
  design bible: colours, face, hair, clothes, ghost, mirror, wardrobe.
- `shorts/wardrobe_scenes.py`: one `shot_XX(ctx, t, ...)` per shot. Use `prog()`,
  `lerp()`, `ease` helpers. Actions need anticipation -> movement -> settle.
  Side views: hide the static arm and overlay the animated arm (`extra="no_r"`).
- Dev stills to review art:
```bash
.venv/bin/python tools/wardrobe_produce.py --stills
```
Then view `tmp/wardrobe_final/stills_1.jpg` .. `stills_3.jpg` and fix art bugs.

### 4.5 Render, sound, captions, mux, QC (Phase 8-12)
The harness runs commands synchronously (5-minute limit), so render in 3 batches:
```bash
.venv/bin/python tools/wardrobe_produce.py --render --only "1,2,3,4,5,6,7" --force
.venv/bin/python tools/wardrobe_produce.py --render --only "8,9,10,11,12"
.venv/bin/python tools/wardrobe_produce.py --render --only "13" --mux --qc
```
- `--force` reprocesses voice + rebuilds the audio mix + renders the listed shots.
- `--mux` concatenates the 13 segments, upscales 720x1280 -> 1080x1920 (Lanczos),
  adds `eq=contrast=1.05:saturation=1.07`, burns `tmp/wardrobe_final/captions.ass`
  with `fontsdir=assets/fonts`, limits to the timeline length, writes
  `output/wardrobe_final/FINAL.mp4` (H.264 CRF 18 yuv420p + AAC 192k, +faststart).
- `--qc` runs `qa.check_video` and writes `tmp/wardrobe_final/qc_sheet.jpg`
  (3 frames per shot, 37 frames) plus full-res frames to check.

Single shot re-render after a fix (example shot 12):
```bash
.venv/bin/python tools/wardrobe_produce.py --render --only "12" --force --mux --qc
```

---

## 5. Sound design recipe (in `tools/wardrobe_produce.py`)
- `build_audio()` places SFX at `events()` times: knocks (3 low thuds), bed/blanket
  rustle, footsteps per step, handle grip, door creak sliding while the door opens,
  shelf touch, cloth unwrap, mirror clink, glass crack, hand-out whoosh, trap boom,
  cloth wrap, shelf put-down, door slam, final knocks, ghost head-turn stinger.
- `sfx.make_music(duration, climax_at)` builds a dark ambient bed (low drone + sparse
  piano/bell notes); it swells at shot 13 (`climax_at = shot 13 start`).
- Mix: voice at full, music and SFX under it; two-pass `loudnorm` (about -15 LUFS,
  true peak -1.5 dB) -> `tmp/wardrobe_final/mix.wav`.
- Verify with `volumedetect`: mean about -15 to -16 dB, max <= -0.8 dB (no clipping).

---

## 6. Captions, hook, end title (ASS)
In `build_ass()`:
- Style `Caption`: Mukta Bold, 86, white, black outline 8, shadow 3, Alignment 2,
  MarginV 360, MarginL/R 60 (PlayRes 1080x1920).
- Chunker: max 5 words / 24 chars per chunk, merge trailing one-word cards
  (previous card <= 5 words and merged <= 6 words / 30 chars), clamp each card end
  to next start - 0.04 s. No overlaps, no gaps longer than necessary.
- Highlight keywords with `{\c&H5AD7FF&}...{\c&HFFFFFF&}` (gold in BGR), e.g. numbers,
  almirah, red cloth, mirror, ghost words.
- `Hook` style: top-center banner at 0.12-3.05 s, e.g. "रात के ठीक 3 बजे..." with the
  number in gold.
- `Title` style: `{\an5\pos(540,820)}` from 57.42 s to the end fade.

---

## 7. QC checklist before delivery
- `qa.probe_video`: duration ~59 s, 1080x1920, 30 fps, audio + video present.
- `qa.check_video(..., min_duration=45, max_duration=60)`: zero problems.
- Frame count from ffmpeg decode progress equals duration x 30 (1770).
- faststart: `moov` atom before `mdat`.
- `volumedetect`: no clipping; mean about -15 to -16 dB.
- View the QC contact sheet and full-res frames for: hook, a subtitle card, the title,
  mirror-ghost shot, twist shot, last frame. Check Devanagari shaping, caption
  position, highlights, no text over faces/key props, same room/cast/ghost.
- Caption sanity: list cards from the ASS, confirm no single-word cards and that the
  total matches the spoken lines.
- Report: file link, duration, resolution, fps, codecs, size, Hindi title, caption,
  5 hashtags, what was checked, and honest limitations. Do not claim to have
  listened/watched the whole film.

---

## 8. Publish (only when the user asks)
Credentials live in `secrets/client_secret.json` + `secrets/refresh_token.txt`
(never commit them; they are in `.gitignore`). Upload with `shorts.upload.upload_video`
(same as the bot):

```bash
.venv/bin/python - <<'EOF'
import json, os, sys
from pathlib import Path
sys.path.insert(0, ".")
cs = json.loads(Path("secrets/client_secret.json").read_text())["installed"]
os.environ["YOUTUBE_CLIENT_ID"] = cs["client_id"]
os.environ["YOUTUBE_CLIENT_SECRET"] = cs["client_secret"]
os.environ["YOUTUBE_REFRESH_TOKEN"] = Path("secrets/refresh_token.txt").read_text().strip()
os.environ["YOUTUBE_PRIVACY"] = "public"
from shorts import upload, state
title = "<Hinglish hook question>? | Hindi Horror Story"
desc = "<Hinglish 2-line caption>\n\n#HindiHorror #HorrorStory #AnimatedShort #HindiKahani #3AMHorror\n#shorts #horrorstories #hindihorror"
vid = upload.upload_video(Path("FINAL.mp4"), title=title, description=desc, tags=["hindi horror", "horror story", "animated short"], privacy="public")
st = state.load_state()
st["ideas"].append({"title": title, "premise": "<one-line premise>", "added": state.now_iso(), "video_id": vid})
st["uploads"].append({"title": title, "video_id": vid, "url": f"https://youtube.com/shorts/{vid}", "uploaded": state.now_iso()})
state.save_state(st)
print("https://youtube.com/shorts/" + vid)
EOF
```
The refresh token has upload-only scope, so `videos.list` status checks return 403;
do not treat that as a failed upload.
Afterwards commit `state/state.json` and push so the bot remembers the title.

---

## 9. Delivered films
| Film | File | YouTube | Notes |
| --- | --- | --- | --- |
| रात के 3 बजे अलमारी से कौन बुला रहा था? | `output/wardrobe_final/FINAL.mp4` (copy `FINAL.mp4`) | https://youtube.com/shorts/H0VAadtfF_0 | 59.00 s, 1080x1920, 30 fps, H.264/AAC, 20.27 MB, public upload 2026-12-21 |
| रात के 3 बजे टीवी अपने आप क्यों चला? | `output/tv_final/FINAL.mp4` | https://youtube.com/shorts/v1Ehhe2IVbU | 56.78 s, 1080x1920, 30 fps, H.264/AAC, 41.85 MB, 12 scenes + 3-beat ending, public upload 2026-12-21. Code: `shorts/tv_art.py`, `shorts/tv_scenes.py`, `tools/tv_voice.py`, `tools/tv_produce.py` |
| बिस्तर के नीचे क्या था? | `output/bed_final/FINAL.mp4` | https://youtube.com/shorts/omB52l4kLVU | 57.9 s, 1080x1920, 30 fps, H.264/AAC, 21.8 MB, public upload 2026-12-22. Code: `shorts/bed_art.py`, `shorts/bed_scenes.py`, `tools/bed_voice.py`, `tools/bed_produce.py` |
| आख़िरी ट्रेन के बाद की चाय (title: "Aakhri train ke baad ki chai") | `output/chai_final/FINAL.mp4` | https://youtube.com/shorts/tv6O3C0p3nU | 56.18 s, 1080x1920, 30 fps, H.264/AAC, 28.1 MB, public upload 2026-12-22. New world (Kamalpur station + chai tapri + home room) and new cast (Munna, Papa, woman in white saree); emotional-horror twist. Code: `shorts/chai_art.py`, `shorts/chai_scenes.py`, `tools/chai_voice.py`, `tools/chai_produce.py` |
| दादी का गलत पता (title: "Dadi ne har laash ko galat pata bataya") | `output/dadi_final/FINAL.mp4` | https://youtube.com/shorts/KQ3ZoxYEHT4 | 58.83 s, 1080x1920, 30 fps, H.264/AAC, 24.4 MB, public upload 2026-12-22. User's story: Dadi whispers a wrong address into every corpse's ear; grandson whispers the right one into Tauji's ear; the dead of 55 years come back; her own body is under the neem tree behind the Yamuna; evil smile ending. Code: `shorts/dadi_art.py`, `shorts/dadi_scenes.py`, `tools/dadi_voice.py`, `tools/dadi_produce.py` |

| बसंत टॉकीज़ — भाग 1 (title: "Theater me sabne mudkar mujhe dekha") | `output/theater_final/FINAL.mp4` (+ `thumb.jpg`) | https://youtube.com/shorts/5fWEJizrUgY | 64.27 s, 1080x1920, 30 fps, H.264/AAC, 32.61 MB (detail/atmosphere pass, rule 22; mux crf 25 + maxrate 4M; original code-synth music bed, rule 21), public upload 2026-12-23. First upload `hlAKclPyc4g` got a T-Series Content ID claim ("Muskaanein Jhooti Hai", blocked globally) because of the user's mp3; rebuilt audio with `tools/horror_bed.py` and re-uploaded. Custom thumbnail set failed with 403 (channel has no custom-thumbnail permission yet); YouTube auto-picked a frame. oEmbed 200 verified. User story: village theater, "Kanchana 2", Maa's phone warning, 360° turn. Multi-voice (Charon/Puck/Kore/Leda), user song bed from 1:17.5 (gain 0.42, ducked 6 dB, off at the turn), voice-bed gap 11.7 dB, qa none. Code: `shorts/theater_art.py`, `shorts/theater_fx.py`, `shorts/theater_scenes.py`, `tools/theater_voice.py`, `tools/theater_produce.py`, script `docs/theater_part1_script.md` |
| बसंत टॉकीज़ — भाग 2 (FINAL) "माँ का राज़" (title: "Maa ne 22 saal pehle behen kho di") | `output/theater2_final/FINAL.mp4` | https://youtube.com/shorts/XfJb5gtMeVY | 62.28 s, 1080x1920, 30 fps, H.264/AAC, 31.58 MB, public upload 2026-12-24. REAL Part 2 (new story + new art): the red-frock girl is Maa's little sister; 22 yrs ago Maa shut her eyes and ran; girl reaches out of the screen; Tina calls from the screen (5th voice Zephyr); Ravi runs out; at home Maa's eyes turn blood-red — "अब तुम भी... मेरे साथ चलो।" + "खत्म" card. New sprites: young_maa (calm/scared/shut + 2 walk frames), maa_back, maa_close(eye 0->1), ravi_run_back(step), frock_sprite, home_bg, screen_girl(reach), screen_tina(glitch). Voice rms -17.5 dBFS, bed -32.2 dBFS, gap 14.7 dB, qa none. Code: `shorts/theater2_art.py`, `shorts/theater2_scenes.py`, `tools/theater2_voice.py`, `tools/theater2_produce.py`, script `docs/theater_part2_script.md`. Note: earlier wrong Part 2 upload `5JRx9nhSWSk` reused Part 1 visuals — delete it in Studio (API has no delete scope). |

---

## 10. Story, character and voice-over upgrades (user feedback, 23 Dec 2026)

Weak points seen in "दादी का गलत पता" (fix these in every next film):
- Story: the rules are explained up front ("गाँव का यही दस्तूर था"), the twist is told, not shown. Hook line is long (14 words). Shots 4-8 are information only, with no scare by 8-12 s.
- Characters: only the narrator speaks. Dadi, Tauji and the boy have no own voice. Dadi has no lip movement in close-up speaking shots. Tauji and the ghosts are simple reused sprites.
- Voice-over: one voice (Charon) for all 14 lines, one `atempo 1.30` for everything, same echo on each line, no whisper/breath, flat delivery.

### Story
1. Hook line: 10 words or less, present tense, one wrong detail. Do not explain the rule yet. Show it break first.
2. Show, do not explain. Cut every line that tells backstory before shot 9. The twist must be visible in the art and spoken in the last 1-2 lines.
3. First odd/scary visual by 8-12 s. No pure-information shots; every shot moves the story one step.
4. Three beats only: normal -> rule broken -> consequence. Each line ends on a small question. Last line lands the moral or loops to line 1.
5. Snap test: read line 1 and the last two lines only. They must make sense together and make you want the middle.

### Characters
6. Every main character has a name, one want, one fear, one secret. Give each a distinct silhouette (height, build, hair, colour, one prop) so they read even in a blurry thumbnail.
7. At least 3 expressions per main character (calm, worry/fear, shock/anger) plus one key expression (evil smile, tears). Key close-up speaking shots get mouth shapes: 2-3 open/closed frames synced to the words.
8. Give each character a "tell" (Dadi's smile, Tauji's hand, the boy's grip). Repeat it early, change it at the twist.
9. Side characters (ghosts, crowd) must differ in height, build, clothing colour and pose. Never paste the same sprite twice next to itself.

### Voice-over
10. Separate voice takes for dialogue: narrator (Charon), Dadi (old, brittle voice), Tauji/ghost (slower, breathy, lower). Verify each take with STT.
11. Vary `atempo`: narration 1.10-1.18, dialogue 0.95-1.05. Whispered lines stay slow. Never one tempo for the whole film.
12. Hold 0.4-0.7 s of silence before the twist line; 0.2-0.3 s between dialogue turns.
13. One processing per speaker: narrator light EQ/compressor; indoor dialogue dry; Tauji/ghost at the gate = echo + low-pass; Dadi whisper = close, high-pass, no echo. Duck the music under dialogue.
14. Add breath, sigh or gasp where the art shows it. Keep the first word within 0.5 s.
15. Test the audio alone, without video. Check: no flat 5 s stretch, the twist line is the slowest and clearest, and the turn between speakers is easy to hear.

### Every film from now on (user feedback, 23 Dec 2026)
16. Whisper, ghost, old man, child, crowd = different voice each. Do not use the narrator voice for any whisper or side character. Give each role its own Gemini voice and tone. A whisper is a separate take in a lower, breathy voice. The narrator never whispers.
17. Voice is the loudest layer. Keep the voice peak near full scale, and keep the voice at least 6 dB above the music bed. `loudnorm` alone evens the loudness; check the voice-to-music gap, not only the final LUFS.
18. Lower the background. Use `MUSIC_GAIN` 0.40-0.45 (not 0.60-0.70) and `SFX_GAIN` 0.65-0.72 (not 0.86). Duck the music about 6 dB under dialogue. The scare SFX (boom, knock, gate) stay loud; the constant bed and ambient whispers go down.
19. Narration `atempo` 1.10-1.18. Do not use 1.30 for the whole film (Dadi film did this; it makes the voice thin and flat).
20. Quick mix check: listen on phone speaker at half volume. Every word must be clear without effort, and the music must sit behind the voice. If you must raise the volume to hear a line, the voice is too soft.
21. Background music (REVISED 23 Dec 2026): do NOT use `assets/music/user_horror_song.mp3` any more. That mp3 is the copyrighted track "Muskaanein Jhooti Hai" (Talaash, T-Series); YouTube Content ID claimed it on the theater film and blocked it globally (`hlAKclPyc4g`). Never put a copyrighted song under a film, even at low volume. Use the original code-synthesized bed: `tools/horror_bed.py` -> `make_bed(total, WORK / "music.wav")` (slow 72 BPM, D harmonic minor cabaret-horror: pad, walking bass, music-box melody, soft kick, brushes, vinyl crackle, ghost choir; RMS 0.060, no samples, no copyright). Same mood as before (slow, smoky, dark). In the mix add the bed at gain 1.0 and duck 6 dB under dialogue; keep the voice >= 6 dB above the bed (theater v2: gap 14.5 dB). Keep the synced scare SFX (boom, knock, gate, heartbeat). If the user ever wants a real song again, it must be royalty-free / licensed (e.g. YouTube Audio Library). `tools/song_bed.py` is kept only as a reference, do not call it.
22. Detail pass (user feedback, 23 Dec 2026: "animation style cheap lag raha hai, detailing add karo"). Flat fills alone look cheap. Before render: (a) bake soft lights + fine texture into every background (`theater_fx.add_light`, `texture`); (b) every frame runs `theater_fx.finish`: film grain 4-5, bloom on bright lights (raise `bloom_cut` to 205-215 on cream/beige sets so walls do not blow out), per-shot colour tint; (c) draw light shafts (`light_poly`), drifting dust (`motes`) and haze (`screen_haze`); (d) add second-layer detail: seat tufting, wall sconces, cracks/stains, curtains folds, cloth folds, hair shine, iris + glint + lashes, jewellery, food on plates. Keep faces above the caption zone.
23. Quick cuts (user feedback, 23 Dec 2026): short films must cut faster. Avoid 5-7 s locked shots. Average 1.5-3 s per cut: cut on every new line or emotion, add reaction inserts (eyes, hands, phone screen, feet), punch-ins on the same drawing (wider -> close), cutaways (door, clock, crowd) and 3-4 frame flashes on the scare beat. Keep the audio line running across cuts; do not cut mid-word. Final scare/turn can hold 3-5 s.
