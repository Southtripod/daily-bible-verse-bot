"""Bible service for fetching verses online and accessing offline datasets with high-performance caching."""

import json
import random
import logging
import datetime
import asyncio
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Any
from collections import OrderedDict
import aiohttp
from config import Config
from bible_books import find_book, get_book_by_id, get_adjacent_chapter, BookInfo
from image_service import image_service

logger = logging.getLogger(__name__)

DATA_PATH = Path(__file__).resolve().parent / "data" / "curated_verses.json"


@dataclass
class BibleVerse:
    """Represents a Bible verse object."""

    reference: str
    text: str
    translation: str = "WEB"
    topic: Optional[str] = None
    reflection: Optional[str] = None
    image_url: Optional[str] = None
    image_path: Optional[str] = None
    icon_title: Optional[str] = None
    source: str = "curated"

    def clean_text(self) -> str:
        """Clean extra spaces, newlines, and quotes from verse text."""
        cleaned = " ".join(self.text.strip().split())
        return cleaned.strip('"\'')


@dataclass
class BibleChapter:
    """Represents a full chapter of scripture."""

    book: str
    book_id: str
    chapter: int
    verses: list[dict[str, Any]]
    translation: str = "WEB"
    source: str = "api"


class BibleService:
    """Provides ultra-fast methods to look up Bible verses via memory cache, API, and offline fallback."""

    def __init__(self, data_file: Optional[Path] = None):
        self.data_file = data_file or DATA_PATH
        self._curated_by_ref: dict[str, dict[str, Any]] = {}
        self.curated_verses: list[dict[str, Any]] = self._load_curated_data()
        
        # High-performance in-memory LRU caches
        self._verse_cache: OrderedDict[tuple[str, str], BibleVerse] = OrderedDict()
        self._chapter_cache: OrderedDict[tuple[str, int, str], BibleChapter] = OrderedDict()
        self._daily_cache: dict[tuple[str, str], BibleVerse] = {}
        
        # Persistent HTTP ClientSession for connection reuse and keep-alive
        self._session: Optional[aiohttp.ClientSession] = None
        self._MAX_VERSE_CACHE = 1000
        self._MAX_CHAPTER_CACHE = 300

    def _load_curated_data(self) -> list[dict[str, Any]]:
        """Loads curated offline verses from JSON and creates O(1) hash index."""
        if not self.data_file.exists():
            logger.warning(f"Curated verses file not found at {self.data_file}")
            return []
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        ref = item.get("reference", "")
                        norm_ref = ref.replace(" ", "").lower()
                        self._curated_by_ref[norm_ref] = item
                        bk = item.get("book", "").replace(" ", "").lower()
                        ch = item.get("chapter", "")
                        v = item.get("verse", "")
                        if bk and ch and v:
                            self._curated_by_ref[f"{bk}{ch}:{v}"] = item
                    return data
                return []
        except Exception as e:
            logger.error(f"Error loading curated verses: {e}")
            return []

    async def _get_session(self) -> aiohttp.ClientSession:
        """Returns or creates a persistent aiohttp ClientSession with connection pooling."""
        if self._session is None or self._session.closed:
            connector = aiohttp.TCPConnector(
                limit=100,
                limit_per_host=20,
                keepalive_timeout=60.0,
                ttl_dns_cache=300,
            )
            timeout = aiohttp.ClientTimeout(total=4.0, connect=1.5, sock_read=3.0)
            self._session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={"User-Agent": "DailyBibleBot/1.0 (https://github.com)"},
            )
        return self._session

    async def close(self) -> None:
        """Closes the persistent HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()

    def _cache_verse(self, cache_key: tuple[str, str], verse: BibleVerse) -> None:
        """Stores a verse in the LRU cache."""
        if cache_key in self._verse_cache:
            self._verse_cache.move_to_end(cache_key)
        self._verse_cache[cache_key] = verse
        if len(self._verse_cache) > self._MAX_VERSE_CACHE:
            self._verse_cache.popitem(last=False)

    def _cache_chapter(self, cache_key: tuple[str, int, str], chapter: BibleChapter) -> None:
        """Stores a chapter in the LRU cache."""
        if cache_key in self._chapter_cache:
            self._chapter_cache.move_to_end(cache_key)
        self._chapter_cache[cache_key] = chapter
        if len(self._chapter_cache) > self._MAX_CHAPTER_CACHE:
            self._chapter_cache.popitem(last=False)

    async def get_verse_by_reference(
        self, reference: str, translation: str = "web"
    ) -> Optional[BibleVerse]:
        """
        Fetches any Bible verse by reference (e.g. 'John 3:16', 'Psalm 23:1-4').
        Checks in-memory cache and curated dataset for instant 0ms responses,
        falling back to fast online API with persistent connection pooling.
        """
        clean_ref = reference.strip()
        norm_ref = clean_ref.replace(" ", "").lower()
        trans_key = translation.lower()
        cache_key = (norm_ref, trans_key)

        # 1. In-memory cache hit
        if cache_key in self._verse_cache:
            self._verse_cache.move_to_end(cache_key)
            return self._verse_cache[cache_key]

        # 2. If standard WEB translation, check curated verses for instant 0ms response
        curated_match = self._find_curated_by_ref(clean_ref)
        if trans_key in ("web", "web (offline)", "kjv (offline)") and curated_match:
            topic = curated_match.get("topic")
            image_url = image_service.get_verse_image_url(topic=topic)
            image_path = image_service.get_verse_image_path(topic=topic)
            icon_title = image_service.get_verse_icon_title(topic=topic)
            verse_obj = BibleVerse(
                reference=curated_match.get("reference", clean_ref),
                text=curated_match.get("text", ""),
                translation="WEB",
                topic=topic,
                reflection=curated_match.get("reflection"),
                image_url=image_url,
                image_path=image_path,
                icon_title=icon_title,
                source="curated",
            )
            self._cache_verse(cache_key, verse_obj)
            return verse_obj

        # 3. Fast Online API Fetch with Connection Pooling
        url = f"https://bible-api.com/{clean_ref}?translation={trans_key}"
        try:
            session = await self._get_session()
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    text = data.get("text", "").strip()
                    api_ref = data.get("reference", clean_ref)
                    trans_name = data.get("translation_name", trans_key.upper())
                    if text:
                        topic = curated_match.get("topic") if curated_match else None
                        reflection = (
                            curated_match.get("reflection")
                            if curated_match
                            else None
                        )
                        image_url = image_service.get_verse_image_url(topic=topic)
                        image_path = image_service.get_verse_image_path(topic=topic)
                        icon_title = image_service.get_verse_icon_title(topic=topic)
                        verse_obj = BibleVerse(
                            reference=api_ref,
                            text=text,
                            translation=trans_name,
                            topic=topic,
                            reflection=reflection,
                            image_url=image_url,
                            image_path=image_path,
                            icon_title=icon_title,
                            source="api",
                        )
                        self._cache_verse(cache_key, verse_obj)
                        return verse_obj
        except Exception as e:
            logger.warning(
                f"Online Bible API request failed for '{clean_ref}': {e}. Using offline fallback."
            )

        # 4. Offline fallback from curated dataset
        if curated_match:
            topic = curated_match.get("topic")
            image_url = image_service.get_verse_image_url(topic=topic)
            image_path = image_service.get_verse_image_path(topic=topic)
            icon_title = image_service.get_verse_icon_title(topic=topic)
            verse_obj = BibleVerse(
                reference=curated_match.get("reference", clean_ref),
                text=curated_match.get("text", ""),
                translation="WEB (Offline)",
                topic=topic,
                reflection=curated_match.get("reflection"),
                image_url=image_url,
                image_path=image_path,
                icon_title=icon_title,
                source="offline",
            )
            self._cache_verse(cache_key, verse_obj)
            return verse_obj

        return None

    def _find_curated_by_ref(self, reference: str) -> Optional[dict[str, Any]]:
        """Finds a verse in local curated database in O(1) time or fuzzy scan."""
        normalized_query = reference.replace(" ", "").lower()
        # Direct hash index lookup
        if normalized_query in self._curated_by_ref:
            return self._curated_by_ref[normalized_query]

        # Substring search fallback
        for item in self.curated_verses:
            item_ref = item.get("reference", "").replace(" ", "").lower()
            if normalized_query in item_ref or item_ref in normalized_query:
                return item
        return None

    async def get_daily_verse(
        self,
        date_obj: Optional[datetime.date] = None,
        translation: str = "web",
    ) -> BibleVerse:
        """
        Returns the daily verse for a given date.
        Cached by (date, translation) for instantaneous delivery across all users.
        """
        if date_obj is None:
            date_obj = datetime.date.today()

        date_key = date_obj.isoformat()
        trans_key = translation.lower()
        daily_key = (date_key, trans_key)

        if daily_key in self._daily_cache:
            return self._daily_cache[daily_key]

        day_of_year = date_obj.timetuple().tm_yday

        if self.curated_verses:
            # Deterministic selection based on day of year
            index = (day_of_year - 1) % len(self.curated_verses)
            item = self.curated_verses[index]
            ref = item.get("reference", "John 3:16")
            offline_text = item.get("text", "")
            topic = item.get("topic")
            reflection = item.get("reflection")
            image_url = image_service.get_verse_image_url(topic=topic, seed=day_of_year)
            image_path = image_service.get_verse_image_path(topic=topic, seed=day_of_year)
            icon_title = image_service.get_verse_icon_title(topic=topic, seed=day_of_year)

            # Attempt to fetch in user's preferred translation if not standard WEB
            if trans_key != "web":
                online_verse = await self.get_verse_by_reference(ref, translation)
                if online_verse:
                    online_verse.topic = topic
                    online_verse.reflection = reflection
                    online_verse.image_url = image_url
                    online_verse.image_path = image_path
                    online_verse.icon_title = icon_title
                    self._daily_cache[daily_key] = online_verse
                    return online_verse

            daily_verse = BibleVerse(
                reference=ref,
                text=offline_text,
                translation="WEB",
                topic=topic,
                reflection=reflection,
                image_url=image_url,
                image_path=image_path,
                icon_title=icon_title,
                source="curated",
            )
            self._daily_cache[daily_key] = daily_verse
            return daily_verse

        # Fallback default if curated file is missing
        icon_title = image_service.get_verse_icon_title(topic="Love", seed=day_of_year)
        fallback = BibleVerse(
            reference="John 3:16",
            text="For God so loved the world, that he gave his one and only Son, that whoever believes in him should not perish, but have eternal life.",
            translation="WEB",
            topic="Love",
            reflection="God's love for you is eternal and unconditional.",
            image_url=image_service.get_verse_image_url(topic="Love", seed=day_of_year),
            image_path=image_service.get_verse_image_path(topic="Love", seed=day_of_year),
            icon_title=icon_title,
            source="fallback",
        )
        self._daily_cache[daily_key] = fallback
        return fallback

    async def get_random_verse(
        self, topic: Optional[str] = None, translation: str = "web"
    ) -> BibleVerse:
        """Returns a random verse, optionally filtered by topic, with instant response."""
        candidates = self.curated_verses
        if topic:
            topic_lower = topic.strip().lower()
            candidates = [
                v
                for v in self.curated_verses
                if v.get("topic", "").lower() == topic_lower
                or topic_lower in v.get("topic", "").lower()
            ]

        if not candidates:
            candidates = self.curated_verses

        if candidates:
            selected = random.choice(candidates)
            ref = selected.get("reference", "Philippians 4:13")
            offline_text = selected.get("text", "")
            chosen_topic = selected.get("topic")
            reflection = selected.get("reflection")
            image_url = image_service.get_verse_image_url(topic=chosen_topic)
            image_path = image_service.get_verse_image_path(topic=chosen_topic)
            icon_title = image_service.get_verse_icon_title(topic=chosen_topic)

            # Try online fetch for preferred translation if requested
            if translation.lower() != "web":
                online_verse = await self.get_verse_by_reference(ref, translation)
                if online_verse:
                    online_verse.topic = chosen_topic
                    online_verse.reflection = reflection
                    online_verse.image_url = image_url
                    online_verse.image_path = image_path
                    online_verse.icon_title = icon_title
                    return online_verse

            return BibleVerse(
                reference=ref,
                text=offline_text,
                translation="WEB",
                topic=chosen_topic,
                reflection=reflection,
                image_url=image_url,
                image_path=image_path,
                icon_title=icon_title,
                source="curated",
            )

        icon_title = image_service.get_verse_icon_title(topic="Strength")
        return BibleVerse(
            reference="Philippians 4:13",
            text="I can do all things through Christ, who strengthens me.",
            translation="WEB",
            topic="Strength",
            reflection="Trust in Christ's strength whenever you feel weak.",
            image_url=image_service.get_verse_image_url(topic="Strength"),
            image_path=image_service.get_verse_image_path(topic="Strength"),
            icon_title=icon_title,
            source="fallback",
        )

    def search_curated_verses(self, keyword: str) -> list[BibleVerse]:
        """Search local verses matching keyword in text, reference, or topic."""
        query = keyword.strip().lower()
        if not query:
            return []

        results = []
        for item in self.curated_verses:
            ref = item.get("reference", "")
            text = item.get("text", "")
            topic = item.get("topic", "")
            if (
                query in text.lower()
                or query in ref.lower()
                or query in topic.lower()
            ):
                results.append(
                    BibleVerse(
                        reference=ref,
                        text=text,
                        translation="WEB",
                        topic=topic,
                        reflection=item.get("reflection"),
                        source="curated",
                    )
                )
        return results

    def get_available_topics(self) -> list[str]:
        """Returns list of distinct topics available."""
        topics = set()
        for item in self.curated_verses:
            t = item.get("topic")
            if t:
                topics.add(t)
        return sorted(list(topics)) if topics else Config.SUPPORTED_TOPICS

    @staticmethod
    def format_verse_html(
        verse: BibleVerse,
        title: str = "☦️ Holy Scripture",
        include_reflection: bool = True,
    ) -> str:
        """Formats a BibleVerse object into an aesthetic Orthodox Christian message for Telegram."""
        text = verse.clean_text()
        ref = verse.reference
        trans = verse.translation

        lines = [f"☦️ <b>{title}</b> ☦️\n"]
        lines.append(f'<i>"{text}"</i>\n')
        lines.append(f"📍 <b>{ref}</b> <code>({trans})</code>")

        if verse.topic:
            lines.append(f"🏷️ <i>Spiritual Theme: {verse.topic}</i>")

        if verse.icon_title:
            lines.append(f"🖼️ <i>Sacred Icon: {verse.icon_title}</i>")

        if include_reflection and verse.reflection:
            lines.append(f"\n🕯️ <b>Orthodox Reflection & Contemplation:</b>\n{verse.reflection}")

        lines.append("\n🌿 <i>Glory to the Father, and to the Son, and to the Holy Spirit. Amen. ☦️</i>")
        return "\n".join(lines)

    async def get_chapter(
        self,
        book_query: str,
        chapter_num: int,
        translation: str = "web",
    ) -> Optional[BibleChapter]:
        """
        Fetches a full Bible chapter by book name/id and chapter number.
        Uses in-memory LRU cache and connection pooling for instant reading speed.
        """
        book_info = find_book(book_query)
        if not book_info:
            return None

        chapter_num = max(1, min(chapter_num, book_info.chapters))
        trans_key = translation.lower()
        cache_key = (book_info.id, chapter_num, trans_key)

        # 1. In-memory cache hit
        if cache_key in self._chapter_cache:
            self._chapter_cache.move_to_end(cache_key)
            return self._chapter_cache[cache_key]

        # 2. Query online API with persistent session
        url = f"https://bible-api.com/{book_info.name}+{chapter_num}?translation={trans_key}"
        try:
            session = await self._get_session()
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    verses_raw = data.get("verses", [])
                    trans_name = data.get("translation_name", trans_key.upper())
                    verses = []
                    for v in verses_raw:
                        verses.append({
                            "verse": v.get("verse", len(verses) + 1),
                            "text": " ".join(v.get("text", "").split()).strip(),
                        })
                    if verses:
                        chapter_obj = BibleChapter(
                            book=book_info.name,
                            book_id=book_info.id,
                            chapter=chapter_num,
                            verses=verses,
                            translation=trans_name,
                            source="api",
                        )
                        self._cache_chapter(cache_key, chapter_obj)
                        return chapter_obj
        except Exception as e:
            logger.warning(
                f"Online chapter fetch failed for '{book_info.name} {chapter_num}': {e}. Trying offline data."
            )

        # 3. Offline fallback from curated data
        matching_verses = []
        for item in self.curated_verses:
            if (
                item.get("book", "").lower() == book_info.name.lower()
                and item.get("chapter") == chapter_num
            ):
                matching_verses.append({
                    "verse": item.get("verse", "1"),
                    "text": item.get("text", ""),
                })

        if matching_verses:
            chapter_obj = BibleChapter(
                book=book_info.name,
                book_id=book_info.id,
                chapter=chapter_num,
                verses=matching_verses,
                translation="WEB (Offline)",
                source="offline",
            )
            self._cache_chapter(cache_key, chapter_obj)
            return chapter_obj

        chapter_obj = BibleChapter(
            book=book_info.name,
            book_id=book_info.id,
            chapter=chapter_num,
            verses=[
                {
                    "verse": 1,
                    "text": f"Chapter text for {book_info.name} {chapter_num} is temporarily unavailable offline. Please check your internet connection.",
                }
            ],
            translation="WEB (Offline)",
            source="fallback",
        )
        self._cache_chapter(cache_key, chapter_obj)
        return chapter_obj

    async def prefetch_adjacent_chapters(
        self, book_id: str, chapter_num: int, translation: str = "web"
    ) -> None:
        """Asynchronously pre-fetches next and previous chapters in background."""
        try:
            prev_info, next_info = get_adjacent_chapter(book_id, chapter_num)
            trans_key = translation.lower()
            tasks = []
            if next_info:
                next_b, next_c = next_info
                if (next_b, next_c, trans_key) not in self._chapter_cache:
                    tasks.append(self.get_chapter(next_b, next_c, translation))
            if prev_info:
                prev_b, prev_c = prev_info
                if (prev_b, prev_c, trans_key) not in self._chapter_cache:
                    tasks.append(self.get_chapter(prev_b, prev_c, translation))
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
        except Exception as e:
            logger.debug(f"Background prefetch notice: {e}")

    async def warm_cache(self) -> None:
        """Pre-warms today's daily verse and popular starting chapters on startup."""
        try:
            await self.get_daily_verse()
            for b_id, ch in [("john", 1), ("psalms", 23), ("romans", 8), ("genesis", 1)]:
                await self.get_chapter(b_id, ch)
        except Exception as e:
            logger.debug(f"Cache warming notice: {e}")

    @staticmethod
    def format_chapter_pages(
        chapter: BibleChapter,
        max_chars: int = 3500,
    ) -> list[str]:
        """
        Splits chapter verses into readable Telegram-friendly pages (max 4096 chars).
        """
        if not chapter.verses:
            return [
                f"📖 <b>{chapter.book} {chapter.chapter}</b> <code>({chapter.translation})</code>\n\n<i>No text available.</i>"
            ]

        verse_lines = []
        for v in chapter.verses:
            v_num = v.get("verse", "")
            v_txt = v.get("text", "").strip()
            verse_lines.append(f"<b>{v_num}</b> {v_txt}")

        pages_raw: list[list[str]] = []
        current_page: list[str] = []
        current_len = 0
        header_overhead = 180

        for line in verse_lines:
            line_len = len(line) + 2
            if current_len + line_len > (max_chars - header_overhead) and current_page:
                pages_raw.append(current_page)
                current_page = [line]
                current_len = line_len
            else:
                current_page.append(line)
                current_len += line_len

        if current_page:
            pages_raw.append(current_page)

        total_pages = len(pages_raw)
        formatted_pages = []

        for idx, page_lines in enumerate(pages_raw, start=1):
            content = "\n\n".join(page_lines)
            page_header = (
                f"📖 <b>{chapter.book} {chapter.chapter}</b> <code>({chapter.translation})</code>\n"
                f"{'─' * 28}\n\n"
            )
            page_footer = f"\n\n{'─' * 28}"
            if total_pages > 1:
                page_footer += f"\n📄 <i>Page {idx} of {total_pages}</i>"

            formatted_pages.append(f"{page_header}{content}{page_footer}")

        return formatted_pages


# Singleton instance
bible_service = BibleService()
