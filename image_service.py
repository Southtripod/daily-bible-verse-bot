"""Image service for sourcing high-resolution Christian religious imagery (sermons, churches, Bibles, crosses, stained glass)."""

import random
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Curated religious Christian imagery (Sermons, Holy Bibles, Cathedrals, Pulpits, Stained Glass, Crosses, Altar Candles)
CHRISTIAN_THEME_IMAGES: dict[str, list[str]] = {
    # ✝️ Cross, Faith & Salvation
    "Faith": [
        "https://images.unsplash.com/photo-1529070538774-1843cb3265df?w=1080&auto=format&fit=crop&q=85",  # Sacred wooden cross in quiet chapel
        "https://images.unsplash.com/photo-1514897575457-c4db467cf78e?w=1080&auto=format&fit=crop&q=85",  # Christian cross in warm sanctuary light
        "https://images.unsplash.com/photo-1520072959219-c595dc870360?w=1080&auto=format&fit=crop&q=85",  # Cross silhouette in cathedral window
        "https://images.unsplash.com/photo-1507692049790-de58290a4334?w=1080&auto=format&fit=crop&q=85",  # Stone cross & sacred architecture
    ],
    # 🕊️ Peace & Prayer
    "Peace": [
        "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1080&auto=format&fit=crop&q=85",  # Peaceful church sanctuary with pews and glowing altar
        "https://images.unsplash.com/photo-1518241353330-0f7941c2d9b5?w=1080&auto=format&fit=crop&q=85",  # Sacred church prayer candles glowing softly
        "https://images.unsplash.com/photo-1563245372-f21724e3856d?w=1080&auto=format&fit=crop&q=85",  # Candlelight vigil in church sanctuary
        "https://images.unsplash.com/photo-1515162816999-a0c47dc192f7?w=1080&auto=format&fit=crop&q=85",  # Sunlight streaming through church pews
    ],
    # ❤️ Love & Grace
    "Love": [
        "https://images.unsplash.com/photo-1544717305-2782549b5136?w=1080&auto=format&fit=crop&q=85",  # Open Holy Bible with reading glasses in warm light
        "https://images.unsplash.com/photo-1579783900882-c0d3dad7b119?w=1080&auto=format&fit=crop&q=85",  # Classical Christian sacred painting
        "https://images.unsplash.com/photo-1519817650390-64a93db51149?w=1080&auto=format&fit=crop&q=85",  # Vibrant Gothic stained glass window of Christ
        "https://images.unsplash.com/photo-1548625149-fc4a29cf7092?w=1080&auto=format&fit=crop&q=85",  # Church altar and glowing sacred chancel
    ],
    # 🌅 Hope & Resurrection
    "Hope": [
        "https://images.unsplash.com/photo-1543807535-eceef0bc6599?w=1080&auto=format&fit=crop&q=85",  # Cathedral stained glass with morning light pouring in
        "https://images.unsplash.com/photo-1490730141103-6cac27aaab94?w=1080&auto=format&fit=crop&q=85",  # Grand cathedral vaulted ceiling looking upward
        "https://images.unsplash.com/photo-1520072959219-c595dc870360?w=1080&auto=format&fit=crop&q=85",  # Cathedral cross in radiant window light
        "https://images.unsplash.com/photo-1519817914152-22d216bb9170?w=1080&auto=format&fit=crop&q=85",  # Stately church towers and sanctuary arches
    ],
    # 🏰 Strength & Fortress
    "Strength": [
        "https://images.unsplash.com/photo-1490730141103-6cac27aaab94?w=1080&auto=format&fit=crop&q=85",  # Majestic stone cathedral pillars and vaulting
        "https://images.unsplash.com/photo-1529070538774-1843cb3265df?w=1080&auto=format&fit=crop&q=85",  # Unshakable cross in sanctuary
        "https://images.unsplash.com/photo-1519817914152-22d216bb9170?w=1080&auto=format&fit=crop&q=85",  # Historic stone cathedral arches
        "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1080&auto=format&fit=crop&q=85",  # Grand church sanctuary and nave
    ],
    # 🕯️ Comfort & Presence
    "Comfort": [
        "https://images.unsplash.com/photo-1518241353330-0f7941c2d9b5?w=1080&auto=format&fit=crop&q=85",  # Warm glowing church prayer candles
        "https://images.unsplash.com/photo-1563245372-f21724e3856d?w=1080&auto=format&fit=crop&q=85",  # Sanctuary vigil candles in quiet chapel
        "https://images.unsplash.com/photo-1504052434569-70ad5836ab65?w=1080&auto=format&fit=crop&q=85",  # Open Holy Scripture pages in warm light
        "https://images.unsplash.com/photo-1544717305-2782549b5136?w=1080&auto=format&fit=crop&q=85",  # Quiet devotional study with Holy Bible
    ],
    # 📜 Wisdom & Sermon Word
    "Wisdom": [
        "https://images.unsplash.com/photo-1544717302-de2939b7ef71?w=1080&auto=format&fit=crop&q=85",  # Open Holy Bible on pulpit lectern for preaching
        "https://images.unsplash.com/photo-1504052434569-70ad5836ab65?w=1080&auto=format&fit=crop&q=85",  # Open Bible scripture text up close
        "https://images.unsplash.com/photo-1481627834876-b7833e8f5570?w=1080&auto=format&fit=crop&q=85",  # Historic biblical texts & theological library
        "https://images.unsplash.com/photo-1455390582262-044cdead277a?w=1080&auto=format&fit=crop&q=85",  # Sacred scripture writing & study
    ],
    # 🎺 Joy & Worship
    "Joy": [
        "https://images.unsplash.com/photo-1519817650390-64a93db51149?w=1080&auto=format&fit=crop&q=85",  # Radiant stained glass with rich colorful light
        "https://images.unsplash.com/photo-1543807535-eceef0bc6599?w=1080&auto=format&fit=crop&q=85",  # Sunlight illuminating stained glass rosette
        "https://images.unsplash.com/photo-1515162816999-a0c47dc192f7?w=1080&auto=format&fit=crop&q=85",  # Morning light shining across sanctuary pews
        "https://images.unsplash.com/photo-1548625149-fc4a29cf7092?w=1080&auto=format&fit=crop&q=85",  # Brightly lit church altar and chancel
    ],
    # 🙌 Gratitude & Praise
    "Gratitude": [
        "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1080&auto=format&fit=crop&q=85",  # Church sanctuary ready for Sunday worship
        "https://images.unsplash.com/photo-1519817650390-64a93db51149?w=1080&auto=format&fit=crop&q=85",  # Cathedral stained glass artwork
        "https://images.unsplash.com/photo-1514897575457-c4db467cf78e?w=1080&auto=format&fit=crop&q=85",  # Cross standing in radiant chapel light
        "https://images.unsplash.com/photo-1544717302-de2939b7ef71?w=1080&auto=format&fit=crop&q=85",  # Open Bible ready for sermon message
    ],
    # ✝️ Forgiveness & The Cross
    "Forgiveness": [
        "https://images.unsplash.com/photo-1514897575457-c4db467cf78e?w=1080&auto=format&fit=crop&q=85",  # Holy Cross in church chapel
        "https://images.unsplash.com/photo-1529070538774-1843cb3265df?w=1080&auto=format&fit=crop&q=85",  # Cross at front of sanctuary
        "https://images.unsplash.com/photo-1579783900882-c0d3dad7b119?w=1080&auto=format&fit=crop&q=85",  # Classical religious painting of Christ
        "https://images.unsplash.com/photo-1518241353330-0f7941c2d9b5?w=1080&auto=format&fit=crop&q=85",  # Church altar candles during prayer
    ],
    # 🧭 Guidance & The Word
    "Guidance": [
        "https://images.unsplash.com/photo-1544717302-de2939b7ef71?w=1080&auto=format&fit=crop&q=85",  # Holy Bible on pulpit lectern
        "https://images.unsplash.com/photo-1504052434569-70ad5836ab65?w=1080&auto=format&fit=crop&q=85",  # Open scripture guiding life's path
        "https://images.unsplash.com/photo-1544717305-2782549b5136?w=1080&auto=format&fit=crop&q=85",  # Reading God's Word in quiet study
        "https://images.unsplash.com/photo-1505686994434-e3cc5abf1330?w=1080&auto=format&fit=crop&q=85",  # Sunbeams shining through church arches
    ],
    # 🛡️ Protection & Refuge
    "Protection": [
        "https://images.unsplash.com/photo-1490730141103-6cac27aaab94?w=1080&auto=format&fit=crop&q=85",  # Grand cathedral stone arches & sanctuary
        "https://images.unsplash.com/photo-1529070538774-1843cb3265df?w=1080&auto=format&fit=crop&q=85",  # Cross standing in sacred chapel
        "https://images.unsplash.com/photo-1519817914152-22d216bb9170?w=1080&auto=format&fit=crop&q=85",  # Mighty church fortress & cathedral
        "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1080&auto=format&fit=crop&q=85",  # Church sanctuary refuge
    ],
    # 👑 Praise & Majesty
    "Praise": [
        "https://images.unsplash.com/photo-1519817650390-64a93db51149?w=1080&auto=format&fit=crop&q=85",  # Stained glass window in grand cathedral
        "https://images.unsplash.com/photo-1543807535-eceef0bc6599?w=1080&auto=format&fit=crop&q=85",  # Cathedral stained glass radiating light
        "https://images.unsplash.com/photo-1548625149-fc4a29cf7092?w=1080&auto=format&fit=crop&q=85",  # Glowing sanctuary altar in worship
        "https://images.unsplash.com/photo-1490730141103-6cac27aaab94?w=1080&auto=format&fit=crop&q=85",  # Majestic vaulted cathedral ceiling
    ],
    # 📖 General Christian Sermon & Scripture
    "General": [
        "https://images.unsplash.com/photo-1544717302-de2939b7ef71?w=1080&auto=format&fit=crop&q=85",  # Open Holy Bible on sermon pulpit
        "https://images.unsplash.com/photo-1529070538774-1843cb3265df?w=1080&auto=format&fit=crop&q=85",  # Wooden cross in church sanctuary
        "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1080&auto=format&fit=crop&q=85",  # Church sanctuary pews & altar
        "https://images.unsplash.com/photo-1519817650390-64a93db51149?w=1080&auto=format&fit=crop&q=85",  # Stained glass window in cathedral
        "https://images.unsplash.com/photo-1504052434569-70ad5836ab65?w=1080&auto=format&fit=crop&q=85",  # Open Holy Bible pages
        "https://images.unsplash.com/photo-1518241353330-0f7941c2d9b5?w=1080&auto=format&fit=crop&q=85",  # Sacred church candles
    ],
}


class ImageService:
    """Provides methods to select and retrieve Christian religious wallpapers."""

    @staticmethod
    def get_verse_image_url(
        topic: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> str:
        """
        Retrieves a high-quality religious Christian image URL (sermon, church, Bible, cross, stained glass).
        Matches topic if available; otherwise falls back to General collection.
        Uses seed (e.g. day of year) for deterministic daily delivery when provided.
        """
        matched_pool = CHRISTIAN_THEME_IMAGES.get("General", [])

        if topic:
            topic_clean = topic.strip().title()
            if topic_clean in CHRISTIAN_THEME_IMAGES:
                matched_pool = CHRISTIAN_THEME_IMAGES[topic_clean]
            else:
                for key, urls in CHRISTIAN_THEME_IMAGES.items():
                    if key.lower() in topic.lower() or topic.lower() in key.lower():
                        matched_pool = urls
                        break

        if not matched_pool:
            matched_pool = CHRISTIAN_THEME_IMAGES["General"]

        if seed is not None:
            idx = seed % len(matched_pool)
            return matched_pool[idx]

        return random.choice(matched_pool)


# Singleton instance
image_service = ImageService()
