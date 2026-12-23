# बसंत टॉकीज़ — भाग 1: "थिएटर में सबने मुझे घूमकर देखा"

Series: **बसंत टॉकीज़** (3 parts). This file = full script of **Part 1 only**.
Format: 1080x1920, 30 fps, flat 2D code-drawn art (Pillow), target 58–60 s, 18 short voice lines.
Rules: PLAYBOOK.md section 10 (rules 1–21).
Note: The theater's sound is NORMAL in this story. Whisper / separate voices = voice-over style only (rules 10, 11, 16).

## Title / description
- Title: `Theater me sabne mudkar mujhe dekha` (35 chars)
- Alt title: `Kanchana 2 dekhne gaye, sab mud gaye` — too long; keep the first.
- Description: "Gaon ke ekmatra theater Basant Talkies me 'Kanchana 2' ka show chal raha tha. Sab theek tha... jab tak maa ka phone nahi aaya. Part 1. Part 2 jald aayega."
- Hashtags (description only): #hindihorror #horrorstories #hindikahani #shorts

## Story (Part 1)
Gaon ka ekmatra theater, Basant Talkies. "Kanchana 2" ka show hai, hall bhara hua hai, sab hans rahe hain. Ravi aur uski chhoti behen Tina bhi popcorn lekar baithe hain. Sab theek hai.

Interval me Ravi bahar popcorn lene jata hai. Lautte waqt seedhi par ek chhoti ladki akele baithi milti hai — lal frock, nange paon, koi popcorn nahi. Wo Ravi se kehti hai: "Bhaiya, tumhari aankhein bahut achi hain." Ravi hanskar uski aankhon me dekhta hai aur poochta hai, "Tu akeli hai?" Ladki dheere se bolti hai: "Ab nahi."

Wo wapas apni seat par baithta hai. Film chalti hai. Phir maa ka phone aata hai. Maa poochti hai kahan hai. Wo bolta hai theater me, behen ke saath. Maa ka pehla sawal: "KauN-sa theater? Basant Talkies?" Phir wo cheekhti hai: "Wahan se turant nikal ja! Aur kisi ki aankhon me mat dekhna! Kisi ki bhi!"

Maa ke bolte hi film ruk jaati hai. Har seat ghoomne lagti hai, har sir Ravi ki taraf mudta hai, screen ki heroine bhi. Aur uske kaan ke paas wahi ladki phusphusati hai: "Par bhaiya... tumne to meri aankhon me dekh liya tha." Black. "Bhag 2".

## Characters
| Role | Name | Age | Look | Want | Fear | Secret | Tell |
|---|---|---|---|---|---|---|---|
| Narrator = Ravi (older voice) | Ravi | 16 | Thin, faded blue school shirt, white collar, dark pants, hair on forehead | Behen ko film dikhana, popcorn khana | Kuch galat hone ka ehsaas | Usne ladki ki aankhon me dekh liya (story ka core) | Ticket ka kona chabata hai; aakhir me ticket gir jaata hai |
| Sister | Tina | 9 | Yellow frock, do choti, laal ribbon, popcorn tub | Popcorn aur bhaiya | Andhera | Usse ladki dikhti hai par wo nazar nahi aati | Ravi ki baazoo pakadna |
| Mother | Maa | 45 | Green cotton saree, yellow kitchen bulb, steel thali | Beta ghar aaye | Basant Talkies ka naam | Wo jaanti hai us theater me kya hota hai (Part 2 ka seed) | Haath ki thali jhuk jaati hai |
| Little girl | Lal-frock ladki | ~8 | Red frock, bare feet, two loose plaits, no popcorn, still as a doll | Kisi ki aankhein | — | Wo hall ki nahi hai | Sirf aankhon se bolti hai; smile nahi badalti |
| Crowd | Hall ke log | 8–70 | 24+ different people (age, build, shirt colour) — normal, laughing, eating | Film dekhna | — | Aakhir me sab Ravi ki taraf mudte hain | Normal me shor, turn par ekdum chup |
| Screen | Heroine (Kanchana 2) | — | Saree, bright film frame (flat art) | — | — | Film rukne par wo bhi Ravi ko dekhti hai | Screen ki roshni |

## Voice cast (separate Gemini voice + separate chain per role)
| Role | Voice | atempo | Chain / tone |
|---|---|---|---|
| Narrator (Ravi, older) | Charon | 1.14 | highpass 65, +3.5 dB @110, +1.6 dB @3k, comp 3:1, very short room tail (-22 dB) |
| Ravi (live phone, L12, L14) | Puck | 1.00 | boy voice, hushed, phone band-pass 320–3400 Hz, soft clip, breath before line, dry |
| Maa (phone, L1, L13, L15) | Kore | 1.06–1.10 | adult female, phone band-pass 320–3400 Hz, small-speaker comp; L1 = slow, dry fear; L13–15 = fast, breaking, loudest |
| Lal-frock ladki (L7, L9, L18) | Leda | 0.90 | child whisper, close mic, highpass 180, NO echo; L7 sweet, L9 flat, L18 slow + satisfied |
| Crowd whisper (turn) | Fenrir/Kore/Zephyr/Enceladus layered | 0.90 | 6+ takes, pan L→R, unintelligible ("देखो...", "आ गया..."), low |
| Film dialogue (normal) | Enceladus + Zephyr | 1.00 | bright comedy timing, muffled-loud from hall speaker, hall reverb |

## Music + mix (user's song only)
- Bed: `tools/song_bed.py` → `make_bed(total, WORK / "music.wav")`. Start 1:17.5 (quiet break ~1.6 s after film start), **beat drops at 1:24 = 6.5 s into the film** (lands right as the hall interior opens and the normal fun starts). Gain 0.42 (RMS ≈ -22 dBFS). Add at gain 1.0.
- Duck bed -6 dB under dialogue/narration. At the phone call (S9–S10) drop bed to about -16 dB. Cut song completely at the turn (S12 start) so only seat creaks + whispers remain; fade-out on black.
- SFX_GAIN 0.68. Scare hits (projector death, boom, neck cracks, final hit) = full, dry.
- Normal section = real happy noise: crowd laughter, film dialogue, popcorn crunch, seat creaks. Turn section = those all stop in one cut. The contrast is the scare.
- Voice peak near full scale, voice ≥ 6 dB above bed (rule 17).

## Lines (18)
| # | Shot | Speaker | Line | Notes |
|---|---|---|---|---|
| L1 | 1 | Maa (phone, slow, dry) | किसी की आँखों में मत देखना। | HOOK. Cold open on phone glow. 0.4 s silence after, then boom + title card |
| L2 | 2 | Narrator | दो घंटे पहले, सब कुछ ठीक था। | Flashback bridge |
| L3 | 3 | Narrator | गाँव के इकलौते थिएटर में 'कंचना 2' का शो चल रहा था। | Normal |
| L4 | 3 | Narrator | हॉल भरा था। सब हँस रहे थे, पॉपकॉर्न उड़ रहा था। | Normal, happy |
| L5 | 4 | Narrator | इंटरवल हुआ। मैं पॉपकॉर्न लेने बाहर निकला। | |
| L6 | 5 | Narrator | लौटते वक़्त सीढ़ी पर एक छोटी लड़की अकेली बैठी थी। | First odd visual |
| L7 | 5 | Lal-frock ladki (whisper) | भैया... तुम्हारी आँखें बहुत अच्छी हैं। | She looks up. Sweet, slow |
| L8 | 5 | Narrator | मैंने उसकी आँखों में देखा। पूछा — तू अकेली है? | THE plant: he looks into her eyes |
| L9 | 5 | Lal-frock ladki (whisper) | अब नहीं। | Tiny smile. 0.5 s silence after |
| L10 | 6 | Narrator | मैं सीट पर लौटा। फ़िल्म फिर शुरू हुई। | Sees empty steps, sits, normal again |
| L11 | 7 | Narrator | तभी जेब में फ़ोन बजा। माँ का नाम। | Phone glow: "माँ कॉलिंग..." |
| L12 | 7 | Ravi (phone, hushed) | हैलो माँ... मैं थिएटर में हूँ। बहन के साथ। | Boy voice |
| L13 | 8 | Maa (phone, sharp) | थिएटर?! बसंत टॉकीज़? बेटा, वहाँ से तुरंत निकल जा! | Cut home: thali slips |
| L14 | 9 | Ravi (phone) | हाँ माँ...? | Small, scared. 0.3 s pause after |
| L15 | 9 | Maa (phone, fast, breaking) | और किसी की आँखों में मत देखना! किसी की भी! | On "मत देखना" projector dies |
| L16 | 10 | Narrator | माँ के बोलते ही फ़िल्म रुक गई। | Screen freezes, then shows the hall |
| L17 | 11 | Narrator | हर सीट घूमने लगी। हर सिर मेरी तरफ़। स्क्रीन की हीरोइन भी। | 0.5 s silence before |
| L18 | 12 | Lal-frock ladki (whisper, close) | पर भैया... तुमने तो मेरी आँखों में देख लिया था। | Dry, no echo. Hard cut to black + "भाग 2" |

Snap test (L1 → L18): "Kisi ki aankhon me mat dekhna... par bhaiya, tumne to meri aankhon me dekh liya tha." — loops perfectly.

## Shot table (target 59 s)
| # | Time | Visual | Voice | SFX | Music |
|---|---|---|---|---|---|
| 1 | 0.0–5.0 | Black. Ravi's face lit from below by phone glow, hall dark behind him. Phone screen: "माँ कॉलिंग...". Behind him in the dark, rows of seats — many pairs of white eyes slowly open. Cut to black + title: "बसंत टॉकीज़ — भाग 1". | L1 | phone crackle, 0.4 s silence, deep boom, low hit on title | Bed starts quiet (77.5) |
| 2 | 5.0–9.4 | Evening exterior: Basant Talkies — peeling cream wall, hand-painted red board "आज: कंचना 2", marigold bulb, poster wall, people going in. Ravi (blue shirt, ticket corner in mouth) and Tina (yellow frock, red ribbons, holding his sleeve) walk in. | L2 | cycle bell, villagers' chatter, film hum from inside, projector chatter | **Beat drops at 6.5 s** |
| 3 | 9.4–15.8 | Hall wide: packed with ~24 different people, warm screen light, screen shows bright film (heroine + hero, comedy beat). Fan turns. People laugh, popcorn flies, Tina laughs, Ravi laughs. Far left in the dark aisle: tiny red-frock girl sits alone, still, looking toward Ravi's row. | L3, L4 | loud crowd laughter, film dialogue (muffled-loud), popcorn crunch, seat creaks, fan | Bed with beat, ducked |
| 4 | 15.8–19.6 | Insert: film frame freezes/skips one beat (projector flicker); audience laughs again; then corridor at interval: Ravi at popcorn counter, old counterman, yellow bulb, cobwebbed old posters on wall, two tubs. | L5 | interval murmur, popcorn machine, cash tin, footsteps | Bed |
| 5 | 19.6–28.4 | Back on the aisle steps: red-frock girl alone, bare feet, no popcorn, hands on knees, screen light flickering on her face. Ravi stops. She looks up — close-up: huge dark eyes, in her pupils the glowing hall and Ravi's small reflection. He smiles, bends a little, looks INTO her eyes. Her lips barely move: "अब नहीं." 0.5 s hold. | L6, L7, L8, L9 | footsteps stop, film murmur, cold whisper layer enters, seat creak, heartbeat, soft boom on "अब नहीं" | Bed ducks low under whispers; one string-like low tone |
| 6 | 28.4–32.4 | Ravi back in seat, Tina grabs popcorn, film running normal, projector beam flickers. Ravi glances left: aisle steps are empty. He sits, shakes off the feeling. | L10 | projector start, film sound back up, small laughs, seat creak | Bed back to normal level |
| 7 | 32.4–37.4 | Phone buzzes in his pocket; inset: screen "माँ कॉलिंग...". Ravi pulls it out, bends low, other hand over mouth, answers. Phone glow on his face; behind, audience keeps watching the film. | L11, L12 | vibration, ring cut, click, phone crackle, his breath | Bed ducks; film sound fades under phone call |
| 8 | 37.4–41.6 | CUT HOME: kitchen, yellow bulb, Maa in green saree, steel thali + ladle in hand, phone at ear. She freezes mid-step; ladle slips; her eyes go wide; she grips the wall/door. | L13 | phone small-speaker crackle, thali clatter, her gasp | Bed low, ducked |
| 9 | 41.6–45.4 | Hall: Ravi bent, phone at ear, confused; behind him the laughter thins out, head by head — the hall falls silent; someone stops mid-laugh, mouth open. He whispers "हाँ माँ...?" Maa's warning hits; on the last word the projector dies (whirr down). | L14, L15 | laughter fading, then dead silence, his whisper, phone crackle, projector death thunk | Bed drops out on projector death |
| 10 | 45.4–49.4 | Screen: film frame freezes on heroine's smiling close-up; screen tears and glitches; the frame swaps — the screen now shows the hall from the front, and the heroine turns her head to look straight at Ravi's seat. | L16 | silence, tape squeal, screen pop, low boom | Silence (no bed) |
| 11 | 49.4–54.0 | Wide: every seat swivels on its base (creak, creak, creak), every head turns to Ravi — 180°, 360°, bodies twisted, necks stretched, different ages, white eyes, slow smiles. On screen the heroine is now pressed flat against the glass, watching. Ravi frozen, ticket slips from his fingers. | L17 (after 0.5 s silence) | layered seat creaks, neck cracks, crowd whisper rising, heartbeat, deep boom at "स्क्रीन की हीरोइन भी" | Silence → low drone rises under whisper |
| 12 | 54.0–59.0 | Push-in on Ravi: phone still at his ear, blue glow + white screen glow. In the aisle seat beside him sits the red-frock girl — white eyes, tiny smile, bare feet swinging. All around, the turned heads stare. She leans to his ear. Hard cut to BLACK on her last word. 1.2 s black card: "भाग 2". | L18 | crowd whisper reaches peak, then stops on her line; dry close whisper; one final low hit on cut; song fade-out 1.5 s | fade-out on black |

## Art notes (new world "theater")
- Palette: exterior dusk indigo `#1b1f3b`, dusty ochre road, peeling cream `#d8c79a`, marigold bulb `#f6b23a`, marigold-lit poster red `#b0231f`; hall teal-black `#0e1b1f`, seat red `#6e1f24`, screen warm yellow-green `#f0e2b6`; phone glow cold blue `#8fc4ff`; mother kitchen warm yellow `#f2c66d` + steel `#b9c2c8`; turn palette goes white-cold `#eaf4f4` on eyes.
- New files: `shorts/theater_art.py`, `shorts/theater_scenes.py`, `tools/theater_voice.py`, `tools/theater_produce.py`. No old sprites or characters.
- The hall must feel normal and warm first: colourful villagers (different ages, shirt colours, poses — never the same sprite twice), popcorn, fan, bright film frame.
- Red-frock girl: the only big red spot in the dark aisle; bare feet; never blinks; in close-up her pupils carry the whole glowing hall.
- Eyes: normal section = normal eyes; turn = white eyes with tiny dark pinpricks; different eye shapes for different people.
- Captions: Devanagari ASS (Mukta) with gold highlight on: आँखों, देखना, थिएटर, कंचना 2, पॉपकॉर्न, लड़की, फ़ोन, माँ, बहन, सीट, घूमने, स्क्रीन, हीरोइन.
- Thumbnail: hall of turned heads, white eyes facing Ravi, screen glowing behind (shot 11/12).

## Part 2 seed (not written yet)
Why does Maa know Basant Talkies? Because 22 saal pehle wo bhi ek baar us hall me baithi thi, apni chhoti behen ke saath. Wo bach gayi kyunki usne aankhein band kar li thi. Uski behen — laal frock me — wapas nahi aayi. Part 2: Ravi ko aankhein bacha ke Tina ko bahar nikalna hai; par Tina ne screen dekhi thi.

## Checks before render
- STT pass on every line (qa.voice_matches), separate voice file per role.
- Audio-only listen: normal section sounds happy (laughs, film, popcorn), phone section sparse, turn section cold and quiet, final whisper dry and clear.
- qa.check_video: no problems; 1080x1920, 30 fps; captions match lines.
