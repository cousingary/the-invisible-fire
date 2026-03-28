# the-invisible-fire

A weekly AI podcast on Hermeticism, Gnosticism, and the esoteric traditions beneath Western civilisation. Rigorous but not academic. Dense with real content — named figures, primary texts, lineages. For the intellectually curious, not just the initiated.

Runs every Tuesday on odd ISO weeks, alternating with [the-shadow-cabinet](https://github.com/cousingary/the-shadow-cabinet).

---

## What it covers

Two hosts — Silas and Mara — go deep on the Western esoteric tradition: the Corpus Hermeticum, Nag Hammadi, Renaissance magic, alchemy, Gnosticism, Kabbalah, chaos magic, and the academic study of why these systems survive. Every episode draws from a curated set of podcasts, blogs, publisher feeds, and YouTube channels — the best primary sources in the field.

Guest rotation (week % 8):

| Week | Guest lens |
|------|-----------|
| 0 | **The Hermeticist** — Corpus Hermeticum, prisca theologia, divine nous |
| 1 | **The Gnostic Scholar** — Nag Hammadi, demiurge, Sophia, pneumatic vs hylic |
| 2 | **The Jungian Analyst** — alchemy as psychology, individuation, collective unconscious |
| 3 | **The Renaissance Mage** — Ficino, Agrippa, Pico, astral magic, planetary talismans |
| 4 | **The Chaos Magician** — belief as a tool, results-based praxis, sigils |
| 5 | **The Academic Skeptic** — historian of religion; why do these systems survive? |
| 6 | **The Uninvited Archivist** *(3-host chaos week)* — secret societies, hidden currents, the real Illuminati |
| 7 | **The Power Occultist** *(3-host)* — Left-Hand Path, Thelema, personal dominion, the will to power |

Weeks 6 and 7 run three hosts — the guest takes a full co-host role and drives a persistent thread throughout the episode.

---

## Sources

Scraped fresh each run. 14-day lookback window.

**RSS / Podcasts:**
- Rune Soup (Gordon White)
- Occult of Personality
- Glitch Bottle (Alexander Eth)
- New Thinking Allowed (Jeffrey Mishlove)
- Aeon Byte Gnostic Radio
- Inner Traditions Blog
- Ultraculture (Jason Louv)
- Hermetic Library
- JSTOR Daily
- Aeon Magazine
- Rebel Wisdom
- The Dissenter

**YouTube channels (metadata + description):**
- Esoterica — Justin Sledge
- Angela's Symposium
- Aeon Byte Gnostic Radio
- Gnostic Informant
- Jason Reza Jorjani
- Glitch Bottle
- Treadwell's London
- Manly P. Hall Archive
- Jason Louv
- Hermetic Library

**Hacker News:** semantic queries on Hermeticism, Gnosticism, Renaissance magic, secret societies, Jungian alchemy.

---

## Architecture

```
RSS feeds + YouTube metadata (14-day window)
    + Hacker News (occult/esoteric queries)
          ↓
    Gemini Flash script (~9,000 words)
    Guest persona (week % 8) steers the angle
    Weeks 6 & 7: three-host format
          ↓
    Multi-speaker TTS → MP3
          ↓
    Cloudflare R2 (audio + feed.xml)
    Telegram notification
```

Built on [personal-podcast-engine](https://github.com/cousingary/personal-podcast-engine).

---

## Requirements

- Gemini API key (script generation + TTS)
- Cloudflare R2 bucket (audio + feed hosting)
- `ffmpeg` on the host machine
- Python packages: `feedparser`, `requests`, `yt-dlp`, `google-genai`, `boto3`

```
GEMINI_API_KEY=...
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
R2_BUCKET=podcast-audio
R2_PUBLIC_URL=https://your-r2-public-url
TELEGRAM_BOT_TOKEN=...   # optional
TELEGRAM_CHAT_ID=...     # optional
```

---

## Usage

```bash
python3 invisible_fire_podcast.py              # full run
python3 invisible_fire_podcast.py --dry-run   # script only, no audio
python3 invisible_fire_podcast.py --force     # ignore week parity check
```

Cron (Tuesday 06:00 UTC — runs only on odd ISO weeks, exits silently on even weeks):
```
0 6 * * 2 cd ~/second-brain && venv/bin/python3 invisible_fire_podcast.py >> ~/logs/invisible_fire.log 2>&1
```

Pair it with [the-shadow-cabinet](https://github.com/cousingary/the-shadow-cabinet) on the same Tuesday cron for automatic alternation.

---

## Related shows

- [the-shadow-cabinet](https://github.com/cousingary/the-shadow-cabinet) — Tuesday partner show: psychology, narcissism, parapsychology (even weeks)
- [mindstorm](https://github.com/cousingary/mindstorm) — Wednesday: mines a personal second brain
- [tubecap](https://github.com/cousingary/tubecap) — YouTube/podcast digest
- [personal-podcast-engine](https://github.com/cousingary/personal-podcast-engine) — the audio pipeline all shows run on
