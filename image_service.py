"""Image service for sourcing strictly authentic Byzantine and Orthodox Christian iconography."""

import random
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

WALLPAPERS_DIR = Path(__file__).resolve().parent / "data" / "wallpapers"

# Curated strictly authentic Byzantine, Greek, Russian, and Ethiopian Orthodox Icons
# (Christ Pantocrator, Theotokos of Vladimir, Virgin Eleousa, Holy Trinity, Anastasis, Saint George, Crucifixion)
ORTHODOX_ICONS: dict[str, list[dict[str, str]]] = {
    # ☦️ Faith, Salvation & Christ Pantocrator
    "Faith": [
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Christ Pantocrator Blessing (Byzantine Icon)",
        },
        {
            "filename": "icon_holy_trinity_orthodox.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2016.32/2016.32_web.jpg",
            "title": "The Holy Trinity (Orthodox Icon)",
        },
        {
            "filename": "icon_staurotheke_true_cross.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DT119.jpg",
            "title": "The Byzantine Staurotheke & True Cross",
        },
        {
            "filename": "icon_saint_demetrios_byzantine.jpg",
            "url": "https://images.metmuseum.org/CRDImages/cl/web-large/DT11266.jpg",
            "title": "Saint Demetrios of Thessaloniki (Byzantine Icon)",
        },
    ],
    # ❤️ Love, Theotokos & Divine Compassion
    "Love": [
        {
            "filename": "icon_theotokos_vladimir.jpg",
            "url": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Vladimirskaya.jpg",
            "title": "Theotokos of Vladimir (12th c. Byzantine Masterpiece)",
        },
        {
            "filename": "icon_theotokos_eleousa_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2010.154/2010.154_web.jpg",
            "title": "Mother of God Virgin Eleousa (Tenderness)",
        },
        {
            "filename": "icon_our_lady_of_kazan.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2021.160/2021.160_web.jpg",
            "title": "Our Lady of Kazan (Holy Orthodox Icon)",
        },
        {
            "filename": "icon_virgin_and_child_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1967.144/1967.144_web.jpg",
            "title": "Virgin and Child (Byzantine Icon)",
        },
    ],
    # 🕊️ Peace, Hesychasm & Prayer
    "Peace": [
        {
            "filename": "icon_theotokos_vladimir_adoration.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.c/1961.35.c_web.jpg",
            "title": "Adoration of the Vladimir Mother of God (Triptych Icon)",
        },
        {
            "filename": "icon_virgin_child_angels.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP-14962-001.jpg",
            "title": "Virgin and Child with Angels (Byzantine Icon)",
        },
        {
            "filename": "icon_virgin_eleousa_portable.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DP-38912-001.jpg",
            "title": "Portable Icon with the Virgin Eleousa",
        },
        {
            "filename": "icon_holy_trinity_orthodox.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2016.32/2016.32_web.jpg",
            "title": "The Holy Trinity of Peace",
        },
    ],
    # 🌅 Hope, Resurrection & Anastasis
    "Hope": [
        {
            "filename": "icon_anastasis_resurrection.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.a/1961.35.a_web.jpg",
            "title": "The Holy Anastasis (Resurrection & Harrowing of Hades)",
        },
        {
            "filename": "icon_christ_savior_fresco.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP-1410-001.jpg",
            "title": "Christ the Savior in Glory with Angels",
        },
        {
            "filename": "icon_byzantine_nativity.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DT119.jpg",
            "title": "Nativity & Staurotheke (Byzantine Icon)",
        },
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Risen Christ Blessing the Faithful",
        },
    ],
    # 🏰 Strength, Spiritual Warfare & Holy Martyrs
    "Strength": [
        {
            "filename": "icon_st_george_ethiopian_tewahedo.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ao/web-large/68.128_a.JPG",
            "title": "Saint George the Victorious (Ethiopian Orthodox Icon)",
        },
        {
            "filename": "icon_saint_demetrios_warrior.jpg",
            "url": "https://images.metmuseum.org/CRDImages/cl/web-large/DT11266.jpg",
            "title": "Saint Demetrios the Great Martyr (Byzantine Icon)",
        },
        {
            "filename": "icon_crucifixion_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.b/1961.35.b_web.jpg",
            "title": "The Holy Crucifixion (Byzantine Triptych Icon)",
        },
        {
            "filename": "icon_staurotheke_true_cross.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DT119.jpg",
            "title": "The Unconquerable Weapon of the Cross",
        },
    ],
    # 🕯️ Comfort, Maternal Care & Consolation
    "Comfort": [
        {
            "filename": "icon_theotokos_eleousa_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2010.154/2010.154_web.jpg",
            "title": "Virgin of Consolation & Tenderness (Eleousa)",
        },
        {
            "filename": "icon_theotokos_vladimir.jpg",
            "url": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Vladimirskaya.jpg",
            "title": "Theotokos of Vladimir Intercessor",
        },
        {
            "filename": "icon_our_lady_of_kazan.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2021.160/2021.160_web.jpg",
            "title": "Our Lady of Kazan (Protectress of the Faithful)",
        },
        {
            "filename": "icon_virgin_and_child_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1967.144/1967.144_web.jpg",
            "title": "Holy Theotokos with the Christ Child",
        },
    ],
    # 📜 Wisdom, Holy Gospels & The Divine Word
    "Wisdom": [
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Christ the Logos & Wisdom of God",
        },
        {
            "filename": "icon_holy_trinity_orthodox.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2016.32/2016.32_web.jpg",
            "title": "The Holy Trinity (Divine Mystery & Wisdom)",
        },
        {
            "filename": "icon_theotokos_vladimir_adoration.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.c/1961.35.c_web.jpg",
            "title": "Patristic Adoration of the Word of God",
        },
        {
            "filename": "icon_anastasis_resurrection.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.a/1961.35.a_web.jpg",
            "title": "The Wisdom of the Cross & Resurrection",
        },
    ],
    # 👑 Praise, Majesty & Doxology
    "Praise": [
        {
            "filename": "icon_holy_trinity_orthodox.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2016.32/2016.32_web.jpg",
            "title": "Holy Trinity (Father, Son, and Holy Spirit)",
        },
        {
            "filename": "icon_anastasis_resurrection.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.a/1961.35.a_web.jpg",
            "title": "Triumphant Anastasis (Christ Treading Down Death)",
        },
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Christ Pantocrator (Ruler of All)",
        },
        {
            "filename": "icon_st_george_ethiopian_tewahedo.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ao/web-large/68.128_a.JPG",
            "title": "Saints & Angels Praising the King of Kings",
        },
    ],
    # ✝️ Forgiveness, The Cross & Atonement
    "Forgiveness": [
        {
            "filename": "icon_crucifixion_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.b/1961.35.b_web.jpg",
            "title": "The Holy Crucifixion of Christ",
        },
        {
            "filename": "icon_staurotheke_true_cross.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DT119.jpg",
            "title": "The Holy Cross of Forgiveness & Redemption",
        },
        {
            "filename": "icon_theotokos_vladimir.jpg",
            "url": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Vladimirskaya.jpg",
            "title": "Theotokos Intercession for Mercy",
        },
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Christ the Merciful Judge",
        },
    ],
    # 🧭 Guidance, Hodegetria & Divine Light
    "Guidance": [
        {
            "filename": "icon_theotokos_eleousa_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2010.154/2010.154_web.jpg",
            "title": "Theotokos Hodegetria (She who shows the Way to Christ)",
        },
        {
            "filename": "icon_st_george_ethiopian_tewahedo.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ao/web-large/68.128_a.JPG",
            "title": "Saint George Guiding & Protecting the Faithful",
        },
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Christ the True Light of the World",
        },
        {
            "filename": "icon_our_lady_of_kazan.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2021.160/2021.160_web.jpg",
            "title": "Holy Guidance of the Mother of God",
        },
    ],
    # 🛡️ Protection, Holy Warriors & Archangels
    "Protection": [
        {
            "filename": "icon_our_lady_of_kazan.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2021.160/2021.160_web.jpg",
            "title": "Our Lady of Kazan (Holy Protectress)",
        },
        {
            "filename": "icon_st_george_ethiopian_tewahedo.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ao/web-large/68.128_a.JPG",
            "title": "Saint George Slaying the Dragon (Ethiopian Icon)",
        },
        {
            "filename": "icon_saint_demetrios_byzantine.jpg",
            "url": "https://images.metmuseum.org/CRDImages/cl/web-large/DT11266.jpg",
            "title": "Saint Demetrios the Great Martyr Defender",
        },
        {
            "filename": "icon_staurotheke_true_cross.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DT119.jpg",
            "title": "The Holy Cross Invincible Shield",
        },
    ],
    # ☦️ General Orthodox Iconography Collection
    "General": [
        {
            "filename": "icon_christ_pantocrator_blessing.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ep/web-large/DP218061.jpg",
            "title": "Christ Pantocrator (Byzantine Icon)",
        },
        {
            "filename": "icon_theotokos_vladimir.jpg",
            "url": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Vladimirskaya.jpg",
            "title": "Theotokos of Vladimir (12th c. Byzantine Icon)",
        },
        {
            "filename": "icon_holy_trinity_orthodox.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2016.32/2016.32_web.jpg",
            "title": "The Holy Trinity (Orthodox Icon)",
        },
        {
            "filename": "icon_anastasis_resurrection.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.a/1961.35.a_web.jpg",
            "title": "The Holy Anastasis (Resurrection of Christ)",
        },
        {
            "filename": "icon_theotokos_eleousa_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2010.154/2010.154_web.jpg",
            "title": "Virgin Eleousa (Mother of God)",
        },
        {
            "filename": "icon_st_george_ethiopian_tewahedo.jpg",
            "url": "https://images.metmuseum.org/CRDImages/ao/web-large/68.128_a.JPG",
            "title": "Saint George (Ethiopian Orthodox Icon)",
        },
        {
            "filename": "icon_our_lady_of_kazan.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/2021.160/2021.160_web.jpg",
            "title": "Our Lady of Kazan Icon",
        },
        {
            "filename": "icon_crucifixion_byzantine.jpg",
            "url": "https://openaccess-cdn.clevelandart.org/1961.35.b/1961.35.b_web.jpg",
            "title": "The Holy Crucifixion (Byzantine Icon)",
        },
        {
            "filename": "icon_saint_demetrios_byzantine.jpg",
            "url": "https://images.metmuseum.org/CRDImages/cl/web-large/DT11266.jpg",
            "title": "Saint Demetrios (Byzantine Icon)",
        },
        {
            "filename": "icon_staurotheke_true_cross.jpg",
            "url": "https://images.metmuseum.org/CRDImages/md/web-large/DT119.jpg",
            "title": "Byzantine Staurotheke & True Cross",
        },
    ],
}

# Compatibility alias
CHRISTIAN_THEME_IMAGES: dict[str, list[str]] = {
    theme: [item["url"] for item in items]
    for theme, items in ORTHODOX_ICONS.items()
}


class ImageService:
    """Provides methods to select and retrieve strictly authentic Byzantine and Orthodox Christian icons."""

    @staticmethod
    def get_verse_image_item(
        topic: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> dict[str, str]:
        """Returns the dictionary with filename, url, and title of authentic Byzantine icon."""
        matched_pool = ORTHODOX_ICONS.get("General", [])

        if topic:
            topic_clean = topic.strip().title()
            if topic_clean in ORTHODOX_ICONS:
                matched_pool = ORTHODOX_ICONS[topic_clean]
            else:
                for key, items in ORTHODOX_ICONS.items():
                    if key.lower() in topic.lower() or topic.lower() in key.lower():
                        matched_pool = items
                        break

        if not matched_pool:
            matched_pool = ORTHODOX_ICONS["General"]

        if seed is not None:
            idx = seed % len(matched_pool)
            return matched_pool[idx]

        return random.choice(matched_pool)

    @staticmethod
    def get_verse_image_url(
        topic: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> str:
        """Retrieves an authentic Orthodox icon image URL."""
        item = ImageService.get_verse_image_item(topic=topic, seed=seed)
        return item.get("url", "")

    @staticmethod
    def get_verse_image_path(
        topic: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> Optional[str]:
        """
        Returns local icon filepath from data/wallpapers for 100% reliable local uploads.
        """
        item = ImageService.get_verse_image_item(topic=topic, seed=seed)
        filename = item.get("filename")
        if filename:
            local_file = WALLPAPERS_DIR / filename
            if local_file.exists() and local_file.stat().st_size > 1000:
                return str(local_file)

        # Fallback to any valid local icon file
        for pattern in ["icon_*.jpg"]:
            matches = [f for f in WALLPAPERS_DIR.glob(pattern) if f.stat().st_size > 1000]
            if matches:
                return str(matches[0])
        return None

    @staticmethod
    def get_verse_icon_title(
        topic: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> str:
        """Returns the sacred title/subject of the matched Byzantine icon."""
        item = ImageService.get_verse_image_item(topic=topic, seed=seed)
        return item.get("title", "Sacred Byzantine Icon")


# Singleton instance
image_service = ImageService()
