import requests
import time
from typing import Optional, Dict
from sqlalchemy.orm import Session
from models.bible_models import BibleVersion, BibleBook, BibleVerse
import logging

logger = logging.getLogger(__name__)

class BibleDataLoader:
    def __init__(self, db: Session):
        self.db = db
        self.bible_api_urls = {
            "bible_api": "https://bible-api.com",
            "api_bible": "https://api.scripture.api.bible/v1"
        }
        
    def load_bible_books(self):
        """Load standard Bible books into database"""
        bible_books = [
            # Old Testament
            {"name": "Genesis", "book_order": 1, "testament": "OT", "chapters_count": 50},
            {"name": "Exodus", "book_order": 2, "testament": "OT", "chapters_count": 40},
            {"name": "Leviticus", "book_order": 3, "testament": "OT", "chapters_count": 27},
            {"name": "Numbers", "book_order": 4, "testament": "OT", "chapters_count": 36},
            {"name": "Deuteronomy", "book_order": 5, "testament": "OT", "chapters_count": 34},
            {"name": "Joshua", "book_order": 6, "testament": "OT", "chapters_count": 24},
            {"name": "Judges", "book_order": 7, "testament": "OT", "chapters_count": 21},
            {"name": "Ruth", "book_order": 8, "testament": "OT", "chapters_count": 4},
            {"name": "1 Samuel", "book_order": 9, "testament": "OT", "chapters_count": 31},
            {"name": "2 Samuel", "book_order": 10, "testament": "OT", "chapters_count": 24},
            {"name": "1 Kings", "book_order": 11, "testament": "OT", "chapters_count": 22},
            {"name": "2 Kings", "book_order": 12, "testament": "OT", "chapters_count": 25},
            {"name": "1 Chronicles", "book_order": 13, "testament": "OT", "chapters_count": 29},
            {"name": "2 Chronicles", "book_order": 14, "testament": "OT", "chapters_count": 36},
            {"name": "Ezra", "book_order": 15, "testament": "OT", "chapters_count": 10},
            {"name": "Nehemiah", "book_order": 16, "testament": "OT", "chapters_count": 13},
            {"name": "Esther", "book_order": 17, "testament": "OT", "chapters_count": 10},
            {"name": "Job", "book_order": 18, "testament": "OT", "chapters_count": 42},
            {"name": "Psalms", "book_order": 19, "testament": "OT", "chapters_count": 150},
            {"name": "Proverbs", "book_order": 20, "testament": "OT", "chapters_count": 31},
            {"name": "Ecclesiastes", "book_order": 21, "testament": "OT", "chapters_count": 12},
            {"name": "Song of Solomon", "book_order": 22, "testament": "OT", "chapters_count": 8},
            {"name": "Isaiah", "book_order": 23, "testament": "OT", "chapters_count": 66},
            {"name": "Jeremiah", "book_order": 24, "testament": "OT", "chapters_count": 52},
            {"name": "Lamentations", "book_order": 25, "testament": "OT", "chapters_count": 5},
            {"name": "Ezekiel", "book_order": 26, "testament": "OT", "chapters_count": 48},
            {"name": "Daniel", "book_order": 27, "testament": "OT", "chapters_count": 12},
            {"name": "Hosea", "book_order": 28, "testament": "OT", "chapters_count": 14},
            {"name": "Joel", "book_order": 29, "testament": "OT", "chapters_count": 3},
            {"name": "Amos", "book_order": 30, "testament": "OT", "chapters_count": 9},
            {"name": "Obadiah", "book_order": 31, "testament": "OT", "chapters_count": 1},
            {"name": "Jonah", "book_order": 32, "testament": "OT", "chapters_count": 4},
            {"name": "Micah", "book_order": 33, "testament": "OT", "chapters_count": 7},
            {"name": "Nahum", "book_order": 34, "testament": "OT", "chapters_count": 3},
            {"name": "Habakkuk", "book_order": 35, "testament": "OT", "chapters_count": 3},
            {"name": "Zephaniah", "book_order": 36, "testament": "OT", "chapters_count": 3},
            {"name": "Haggai", "book_order": 37, "testament": "OT", "chapters_count": 2},
            {"name": "Zechariah", "book_order": 38, "testament": "OT", "chapters_count": 14},
            {"name": "Malachi", "book_order": 39, "testament": "OT", "chapters_count": 4},

            # New Testament
            {"name": "Matthew", "book_order": 40, "testament": "NT", "chapters_count": 28},
            {"name": "Mark", "book_order": 41, "testament": "NT", "chapters_count": 16},
            {"name": "Luke", "book_order": 42, "testament": "NT", "chapters_count": 24},
            {"name": "John", "book_order": 43, "testament": "NT", "chapters_count": 21},
            {"name": "Acts", "book_order": 44, "testament": "NT", "chapters_count": 28},
            {"name": "Romans", "book_order": 45, "testament": "NT", "chapters_count": 16},
            {"name": "1 Corinthians", "book_order": 46, "testament": "NT", "chapters_count": 16},
            {"name": "2 Corinthians", "book_order": 47, "testament": "NT", "chapters_count": 13},
            {"name": "Galatians", "book_order": 48, "testament": "NT", "chapters_count": 6},
            {"name": "Ephesians", "book_order": 49, "testament": "NT", "chapters_count": 6},
            {"name": "Philippians", "book_order": 50, "testament": "NT", "chapters_count": 4},
            {"name": "Colossians", "book_order": 51, "testament": "NT", "chapters_count": 4},
            {"name": "1 Thessalonians", "book_order": 52, "testament": "NT", "chapters_count": 5},
            {"name": "2 Thessalonians", "book_order": 53, "testament": "NT", "chapters_count": 3},
            {"name": "1 Timothy", "book_order": 54, "testament": "NT", "chapters_count": 6},
            {"name": "2 Timothy", "book_order": 55, "testament": "NT", "chapters_count": 4},
            {"name": "Titus", "book_order": 56, "testament": "NT", "chapters_count": 3},
            {"name": "Philemon", "book_order": 57, "testament": "NT", "chapters_count": 1},
            {"name": "Hebrews", "book_order": 58, "testament": "NT", "chapters_count": 13},
            {"name": "James", "book_order": 59, "testament": "NT", "chapters_count": 5},
            {"name": "1 Peter", "book_order": 60, "testament": "NT", "chapters_count": 5},
            {"name": "2 Peter", "book_order": 61, "testament": "NT", "chapters_count": 3},
            {"name": "1 John", "book_order": 62, "testament": "NT", "chapters_count": 5},
            {"name": "2 John", "book_order": 63, "testament": "NT", "chapters_count": 1},
            {"name": "3 John", "book_order": 64, "testament": "NT", "chapters_count": 1},
            {"name": "Jude", "book_order": 65, "testament": "NT", "chapters_count": 1},
            {"name": "Revelation", "book_order": 66, "testament": "NT", "chapters_count": 22}
        ]
        for book_data in bible_books:
            existing_book = self.db.query(BibleBook).filter(
                BibleBook.name == book_data["name"]
            ).first()
            if not existing_book:
                book = BibleBook(**book_data)
                self.db.add(book)
        self.db.commit()
        logger.info(f"Loaded {len(bible_books)} Bible books")

    def load_bible_versions(self):
        """Load standard Bible versions"""
        versions = [
            {"name": "King James Version", "abbreviation": "KJV", "language": "English",
             "description": "Traditional English translation from 1611"},
            {"name": "English Standard Version", "abbreviation": "ESV", "language": "English",
             "description": "Modern English translation emphasizing accuracy"},
            {"name": "New International Version", "abbreviation": "NIV", "language": "English",
             "description": "Popular modern English translation"},
            {"name": "New American Standard Bible", "abbreviation": "NASB", "language": "English",
             "description": "Literal translation emphasizing accuracy"},
            {"name": "New Living Translation", "abbreviation": "NLT", "language": "English",
             "description": "Dynamic equivalence translation for readability"},
        ]
        for version_data in versions:
            existing_version = self.db.query(BibleVersion).filter(
                BibleVersion.abbreviation == version_data["abbreviation"]
            ).first()
            if not existing_version:
                version = BibleVersion(**version_data)
                self.db.add(version)
        self.db.commit()
        logger.info(f"Loaded {len(versions)} Bible versions")

    def fetch_verses_from_bible_api(self, book_name: str, chapter: int, version: str = "kjv") -> Optional[Dict]:
        """Fetch verses from bible-api.com (free, no key required)"""
        try:
            url = f"{self.bible_api_urls['bible_api']}/{book_name}+{chapter}"
            if version != "kjv":
                url += f"?translation={version}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching from Bible API: {e}")
            return None

    def load_chapter_verses(self, book_name: str, chapter: int, version_abbr: str = "KJV"):
        """Load all verses for a specific chapter"""
        book = self.db.query(BibleBook).filter(BibleBook.name == book_name).first()
        version = self.db.query(BibleVersion).filter(BibleVersion.abbreviation == version_abbr).first()
        if not book or not version:
            logger.error(f"Book '{book_name}' or version '{version_abbr}' not found in database")
            return False
        existing_verses = self.db.query(BibleVerse).filter(
            BibleVerse.book_id == book.id,
            BibleVerse.version_id == version.id,
            BibleVerse.chapter == chapter
        ).count()
        if existing_verses > 0:
            logger.info(f"Chapter {book_name} {chapter} ({version_abbr}) already exists")
            return True
        api_version = version_abbr.lower()
        chapter_data = self.fetch_verses_from_bible_api(book_name, chapter, api_version)
        if not chapter_data or 'verses' not in chapter_data:
            logger.error(f"Failed to fetch chapter data for {book_name} {chapter}")
            return False
        verses_added = 0
        for verse_data in chapter_data['verses']:
            verse = BibleVerse(
                version_id=version.id,
                book_id=book.id,
                chapter=chapter,
                verse_number=verse_data['verse'],
                text=verse_data['text'],
                text_normalized=verse_data['text'].lower().strip(),
                word_count=len(verse_data['text'].split())
            )
            self.db.add(verse)
            verses_added += 1
        try:
            self.db.commit()
            logger.info(f"Added {verses_added} verses for {book_name} {chapter} ({version_abbr})")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error saving verses: {e}")
            return False

    def load_full_bible(self, version_abbr: str = "KJV", delay: float = 0.5):
        """Load complete Bible for a specific version"""
        books = self.db.query(BibleBook).order_by(BibleBook.book_order).all()
        total_chapters = sum(book.chapters_count for book in books)
        processed_chapters = 0
        logger.info(f"Starting to load complete Bible ({version_abbr}) - {total_chapters} chapters")
        for book in books:
            logger.info(f"Loading {book.name} ({book.chapters_count} chapters)")
            for chapter in range(1, book.chapters_count + 1):
                success = self.load_chapter_verses(book.name, chapter, version_abbr)
                processed_chapters += 1
                if success:
                    logger.info(f"✓ {book.name} {chapter} - Progress: {processed_chapters}/{total_chapters}")
                else:
                    logger.error(f"✗ Failed: {book.name} {chapter}")
                time.sleep(delay)
        logger.info(f"Completed loading Bible ({version_abbr})")
