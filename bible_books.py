"""Bible books metadata, structure, categories, and reading plan definitions."""

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class BookInfo:
    """Represents a book of the Bible."""
    id: str  # Slug ID (e.g. "genesis", "1-samuel", "john")
    name: str  # Display name (e.g. "Genesis", "1 Samuel", "John")
    testament: str  # "OT" or "NT"
    category: str  # Category name (e.g. "Law / Pentateuch", "Gospels")
    chapters: int  # Total chapters count
    aliases: tuple[str, ...]  # Abbreviations and aliases


# Complete list of 66 books in canonical order
BIBLE_BOOKS: list[BookInfo] = [
    # --- OLD TESTAMENT (39 Books) ---
    # Law / Pentateuch (5)
    BookInfo("genesis", "Genesis", "OT", "Law (Pentateuch)", 50, ("gen", "ge", "gn", "genesis")),
    BookInfo("exodus", "Exodus", "OT", "Law (Pentateuch)", 40, ("exod", "exo", "ex", "exodus")),
    BookInfo("leviticus", "Leviticus", "OT", "Law (Pentateuch)", 27, ("lev", "le", "lv", "leviticus")),
    BookInfo("numbers", "Numbers", "OT", "Law (Pentateuch)", 36, ("num", "nu", "nm", "nb", "numbers")),
    BookInfo("deuteronomy", "Deuteronomy", "OT", "Law (Pentateuch)", 34, ("deut", "deu", "dt", "deuteronomy")),

    # Historical Books (12)
    BookInfo("joshua", "Joshua", "OT", "Historical Books", 24, ("josh", "jos", "jsh", "joshua")),
    BookInfo("judges", "Judges", "OT", "Historical Books", 21, ("judg", "jdg", "jg", "jdgs", "judges")),
    BookInfo("ruth", "Ruth", "OT", "Historical Books", 4, ("ruth", "rth", "ru")),
    BookInfo("1-samuel", "1 Samuel", "OT", "Historical Books", 31, ("1sam", "1samuel", "1 sam", "1 s", "1sa", "1s", "1 samuel", "first samuel")),
    BookInfo("2-samuel", "2 Samuel", "OT", "Historical Books", 24, ("2sam", "2samuel", "2 sam", "2 s", "2sa", "2s", "2 samuel", "second samuel")),
    BookInfo("1-kings", "1 Kings", "OT", "Historical Books", 22, ("1kgs", "1kings", "1 kgs", "1 k", "1ki", "1k", "1 kings", "first kings")),
    BookInfo("2-kings", "2 Kings", "OT", "Historical Books", 25, ("2kgs", "2kings", "2 kgs", "2 k", "2ki", "2k", "2 kings", "second kings")),
    BookInfo("1-chronicles", "1 Chronicles", "OT", "Historical Books", 29, ("1chron", "1chr", "1 chron", "1ch", "1 chronicles", "first chronicles")),
    BookInfo("2-chronicles", "2 Chronicles", "OT", "Historical Books", 36, ("2chron", "2chr", "2 chron", "2ch", "2 chronicles", "second chronicles")),
    BookInfo("ezra", "Ezra", "OT", "Historical Books", 10, ("ezra", "ezr", "ez")),
    BookInfo("nehemiah", "Nehemiah", "OT", "Historical Books", 13, ("neh", "ne", "nehemiah")),
    BookInfo("esther", "Esther", "OT", "Historical Books", 10, ("esth", "est", "es", "esther")),

    # Poetry & Wisdom (5)
    BookInfo("job", "Job", "OT", "Poetry & Wisdom", 42, ("job", "jb")),
    BookInfo("psalms", "Psalms", "OT", "Poetry & Wisdom", 150, ("psalm", "psalms", "ps", "psa", "psm", "pss")),
    BookInfo("proverbs", "Proverbs", "OT", "Poetry & Wisdom", 31, ("prov", "pro", "pr", "prv", "proverbs")),
    BookInfo("ecclesiastes", "Ecclesiastes", "OT", "Poetry & Wisdom", 12, ("eccles", "eccl", "ecc", "ec", "qoh", "ecclesiastes")),
    BookInfo("song-of-solomon", "Song of Solomon", "OT", "Poetry & Wisdom", 8, ("song", "songs", "sos", "canticle", "canticles", "song of songs", "song of solomon")),

    # Major Prophets (5)
    BookInfo("isaiah", "Isaiah", "OT", "Major Prophets", 66, ("isa", "is", "isaiah")),
    BookInfo("jeremiah", "Jeremiah", "OT", "Major Prophets", 52, ("jer", "je", "jr", "jeremiah")),
    BookInfo("lamentations", "Lamentations", "OT", "Major Prophets", 5, ("lam", "la", "lamentations")),
    BookInfo("ezekiel", "Ezekiel", "OT", "Major Prophets", 48, ("ezek", "eze", "ezk", "ezekiel")),
    BookInfo("daniel", "Daniel", "OT", "Major Prophets", 12, ("dan", "da", "dn", "daniel")),

    # Minor Prophets (12)
    BookInfo("hosea", "Hosea", "OT", "Minor Prophets", 14, ("hos", "ho", "hosea")),
    BookInfo("joel", "Joel", "OT", "Minor Prophets", 3, ("joel", "joe", "jl")),
    BookInfo("amos", "Amos", "OT", "Minor Prophets", 9, ("amos", "am")),
    BookInfo("obadiah", "Obadiah", "OT", "Minor Prophets", 1, ("obad", "oba", "ob", "obadiah")),
    BookInfo("jonah", "Jonah", "OT", "Minor Prophets", 4, ("jonah", "jon", "jnh")),
    BookInfo("micah", "Micah", "OT", "Minor Prophets", 7, ("mic", "mc", "micah")),
    BookInfo("nahum", "Nahum", "OT", "Minor Prophets", 3, ("nah", "na", "nahum")),
    BookInfo("habakkuk", "Habakkuk", "OT", "Minor Prophets", 3, ("hab", "hb", "habakkuk")),
    BookInfo("zephaniah", "Zephaniah", "OT", "Minor Prophets", 3, ("zeph", "zep", "zp", "zephaniah")),
    BookInfo("haggai", "Haggai", "OT", "Minor Prophets", 2, ("hag", "hg", "haggai")),
    BookInfo("zechariah", "Zechariah", "OT", "Minor Prophets", 14, ("zech", "zec", "zc", "zechariah")),
    BookInfo("malachi", "Malachi", "OT", "Minor Prophets", 4, ("mal", "ml", "malachi")),

    # --- NEW TESTAMENT (27 Books) ---
    # Gospels (4)
    BookInfo("matthew", "Matthew", "NT", "Gospels", 28, ("matt", "mat", "mt", "matthew")),
    BookInfo("mark", "Mark", "NT", "Gospels", 16, ("mark", "mrk", "mk", "mr")),
    BookInfo("luke", "Luke", "NT", "Gospels", 24, ("luke", "luk", "lk")),
    BookInfo("john", "John", "NT", "Gospels", 21, ("john", "joh", "jn", "jhn")),

    # History (1)
    BookInfo("acts", "Acts", "NT", "History", 28, ("acts", "act", "ac")),

    # Paul's Epistles (13)
    BookInfo("romans", "Romans", "NT", "Paul's Epistles", 16, ("rom", "ro", "rm", "romans")),
    BookInfo("1-corinthians", "1 Corinthians", "NT", "Paul's Epistles", 16, ("1cor", "1corinthians", "1 cor", "1 co", "1co", "1 corinthians", "first corinthians")),
    BookInfo("2-corinthians", "2 Corinthians", "NT", "Paul's Epistles", 13, ("2cor", "2corinthians", "2 cor", "2 co", "2co", "2 corinthians", "second corinthians")),
    BookInfo("galatians", "Galatians", "NT", "Paul's Epistles", 6, ("gal", "ga", "galatians")),
    BookInfo("ephesians", "Ephesians", "NT", "Paul's Epistles", 6, ("eph", "ep", "ephesians")),
    BookInfo("philippians", "Philippians", "NT", "Paul's Epistles", 4, ("phil", "php", "pp", "philippians")),
    BookInfo("colossians", "Colossians", "NT", "Paul's Epistles", 4, ("col", "co", "colossians")),
    BookInfo("1-thessalonians", "1 Thessalonians", "NT", "Paul's Epistles", 5, ("1thess", "1thes", "1 thess", "1 th", "1th", "1 thessalonians", "first thessalonians")),
    BookInfo("2-thessalonians", "2 Thessalonians", "NT", "Paul's Epistles", 3, ("2thess", "2thes", "2 thess", "2 th", "2th", "2 thessalonians", "second thessalonians")),
    BookInfo("1-timothy", "1 Timothy", "NT", "Paul's Epistles", 6, ("1tim", "1ti", "1 tim", "1 ti", "1t", "1 timothy", "first timothy")),
    BookInfo("2-timothy", "2 Timothy", "NT", "Paul's Epistles", 4, ("2tim", "2ti", "2 tim", "2 ti", "2t", "2 timothy", "second timothy")),
    BookInfo("titus", "Titus", "NT", "Paul's Epistles", 3, ("tit", "ti", "titus")),
    BookInfo("philemon", "Philemon", "NT", "Paul's Epistles", 1, ("philem", "phm", "pm", "philemon")),

    # General Epistles (8)
    BookInfo("hebrews", "Hebrews", "NT", "General Epistles", 13, ("heb", "he", "hebrews")),
    BookInfo("james", "James", "NT", "General Epistles", 5, ("jas", "jm", "james")),
    BookInfo("1-peter", "1 Peter", "NT", "General Epistles", 5, ("1pet", "1pe", "1 pt", "1p", "1 pet", "1 peter", "first peter")),
    BookInfo("2-peter", "2 Peter", "NT", "General Epistles", 3, ("2pet", "2pe", "2 pt", "2p", "2 pet", "2 peter", "second peter")),
    BookInfo("1-john", "1 John", "NT", "General Epistles", 5, ("1john", "1joh", "1jn", "1 jn", "1 john", "first john")),
    BookInfo("2-john", "2 John", "NT", "General Epistles", 1, ("2john", "2joh", "2jn", "2 jn", "2 john", "second john")),
    BookInfo("3-john", "3 John", "NT", "General Epistles", 1, ("3john", "3joh", "3jn", "3 jn", "3 john", "third john")),
    BookInfo("jude", "Jude", "NT", "General Epistles", 1, ("jude", "jud", "jd")),

    # Prophecy (1)
    BookInfo("revelation", "Revelation", "NT", "Prophecy", 22, ("rev", "re", "rv", "revelation", "apocalypse")),
]

# Fast lookup index by id, lowercase name, and aliases
_BOOK_BY_ID: dict[str, BookInfo] = {b.id: b for b in BIBLE_BOOKS}
_BOOK_LOOKUP: dict[str, BookInfo] = {}

for _b in BIBLE_BOOKS:
    _BOOK_LOOKUP[_b.id.lower()] = _b
    _BOOK_LOOKUP[_b.name.lower()] = _b
    _BOOK_LOOKUP[_b.name.lower().replace(" ", "")] = _b
    for _alias in _b.aliases:
        _BOOK_LOOKUP[_alias.lower()] = _b
        _BOOK_LOOKUP[_alias.lower().replace(" ", "")] = _b


# Popular books for quick access
POPULAR_BOOKS = ["psalms", "proverbs", "matthew", "john", "romans", "genesis", "revelation", "philippians"]


# Category groupings for menu organization
CATEGORIES_OT = [
    ("Law (Pentateuch)", ["genesis", "exodus", "leviticus", "numbers", "deuteronomy"]),
    ("Historical Books", ["joshua", "judges", "ruth", "1-samuel", "2-samuel", "1-kings", "2-kings", "1-chronicles", "2-chronicles", "ezra", "nehemiah", "esther"]),
    ("Poetry & Wisdom", ["job", "psalms", "proverbs", "ecclesiastes", "song-of-solomon"]),
    ("Major Prophets", ["isaiah", "jeremiah", "lamentations", "ezekiel", "daniel"]),
    ("Minor Prophets", ["hosea", "joel", "amos", "obadiah", "jonah", "micah", "nahum", "habakkuk", "zephaniah", "haggai", "zechariah", "malachi"]),
]

CATEGORIES_NT = [
    ("Gospels & Acts", ["matthew", "mark", "luke", "john", "acts"]),
    ("Paul's Epistles", ["romans", "1-corinthians", "2-corinthians", "galatians", "ephesians", "philippians", "colossians", "1-thessalonians", "2-thessalonians", "1-timothy", "2-timothy", "titus", "philemon"]),
    ("General Epistles & Revelation", ["hebrews", "james", "1-peter", "2-peter", "1-john", "2-john", "3-john", "jude", "revelation"]),
]


def find_book(query: str) -> Optional[BookInfo]:
    """
    Finds a BookInfo object given a name, slug ID, or abbreviation.
    e.g. 'Gen', 'Genesis', '1 Cor', '1corinthians', 'psalms', 'john'.
    """
    if not query:
        return None
    normalized = query.strip().lower()
    if normalized in _BOOK_LOOKUP:
        return _BOOK_LOOKUP[normalized]
    
    clean_no_space = normalized.replace(" ", "")
    if clean_no_space in _BOOK_LOOKUP:
        return _BOOK_LOOKUP[clean_no_space]
    
    # Partial match
    for name, book in _BOOK_LOOKUP.items():
        if name.startswith(normalized) or normalized.startswith(name):
            return book
    return None


def get_book_by_id(book_id: str) -> Optional[BookInfo]:
    """Retrieves book by its slug ID."""
    return _BOOK_BY_ID.get(book_id.lower())


def get_adjacent_chapter(
    book_id: str, chapter: int
) -> Tuple[Optional[Tuple[str, int]], Optional[Tuple[str, int]]]:
    """
    Calculates previous and next (book_id, chapter) tuples across book boundaries.
    Returns: ((prev_book_id, prev_ch) or None, (next_book_id, next_ch) or None)
    """
    book = get_book_by_id(book_id)
    if not book:
        return None, None

    try:
        book_idx = BIBLE_BOOKS.index(book)
    except ValueError:
        return None, None

    # Previous chapter
    prev_tuple: Optional[Tuple[str, int]] = None
    if chapter > 1:
        prev_tuple = (book.id, chapter - 1)
    elif book_idx > 0:
        prev_book = BIBLE_BOOKS[book_idx - 1]
        prev_tuple = (prev_book.id, prev_book.chapters)

    # Next chapter
    next_tuple: Optional[Tuple[str, int]] = None
    if chapter < book.chapters:
        next_tuple = (book.id, chapter + 1)
    elif book_idx < len(BIBLE_BOOKS) - 1:
        next_book = BIBLE_BOOKS[book_idx + 1]
        next_tuple = (next_book.id, 1)

    return prev_tuple, next_tuple


def get_daily_reading_plan(day_of_year: int) -> dict[str, str]:
    """
    Generates a 3-part daily Bible reading portion for the given day of the year (1-365).
    Includes:
      1. Old Testament portion
      2. New Testament portion
      3. Psalms or Proverbs portion
    """
    day_idx = max(1, min(day_of_year, 365)) - 1

    # OT track: 929 OT chapters distributed across 365 days
    ot_books = [b for b in BIBLE_BOOKS if b.testament == "OT" and b.id not in ("psalms", "proverbs")]
    all_ot_chapters: list[Tuple[str, int]] = []
    for b in ot_books:
        for ch in range(1, b.chapters + 1):
            all_ot_chapters.append((b.name, ch))

    # NT track: 260 NT chapters distributed across 365 days
    nt_books = [b for b in BIBLE_BOOKS if b.testament == "NT"]
    all_nt_chapters: list[Tuple[str, int]] = []
    for b in nt_books:
        for ch in range(1, b.chapters + 1):
            all_nt_chapters.append((b.name, ch))

    # Wisdom track: 150 Psalms + 31 Proverbs = 181 chapters (cycles twice in a year)
    wisdom_chapters: list[Tuple[str, int]] = []
    psalms_book = _BOOK_BY_ID["psalms"]
    for ch in range(1, psalms_book.chapters + 1):
        wisdom_chapters.append(("Psalms", ch))
    prov_book = _BOOK_BY_ID["proverbs"]
    for ch in range(1, prov_book.chapters + 1):
        wisdom_chapters.append(("Proverbs", ch))

    ot_item = all_ot_chapters[day_idx % len(all_ot_chapters)]
    nt_item = all_nt_chapters[day_idx % len(all_nt_chapters)]
    wisdom_item = wisdom_chapters[day_idx % len(wisdom_chapters)]

    return {
        "day": day_idx + 1,
        "ot": f"{ot_item[0]} {ot_item[1]}",
        "nt": f"{nt_item[0]} {nt_item[1]}",
        "wisdom": f"{wisdom_item[0]} {wisdom_item[1]}",
    }
