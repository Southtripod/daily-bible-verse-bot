"""Bible service for fetching verses online and accessing offline datasets."""

import json
import random
import logging
import datetime
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Any
import aiohttp
from config import Config
from bible_books import find_book, get_book_by_id, BookInfo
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
    """Provides methods to look up Bible verses via API and offline fallback."""

    def __init__(self, data_file: Optional[Path] = None):
        self.data_file = data_file or DATA_PATH
        self.curated_verses: list[dict[str, Any]] = self._load_curated_data()

    def _load_curated_data(self) -> list[dict[str, Any]]:
        """Loads curated offline verses from JSON."""
        if not self.data_file.exists():
            logger.warning(f"Curated verses file not found at {self.data_file}")
            return []
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception as e:
            logger.error(f"Error loading curated verses: {e}")
            return []

    async def get_verse_by_reference(
        self, reference: str, translation: str = "web"
    ) -> Optional[BibleVerse]:
        """
        Fetches any Bible verse by reference (e.g. 'John 3:16', 'Psalm 23:1-4').
        Tries online bible-api.com first, falls back to offline database if offline.
        """
        clean_ref = reference.strip()
        trans_key = translation.lower()

        # 1. Try fetching from free online bible-api.com
        url = f"https://bible-api.com/{clean_ref}?translation={trans_key}"
        headers = {"User-Agent": "DailyBibleBot/1.0 (https://github.com)"}
        try:
            async with aiohttp.ClientSession(
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=8)
            ) as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        text = data.get("text", "").strip()
                        api_ref = data.get("reference", clean_ref)
                        trans_name = data.get("translation_name", trans_key.upper())
                        if text:
                            # Check if we have a reflection in our curated list for this reference
                            curated_match = self._find_curated_by_ref(clean_ref)
                            topic = curated_match.get("topic") if curated_match else None
                            reflection = (
                                curated_match.get("reflection")
                                if curated_match
                                else None
                            )
                            image_url = image_service.get_verse_image_url(topic=topic)
                            return BibleVerse(
                                reference=api_ref,
                                text=text,
                                translation=trans_name,
                                topic=topic,
                                reflection=reflection,
                                image_url=image_url,
                                source="api",
                            )
        except Exception as e:
            logger.warning(
                f"Online Bible API request failed for '{clean_ref}': {e}. Falling back to offline data."
            )

        # 2. Offline fallback from curated dataset
        curated_match = self._find_curated_by_ref(clean_ref)
        if curated_match:
            topic = curated_match.get("topic")
            image_url = image_service.get_verse_image_url(topic=topic)
            return BibleVerse(
                reference=curated_match.get("reference", clean_ref),
                text=curated_match.get("text", ""),
                translation="WEB (Offline)",
                topic=topic,
                reflection=curated_match.get("reflection"),
                image_url=image_url,
                source="offline",
            )

        return None

    def _find_curated_by_ref(self, reference: str) -> Optional[dict[str, Any]]:
        """Finds a verse in local curated database by reference."""
        normalized_query = reference.replace(" ", "").lower()
        for item in self.curated_verses:
            item_ref = item.get("reference", "").replace(" ", "").lower()
            if normalized_query == item_ref or normalized_query in item_ref:
                return item
        return None

    async def get_daily_verse(
        self,
        date_obj: Optional[datetime.date] = None,
        translation: str = "web",
    ) -> BibleVerse:
        """
        Returns the daily verse for a given date.
        Uses a deterministic day-of-year selector so all users receive the same Verse of the Day,
        with full offline fallback.
        """
        if date_obj is None:
            date_obj = datetime.date.today()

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

            # Attempt to fetch in user's preferred translation if not standard
            if translation.lower() != "web":
                online_verse = await self.get_verse_by_reference(ref, translation)
                if online_verse:
                    online_verse.topic = topic
                    online_verse.reflection = reflection
                    online_verse.image_url = image_url
                    return online_verse

            return BibleVerse(
                reference=ref,
                text=offline_text,
                translation="WEB",
                topic=topic,
                reflection=reflection,
                image_url=image_url,
                source="curated",
            )

        # Fallback default if curated file is missing
        return BibleVerse(
            reference="John 3:16",
            text="For God so loved the world, that he gave his one and only Son, that whoever believes in him should not perish, but have eternal life.",
            translation="WEB",
            topic="Love",
            reflection="God's love for you is eternal and unconditional.",
            image_url=image_service.get_verse_image_url(topic="Love", seed=day_of_year),
            source="fallback",
        )

    async def get_random_verse(
        self, topic: Optional[str] = None, translation: str = "web"
    ) -> BibleVerse:
        """Returns a random verse, optionally filtered by topic."""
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

            # Try online fetch for preferred translation if requested
            if translation.lower() != "web":
                online_verse = await self.get_verse_by_reference(ref, translation)
                if online_verse:
                    online_verse.topic = chosen_topic
                    online_verse.reflection = reflection
                    online_verse.image_url = image_url
                    return online_verse

            return BibleVerse(
                reference=ref,
                text=offline_text,
                translation="WEB",
                topic=chosen_topic,
                reflection=reflection,
                image_url=image_url,
                source="curated",
            )

        return BibleVerse(
            reference="Philippians 4:13",
            text="I can do all things through Christ, who strengthens me.",
            translation="WEB",
            topic="Strength",
            reflection="Trust in Christ's strength whenever you feel weak.",
            image_url=image_service.get_verse_image_url(topic="Strength"),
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
        title: str = "📖 Scripture",
        include_reflection: bool = True,
    ) -> str:
        """Formats a BibleVerse object into an aesthetic HTML message for Telegram."""
        text = verse.clean_text()
        ref = verse.reference
        trans = verse.translation

        lines = [f"✨ <b>{title}</b> ✨\n"]
        lines.append(f'<i>"{text}"</i>\n')
        lines.append(f"📍 <b>{ref}</b> <code>({trans})</code>")

        if verse.topic:
            lines.append(f"🏷️ <i>Topic: {verse.topic}</i>")

        if include_reflection and verse.reflection:
            lines.append(f"\n💡 <b>Daily Reflection:</b>\n{verse.reflection}")

        lines.append("\n🌿 <i>Have a blessed day in the Lord!</i>")
        return "\n".join(lines)

    async def get_chapter(
        self,
        book_query: str,
        chapter_num: int,
        translation: str = "web",
    ) -> Optional[BibleChapter]:
        """
        Fetches a full Bible chapter by book name/id and chapter number.
        Tries online bible-api.com, falling back to curated verses or offline text if unavailable.
        """
        book_info = find_book(book_query)
        if not book_info:
            return None

        chapter_num = max(1, min(chapter_num, book_info.chapters))
        trans_key = translation.lower()

        # 1. Query online API
        url = f"https://bible-api.com/{book_info.name}+{chapter_num}?translation={trans_key}"
        headers = {"User-Agent": "DailyBibleBot/1.0 (https://github.com)"}
        try:
            async with aiohttp.ClientSession(
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=8)
            ) as session:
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
                            return BibleChapter(
                                book=book_info.name,
                                book_id=book_info.id,
                                chapter=chapter_num,
                                verses=verses,
                                translation=trans_name,
                                source="api",
                            )
        except Exception as e:
            logger.warning(
                f"Online chapter fetch failed for '{book_info.name} {chapter_num}': {e}. Trying offline data."
            )

        # 2. Offline fallback from curated data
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
            return BibleChapter(
                book=book_info.name,
                book_id=book_info.id,
                chapter=chapter_num,
                verses=matching_verses,
                translation="WEB (Offline)",
                source="offline",
            )

        # 3. Fallback when chapter has no pre-cached text
        return BibleChapter(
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
