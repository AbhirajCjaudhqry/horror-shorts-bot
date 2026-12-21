# Horror Shorts Bot

Daily 3 Hindi horror Shorts banata hai aur aapke YouTube channel par upload karta hai.

Pipeline:

1. **Story** — Gemini API (free) nayi Hindi horror story + 7 scenes + image prompts + title/description/tags likhta hai
2. **Voice** — Gemini TTS (Charon), ek request per scene line, har line STT se verify; edge-tts fallback
3. **Images** — Pollinations (free) har scene ki vertical image
4. **Video** — ffmpeg: 1080x1920, zoom/pan effect, Hindi captions (Noto Sans Devanagari), AAC audio
5. **Upload** — YouTube Data API v3 (OAuth refresh token)
6. **State** — `state/state.json` purani titles yaad rakhta hai (no repeat)
7. **Schedule** — GitHub Actions roz 08:00 IST par chalata hai

## Cinematic 2D film pipeline (manual / Freebuff shorts)

Roz wale bot se alag, bade quality wale 13-shot 2D animated shorts is method se bante hain:

- **`PLAYBOOK.md`** — poora saved method: locked story + design bible, 13-shot beat sheet, per-line Gemini voice + STT check, timeline, code-drawn art, synced SFX/music, ASS captions, render, QC aur upload.
- **Code**: `shorts/wardrobe_art.py`, `shorts/wardrobe_scenes.py`, `tools/wardrobe_voice.py`, `tools/wardrobe_produce.py`
- **Pehli film**: *Raat ke 3 baje almari se kaun bula raha tha?* — `output/wardrobe_final/FINAL.mp4` — https://youtube.com/shorts/H0VAadtfF_0

Naya short banane ke liye `PLAYBOOK.md` follow karo aur in modules ko naye naam se copy karke nayi story/art/scenes banao.

## Required GitHub secrets

Repo → Settings → Secrets and variables → Actions → **New repository secret**:

| Name | Value |
| --- | --- |
| `GEMINI_API_KEY` | Google AI Studio API key |
| `YOUTUBE_CLIENT_ID` | Google Cloud OAuth Desktop client ID |
| `YOUTUBE_CLIENT_SECRET` | Google Cloud OAuth Desktop client secret |
| `YOUTUBE_REFRESH_TOKEN` | `tools/youtube_auth.py` se mila refresh token |
| `POLLINATIONS_API_KEY` | (optional) Pollinations key, bina key images slow hoti hain |

Optional repo **Variables**: `YOUTUBE_PRIVACY` (`private` ya `public`), `GEMINI_MODEL`.

## YouTube login (refresh token)

```bash
# Step 1: auth URL banao
python tools/youtube_auth.py --client-secret client_secret.json --url

# URL kholo, approve karo. Browser http://localhost:8765/?... par fail karega.
# Address bar ka poora URL copy karo.

# Step 2: code exchange karo
python tools/youtube_auth.py --client-secret client_secret.json --code "<full redirect url>"
```

Jo token print hota hai, use `YOUTUBE_REFRESH_TOKEN` secret me daalo.

## Manual run

GitHub → Actions → **Daily Horror Shorts** → **Run workflow** (count badal sakte ho).

Local test (bina upload):

```bash
pip install -r requirements.txt
python -m shorts.main --count 1 --no-upload
```

## Notes

- `YOUTUBE_PRIVACY` ka default `private` hai. Naye Google Cloud project ki API se upload kiye video pehle private/restricted rehte hain jab tak Google audit na kare — YouTube Studio me visibility check karte raho.
- Bina `POLLINATIONS_API_KEY` images me ~45 sec ka gap hota hai.
