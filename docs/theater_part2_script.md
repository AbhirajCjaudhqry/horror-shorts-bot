# Basant Talkies — Part 2 (FINAL): "माँ का राज़" — locked script

**Format:** Short · 62 s · 9:16 · 1080×1920 · 30 fps · 5 voices
**Voices:** narr=Charon, ravi=Puck, maa=Kore, girl=Leda, tina=Zephyr (screen/phone filter)
**Music:** `tools/horror_bed.py` (original synth bed). **SFX:** code synth in `tools/theater2_produce.py`.
**End part:** yes — ends on "खत्म", no Part 3 card.

Premise: the red-frock girl is Maa's little sister. 22 years ago Maa shut her eyes and ran;
the girl stayed in Basant Talkies. Now the girl is on the screen, Tina's voice comes out of it,
Ravi runs home with eyes shut — and Maa's eyes are the girl's. The girl wants a companion.

## Locked lines (21 lines, 5 voices, 51.45 s raw)

| # | Shot | Role | Line |
|---|------|------|------|
| 1 | 1 | narr | बसंत टॉकीज़... जहाँ फ़िल्म कभी ख़त्म नहीं होती। |
| 2 | 1 | narr | पिछली बार... मैंने उसकी आँखों में देख लिया था। |
| 3 | 2 | ravi | माँ... टीना नहीं है यहाँ। |
| 4 | 2 | narr | हॉल खाली था। पर स्क्रीन पर... कोई था। |
| 5 | 3 | narr | तभी दरवाज़े पर... माँ आ गईं। |
| 6 | 3 | maa | बसंत टॉकीज़?! बेटा... तुम यहाँ कैसे? |
| 7 | 4 | maa | बाईस साल पहले... मैं यहाँ अपनी छोटी बहन के साथ आई थी। |
| 8 | 4 | narr | लाल फ्रॉक पहनी थी उसने। |
| 9 | 5 | maa | फ़िल्म के बीच... सब मेरी तरफ़ मुड़ गए। |
| 10 | 5 | maa | मैंने आँखें बंद कर लीं... और भाग आई। |
| 11 | 5 | maa | वो वापस नहीं आई। |
| 12 | 5 | narr | सिर्फ़ उसकी लाल फ्रॉक... उसी सीट पर रह गई। |
| 13 | 6 | girl | दीदी... तूने मुझे अकेला छोड़ दिया। |
| 14 | 7 | girl | भैया... टीना को भी बुला लूँ? |
| 15 | 7 | tina | भैया... एक बार... देख लो। |
| 16 | 8 | narr | मैं आँखें बंद करके... भागा। |
| 17 | 8 | narr | दरवाज़ा... ज़ोर से बंद हुआ। |
| 18 | 9 | narr | घर पहुँचा... तो माँ मुस्कुरा रही थीं। |
| 19 | 9 | ravi | माँ... तुम ठीक हो? |
| 20 | 9 | narr | पर उनकी आँखों में... वही लड़की थी। |
| 21 | 9 | girl | अब तुम भी... मेरे साथ चलो। |

## 9 shots (new art in `shorts/theater2_art.py`, scenes in `shorts/theater2_scenes.py`)

1. **Hook** — close on the red frock alone on a seat, screen flicker, pill "बसंत टॉकीज़ · भाग 2"; slow push + sway.
2. **Ravi alone** — aisle, phone to ear, "माँ कॉलिंग..." pill, vibrating phone, empty Tina seat, cold blue phone glow.
3. **Maa arrives** — corridor; Maa walks in (bob + sway walk-in), stops dead, red hall light on her.
4. **Flashback 22 years ago** — sepia hall, young Maa (yellow kameez, braid, red dupatta) + little sister (red frock) walk down the aisle, sit, the girl's hand reaches for Maa's; pill "22 साल पहले".
5. **The loss** — beat A: young Maa, hands over her eyes, runs out (sepia, shaking camera); cut on "वो वापस नहीं आई" to the red frock settling on the empty seat.
6. **Girl on the screen** — screen fill; the red-frock girl's face, one arm reaching out of the screen (grows with the line); Ravi's dark silhouette at the foot of the screen.
7. **Tina on the screen** — Tina's face flickering, open-mouth pulse, glitch bars/tears, static specks; Ravi shaking.
8. **Escape** — corridor; Ravi runs away from behind (2-step run cycle, bob, tilt); hall door leaf slams shut with flash; red crack dies.
9. **Home + turn** — home room: Maa's back (green saree, bun) → turns to face → close-up: warm smile, eyes turn blood-red with veins, red glow; then black + "खत्म / बसंत टॉकीज़" card.

## Sound design (code synth)

- Bed: `horror_bed.py` (D harmonic minor, 72 BPM) under all lines; duck 0.50 (girl 0.40); near-out in shots 2–3; off when the eyes change.
- SFX: projector + heartbeat + boom (hook); phone vibrate/ping/crackle (2); footsteps + thali + heartbeat (3); crowd murmur/laugh + music-box notes for the memory (4); running steps + child laugh + boom (5); tape squeal + boom + whoosh + whisper (6); glitch static bursts + boom + heartbeat + breath (7); running steps + heavy door slam thud + boom + heartbeat (8); heartbeat, creak, rising tone + boom at the eye turn, final heartbeats, black-card boom (9).
- Levels (measured): voice rms −17.5 dBFS, bed under voice −32.2 dBFS, gap 14.7 dB; loudnorm −14 LUFS, TP −1.5 dB.

## Art direction (locked)

- Look: Part 1 palette carried over — deep black, amber screen, red frock, warm skin; blood-red eyes only at the end.
- New sprites: `young_maa(expr, step)` (calm/scared/shut, 2 walk frames), `maa_back()`, `maa_close(eye)`, `ravi_run_back(step)`, `frock_sprite()`, `home_bg()`, `screen_girl(t, reach)`, `screen_tina(t, glitch)`, `screen_static(t)`, `sepia()`.
- Finish per shot: grain 4.6–5.2, bloom 0.30–0.34, warm tint for sepia shots, cold tint for screen shots.

## Delivery

- Output: `output/theater2_final/FINAL.mp4` — 62.28 s, 1080×1920, 30 fps, H.264/AAC, 31.58 MB.
- Title: "Maa ne 22 saal pehle behen kho di" (34 chars, Pair A).
- Note: the first (wrong) Part 2 upload `5JRx9nhSWSk` reused Part 1 visuals; remove it in YouTube Studio (API token has no delete scope).
