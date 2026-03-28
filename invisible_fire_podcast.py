"""
invisible_fire_podcast.py — "The Invisible Fire" — Tuesday, odd weeks.

A show on Hermeticism, occultism, Gnosticism, and the esoteric traditions
that run beneath the surface of Western civilisation. For the intellectually
curious — not just the initiated.

Sources each week:
  - Curated RSS: Rune Soup, Glitch Bottle, Inner Traditions, Occult of Personality,
                 New Thinking Allowed, Ultraculture, Hermetic Library, JSTOR Daily
  - YouTube metadata: Esoterica, Angela's Symposium, Aeon Byte, Gnostic Informant,
                      Jason Jorjani, Glitch Bottle, Treadwell's, Manly P. Hall
  - Hacker News: occult history, Hermetics, Gnosticism, esotericism queries
  - Wikipedia leads: weekly featured articles on mystery traditions (opportunistic)

Cron (Tuesday 6am UTC, odd ISO weeks only):
  0 6 * * 2 cd ~/second-brain && venv/bin/python3 invisible_fire_podcast.py >> ~/logs/invisible_fire.log 2>&1

Guest rotation (week_num % 8):
  0 → The Hermeticist       — Corpus Hermeticum, prisca theologia, divine nous
  1 → The Gnostic Scholar   — Nag Hammadi, demiurge, Sophia, pneumatic vs hylic
  2 → The Jungian Analyst   — archetypes, shadow, alchemical individuation, collective unconscious
  3 → The Renaissance Mage  — Ficino, Agrippa, Pico, astral magic, planetary talismans
  4 → The Chaos Magician    — belief as a tool, results-based praxis, sigils
  5 → The Academic Skeptic  — historian of religion, why these systems survive and spread
  6 → The Fringe Conspiracist (chaos week) — secret societies, hidden currents, the real Illuminati
  7 → The Power Occultist   — Left-Hand Path, Thelema, personal dominion, the will to power

Usage:
  python3 invisible_fire_podcast.py              # full run
  python3 invisible_fire_podcast.py --dry-run   # script only
  python3 invisible_fire_podcast.py --force     # ignore week check
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

import feedparser
import requests
from bs4 import BeautifulSoup

from podcast_base import PodcastBase, GEMINI_API_KEY, MIN_SCRIPT_WORDS

SHOW_DIR = os.path.expanduser("~/invisible-fire")
LOOKBACK_DAYS = 14

# ---------------------------------------------------------------------------
# RSS / Podcast feeds — all esoteric, occult, hermetic
# ---------------------------------------------------------------------------

RSS_FEEDS = [
    # Core occult podcasts & blogs
    ("Rune Soup (Gordon White)",         "https://feeds.libsyn.com/35780/rss"),
    ("Occult of Personality",            "https://occultofpersonality.net/feed/podcast/"),
    ("Glitch Bottle (Alexander Eth)",    "https://www.glitchbottle.com/feed/"),
    ("New Thinking Allowed (Mishlove)",  "https://www.podbean.com/site/podcatcher/index/blog/v6yw2ycBmT0G"),
    ("Aeon Byte Gnostic Radio",          "https://feeds.feedburner.com/AeonByte"),
    # Publishers & scholars
    ("Inner Traditions Blog",            "https://www.innertraditions.com/blog/feed"),
    ("Ultraculture (Jason Louv)",        "https://ultraculture.org/feed/"),
    ("Hermetic Library",                 "https://hermetic.com/blog/feed"),
    # Academic crossover
    ("JSTOR Daily",                      "https://daily.jstor.org/feed/"),
    ("Aeon Magazine",                    "https://aeon.co/feed.rss"),
    # Broad consciousness / philosophy (esoteric edge)
    ("Rebel Wisdom",                     "https://feeds.buzzsprout.com/1004689.rss"),
    ("The Dissenter (Ricardo Lopes)",    "https://thedissenter.libsyn.com/rss"),
]

# ---------------------------------------------------------------------------
# YouTube channels — metadata only via yt-dlp (title + description)
# ---------------------------------------------------------------------------

YOUTUBE_CHANNELS = [
    ("Esoterica",           "https://www.youtube.com/@EsotericaChannel/videos"),
    ("Angela's Symposium",  "https://www.youtube.com/@AngelasSymposium/videos"),
    ("Aeon Byte Gnostic",   "https://www.youtube.com/@AeonByteGnosticRadio/videos"),
    ("Gnostic Informant",   "https://www.youtube.com/@GnosticInformant/videos"),
    ("Jason Jorjani",       "https://www.youtube.com/@JasonRezaJorjani/videos"),
    ("Glitch Bottle",       "https://www.youtube.com/@glitchbottle/videos"),
    ("Treadwell's London",  "https://www.youtube.com/@TreadwellsLondon/videos"),
    ("Manly P. Hall",       "https://www.youtube.com/@ManlyPHallArchive/videos"),
    ("Jason Louv",          "https://www.youtube.com/@JasonLouv/videos"),
    ("Hermetic Library",    "https://www.youtube.com/@HermeticLibrary/videos"),
]

# ---------------------------------------------------------------------------
# Guest personas — one per week (week_num % 8)
# ---------------------------------------------------------------------------

GUEST_PERSONAS = [
    # 0 — The Hermeticist
    (
        "The Hermeticist",
        "a visiting scholar steeped in the Corpus Hermeticum, Thoth-Hermes, and the prisca theologia — "
        "the idea that a single divine wisdom underlies all ancient traditions. She draws direct lines from "
        "Egyptian religion through Neoplatonism to Renaissance magic and the modern occult revival. "
        "Her signature move: finding the passage in Hermes Trismegistus that makes whatever is being discussed "
        "suddenly seem inevitable. She is erudite, measured, and subtly intoxicated by the beauty of the system."
    ),
    # 1 — The Gnostic Scholar
    (
        "The Gnostic Scholar",
        "a researcher who has spent years with the Nag Hammadi texts and knows the Valentinian emanations "
        "the way most people know their family. He is obsessed with the demiurge — the blind, arrogant creator "
        "god who thinks he made the world but is a second-rate craftsman. He sees the pneumatic spark in "
        "everyone, the trap of the archons everywhere, and Sophia's mistake echoing through every civilisation. "
        "He is sympathetic to the hylics, evangelistic about the pneumatics, and deeply suspicious of any "
        "tradition that makes peace with the material world too easily."
    ),
    # 2 — The Jungian Analyst
    (
        "The Jungian Analyst",
        "a depth psychologist who cannot hear a myth without immediately identifying the archetype, "
        "the shadow projection, or the alchemical stage it represents. For her, the occult is psychology "
        "externalised — the gods are complexes, the grimoire is the unconscious speaking in symbols, "
        "and individuation is the real Great Work. She has read more alchemy than most alchemists and "
        "finds the coniunctio more erotic than anything in the physical world. She bridges Jung, Hillman, "
        "and von Franz with whatever the hosts are discussing, and makes it feel inevitable."
    ),
    # 3 — The Renaissance Mage
    (
        "The Renaissance Mage",
        "a specialist in the Florentine Academy, Ficino's astral medicine, Pico della Mirandola's "
        "synthesis, and Cornelius Agrippa's three books of occult philosophy. He talks about planetary "
        "intelligences with the same matter-of-fact tone most people use for weather. He is fascinated "
        "by the moment in history when magic, philosophy, and Christianity were briefly reconciled, "
        "and mourns that it didn't last. He believes the Renaissance mages were the last people to take "
        "the whole structure seriously as a functioning system, and he wants to revive that project."
    ),
    # 4 — The Chaos Magician
    (
        "The Chaos Magician",
        "a pragmatist who does not care whether the spirits are real as long as the sigils work. "
        "He has read the Golden Dawn, the IOT, Peter Carroll, and the whole lineage — and his conclusion "
        "is that belief itself is the operative principle, not the doctrine. He is allergic to dogma, "
        "finds traditionalists entertaining, and gets results. He talks about paradigm-shifting the way "
        "other people talk about changing clothes. He is curious, irreverent, and genuinely experimental "
        "— he treats the occult as a testbed for the plasticity of consciousness, and he has data."
    ),
    # 5 — The Academic Skeptic
    (
        "The Academic Skeptic",
        "a historian of religion who does not practice anything but has read everything. She is not "
        "a debunker — she finds reductive materialism as intellectually unsatisfying as credulous belief. "
        "Her question is always: why did this system persist? What human need does it meet? What does "
        "its survival tell us about the structure of consciousness or the limits of official culture? "
        "She is respectful, genuinely curious, and occasionally devastates a cherished belief with one "
        "carefully cited counterexample. She makes the hosts defend their priors."
    ),
    # 6 — The Fringe Conspiracist (chaos week)
    (
        "The Uninvited Archivist",
        "a chaotic third voice who crashes the conversation with a briefcase full of documents nobody "
        "asked to see. He has a theory — a large, interconnected, surprisingly coherent theory — about "
        "the hidden currents running beneath Western history: the real function of the Rosicrucian "
        "manifestos, what the Venetian intelligence networks were actually doing, why certain bloodlines "
        "keep appearing in proximity to mystery schools, and what the occult revival of the 19th century "
        "was a cover for. He is NOT a raving lunatic. He cites his sources. Some of them are correct. "
        "He is entertaining, sometimes chilling, occasionally persuasive, and never entirely dismissible. "
        "He appears 6-8 times in the episode, each time advancing the thread, and he never lets it go."
    ),
    # 7 — The Power Occultist
    (
        "The Power Occultist",
        "a Left-Hand Path practitioner and strategic thinker who appears once every 8 weeks with a "
        "single agenda: explaining why every listener should be using these traditions to expand their "
        "personal power, right now. He draws on Thelema, Typhonian current, Setian philosophy, and "
        "a working knowledge of Machiavelli. He does not believe in cosmic justice, karma, or the "
        "balancing of scales. He believes in will, leverage, and the compounding returns of operating "
        "from a position of genuine self-knowledge. He is not a villain — he is simply someone who "
        "takes the 'as above, so below' principle and applies it to market position, social dynamics, "
        "and information asymmetry. He argues his case persuasively and without apology."
    ),
]


# ---------------------------------------------------------------------------
# The Invisible Fire
# ---------------------------------------------------------------------------

class TheInvisibleFire(PodcastBase):
    show_slug        = "invisiblefire"
    show_name        = "The Invisible Fire"
    show_description = "Hermeticism, Gnosticism, and the esoteric traditions beneath Western civilisation."
    show_dir         = SHOW_DIR
    host_a         = "Silas"
    host_b         = "Mara"
    voice_a        = "onyx"     # OpenAI: deep, resonant — the scholar
    voice_b        = "nova"     # OpenAI: warm, mysterious — the practitioner

    # Chaos / guest host (persona varies by rotation)
    host_c         = None
    voice_c        = "fable"    # OpenAI: dramatic, storytelling

    script_persona = (
        "a weekly deep-dive into Hermeticism, Gnosticism, and the esoteric traditions "
        "that have shaped Western civilisation from Alexandria to the present. "
        "Silas is a historian of ideas with a weakness for the irrational; Mara is a "
        "practitioner who insists the theory only matters if it changes something. "
        "The tone is rigorous but not academic — the hosts assume an intelligent general "
        "audience that has heard of Jung but hasn't necessarily read the Corpus Hermeticum. "
        "Every episode moves between scholarly depth and genuine applicability. "
        "The show never talks down to its audience, never sensationalises, and never pretends "
        "that certainty is available — but it makes a compelling case that these traditions "
        "deserve serious attention."
    )

    @staticmethod
    def get_guest_config() -> tuple[int, str, str]:
        """Return (persona_index, guest_name, guest_persona) for this week."""
        week_num = datetime.now(timezone.utc).isocalendar()[1]
        idx = week_num % 8
        name, persona = GUEST_PERSONAS[idx]
        return idx, name, persona

    def build_script(self, sources: list[dict]) -> str:
        from google import genai
        import textwrap as _tw

        persona_idx, guest_name, guest_persona = self.get_guest_config()
        is_three_host = persona_idx in (6, 7)  # chaos + power occultist get full 3-host

        client = genai.Client(api_key=GEMINI_API_KEY)
        source_block = "\n\n".join(
            f"[SOURCE: {s['title']}]\n{s['content'][:3000]}"
            for s in sources
        )

        if is_three_host:
            self.host_c  = guest_name
            prompt = _tw.dedent(f"""
                You are writing the complete script for one episode of "The Invisible Fire",
                {self.script_persona}

                This week features a surprise third voice: {self.host_c}.
                {guest_persona}

                HOSTS:
                - {self.host_a} (historian of ideas — first speaker)
                - {self.host_b} (practitioner — second speaker)
                - {self.host_c} (interloper — appears 6-8 times, drives a persistent thread)

                FORMAT — every single line must be one of:
                {self.host_a}: [dialogue]
                {self.host_b}: [dialogue]
                {self.host_c}: [dialogue]

                No stage directions. No headers. Pure dialogue only.

                {self.host_c} first appears within the opening 5 minutes.
                He/she has a specific agenda and never forgets it, even as the main topic shifts.
                {self.host_a} and {self.host_b} engage as equals — curious, sometimes pushed off-balance.

                REQUIREMENTS:
                - MINIMUM {MIN_SCRIPT_WORDS} words. Hard floor. This is a ~70-min show.
                - Structure: cold open (hook from one source) → thesis → 5-6 deep dives → synthesis → outro
                - Draw heavily on the source material but expand with historical and philosophical context.
                - Name real figures, texts, and traditions. Don't be vague.
                - The audience is intelligent. No dumbing down.

                SOURCE MATERIAL:
                {source_block}

                Write the full script now. Begin immediately with {self.host_a} speaking.
            """).strip()
        else:
            # Two-host with a named guest persona colouring the framing
            prompt = _tw.dedent(f"""
                You are writing the complete script for one episode of "The Invisible Fire",
                {self.script_persona}

                This week's framing lens is provided by an invisible guest perspective:
                {guest_persona}

                Let this perspective subtly colour how {self.host_a} and {self.host_b} approach
                the material — not as an explicit third voice, but as a gravitational pull on
                the conversation's angle, emphasis, and conclusions.

                HOSTS:
                - {self.host_a}: [dialogue]
                - {self.host_b}: [dialogue]

                FORMAT: every line must be one of the above two patterns. No stage directions. No headers.

                REQUIREMENTS:
                - MINIMUM {MIN_SCRIPT_WORDS} words. Hard floor.
                - Structure: cold open → thesis → 5-6 deep dives → synthesis → outro
                - Name real figures, texts, and traditions. Dense with real content.
                - Rigorous but not academic. The intelligent general audience is the target.

                SOURCE MATERIAL:
                {source_block}

                Write the full script now. Begin immediately with {self.host_a} speaking.
            """).strip()

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(temperature=1.0, max_output_tokens=32000),
        )
        return response.text

    def fetch_sources(self) -> list[dict]:
        sources = []
        sources += self._fetch_rss_feeds()
        sources += self._fetch_youtube_metadata()
        sources += self._fetch_hn_queries()
        print(f"  [Invisible Fire] Total sources: {len(sources)}")
        return sources

    # ------------------------------------------------------------------
    # RSS / podcast feeds
    # ------------------------------------------------------------------

    def _fetch_rss_feeds(self) -> list[dict]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)
        results = []
        for name, url in RSS_FEEDS:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:20]:
                    # Date filter — skip entries older than LOOKBACK_DAYS
                    published = entry.get("published_parsed") or entry.get("updated_parsed")
                    if published:
                        pub_dt = datetime(*published[:6], tzinfo=timezone.utc)
                        if pub_dt < cutoff:
                            continue
                    content = (
                        entry.get("summary", "")
                        or entry.get("content", [{}])[0].get("value", "")
                    )
                    content = re.sub(r"<[^>]+>", " ", content).strip()[:2500]
                    results.append({
                        "title": f"{name}: {entry.get('title', 'untitled')}",
                        "content": content,
                        "url": entry.get("link", url)
                    })
            except Exception as e:
                print(f"    [warn] RSS {name} failed: {e}")
        print(f"    RSS feeds: {len(results)} items (last {LOOKBACK_DAYS} days)")
        return results

    # ------------------------------------------------------------------
    # YouTube — metadata only (title + description via yt-dlp)
    # ------------------------------------------------------------------

    def _fetch_youtube_metadata(self) -> list[dict]:
        cutoff_str = (datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)).strftime("%Y%m%d")
        results = []
        for name, url in YOUTUBE_CHANNELS:
            try:
                proc = subprocess.run(
                    [
                        sys.executable, "-m", "yt_dlp",
                        "--flat-playlist",
                        "--playlist-end=20",   # fetch more so date filter has candidates
                        "--print-json",
                        "--no-warnings",
                        "--quiet",
                        url,
                    ],
                    capture_output=True, text=True, timeout=60,
                )
                for line in proc.stdout.strip().split("\n"):
                    if not line.strip():
                        continue
                    try:
                        v = json.loads(line)
                        upload_date = v.get("upload_date") or ""  # YYYYMMDD
                        if upload_date and upload_date < cutoff_str:
                            continue
                        title = v.get("title", "")
                        desc  = (v.get("description") or "")[:1500]
                        vid   = v.get("id", "")
                        results.append({
                            "title": f"{name} — {title}",
                            "content": f"Video: {title}\n\n{desc}",
                            "url": f"https://www.youtube.com/watch?v={vid}" if vid else url,
                        })
                    except json.JSONDecodeError:
                        continue
            except Exception as e:
                print(f"    [warn] YouTube {name} failed: {e}")
            time.sleep(1)
        print(f"    YouTube metadata: {len(results)} videos (last {LOOKBACK_DAYS} days)")
        return results

    # ------------------------------------------------------------------
    # Hacker News — occult / esoteric queries
    # ------------------------------------------------------------------

    def _fetch_hn_queries(self) -> list[dict]:
        queries = [
            "Hermeticism Gnosticism occult mysticism esoteric",
            "Carl Jung alchemy archetypes collective unconscious",
            "Renaissance magic Ficino Agrippa Neoplatonism",
            "Nag Hammadi Gnostic texts ancient religion mysteries",
            "secret societies Western esotericism history",
        ]
        seen, results = set(), []
        for query in queries:
            try:
                resp = requests.get(
                    "https://hn.algolia.com/api/v1/search",
                    params={
                        "query": query,
                        "tags": "story",
                        "numericFilters": "points>5",
                        "hitsPerPage": 10,
                    },
                    timeout=15,
                )
                for h in resp.json().get("hits", []):
                    oid = h.get("objectID")
                    if oid in seen:
                        continue
                    seen.add(oid)
                    title  = h.get("title", "")
                    url    = h.get("url", f"https://news.ycombinator.com/item?id={oid}")
                    points = h.get("points", 0)
                    results.append({
                        "title": f"HN: {title} ({points}pts)",
                        "content": f"Headline: {title}\nURL: {url}\nPoints: {points}",
                        "url": url,
                    })
            except Exception as e:
                print(f"    [warn] HN query failed: {e}")
        print(f"    HN stories: {len(results)}")
        return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The Invisible Fire — occult/esoteric Tuesday show")
    parser.add_argument("--dry-run", action="store_true", help="Script only, no audio/upload")
    parser.add_argument("--force",   action="store_true", help="Run regardless of week parity")
    args = parser.parse_args()

    week_num = datetime.now(timezone.utc).isocalendar()[1]
    if not args.force and week_num % 2 == 0:
        print(f"Week {week_num} is even — this is a psychology week. Skipping. Use --force to override.")
        sys.exit(0)

    os.makedirs(SHOW_DIR, exist_ok=True)

    persona_idx, guest_name, _ = TheInvisibleFire.get_guest_config()
    print(f"  [Invisible Fire] Week {week_num} | Guest lens: {guest_name} (persona {persona_idx})")

    show = TheInvisibleFire()
    result = show.run(dry_run=args.dry_run)

    # Upload feed.xml to R2 so it's served at lampkin.aidawedo.com/invisiblefire/feed.xml
    if result and not args.dry_run:
        feed_path = os.path.join(SHOW_DIR, "feed.xml")
        if os.path.exists(feed_path):
            show.upload_to_r2(feed_path, f"{show.show_slug}/feed.xml")
            print(f"  Feed uploaded: https://lampkin.aidawedo.com/{show.show_slug}/feed.xml")
