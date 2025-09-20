from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class BibleVersion(Base):
    __tablename__ = "bible_versions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # "King James Version"
    abbreviation = Column(String(10), nullable=False, unique=True)  # "KJV"
    language = Column(String(50), default="English")
    description = Column(Text)
    is_active = Column(Boolean, default=True)

    # Relationships
    verses = relationship("BibleVerse", back_populates="version")

class BibleBook(Base):
    __tablename__ = "bible_books"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)  # "Genesis"
    book_order = Column(Integer, nullable=False)  # 1, 2, 3...
    testament = Column(String(10), nullable=False)  # "OT" or "NT"
    chapters_count = Column(Integer)

    # Relationships
    verses = relationship("BibleVerse", back_populates="book")

class BibleVerse(Base):
    __tablename__ = "bible_verses"

    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("bible_versions.id"))
    book_id = Column(Integer, ForeignKey("bible_books.id"))
    chapter = Column(Integer, nullable=False)
    verse_number = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)

    # For search optimization
    text_normalized = Column(Text)  # Lowercase, no punctuation
    word_count = Column(Integer)

    # Relationships
    version = relationship("BibleVersion", back_populates="verses")
    book = relationship("BibleBook", back_populates="verses")
    embeddings = relationship("VerseEmbedding", back_populates="verse")
    word_mappings = relationship("VerseWordMapping", back_populates="verse")
    topic_associations = relationship("VerseTopicAssociation", back_populates="verse")

class HebrewGreekWord(Base):
    __tablename__ = "hebrew_greek_words"

    id = Column(Integer, primary_key=True, index=True)
    strongs_number = Column(String(10), unique=True, index=True)  # "H1234", "G5678"
    original_word = Column(String(100))  # Hebrew/Greek text
    transliteration = Column(String(100))  # "bereshit", "logos"
    english_definition = Column(Text)
    part_of_speech = Column(String(50))  # noun, verb, adjective, etc.
    pronunciation = Column(String(100))

    # Relationships
    word_mappings = relationship("VerseWordMapping", back_populates="hebrew_greek_word")

class VerseWordMapping(Base):
    __tablename__ = "verse_word_mappings"

    id = Column(Integer, primary_key=True, index=True)
    verse_id = Column(Integer, ForeignKey("bible_verses.id"))
    word_position = Column(Integer)  # Position in verse (1, 2, 3...)
    hebrew_greek_word_id = Column(Integer, ForeignKey("hebrew_greek_words.id"))
    english_word = Column(String(100))  # Corresponding English word

    # Relationships
    verse = relationship("BibleVerse", back_populates="word_mappings")
    hebrew_greek_word = relationship("HebrewGreekWord", back_populates="word_mappings")

class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True)  # "faith", "love", "women empowerment"
    description = Column(Text)
    category = Column(String(50))  # "theology", "character", "event", etc.

    # Relationships
    verse_associations = relationship("VerseTopicAssociation", back_populates="topic")

class VerseTopicAssociation(Base):
    __tablename__ = "verse_topic_associations"

    id = Column(Integer, primary_key=True, index=True)
    verse_id = Column(Integer, ForeignKey("bible_verses.id"))
    topic_id = Column(Integer, ForeignKey("topics.id"))
    relevance_score = Column(Float)  # 0.0 to 1.0

    # Relationships
    verse = relationship("BibleVerse", back_populates="topic_associations")
    topic = relationship("Topic", back_populates="verse_associations")

class VerseEmbedding(Base):
    __tablename__ = "verse_embeddings"

    id = Column(Integer, primary_key=True, index=True)
    verse_id = Column(Integer, ForeignKey("bible_verses.id"))
    embedding_model = Column(String(100))  # "paraphrase-MiniLM-L3-v2"
    embedding_vector = Column(Text)  # JSON serialized vector
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    verse = relationship("BibleVerse", back_populates="embeddings")

class VerseSummary(Base):
    __tablename__ = "verse_summaries"

    id = Column(Integer, primary_key=True, index=True)
    verse_id = Column(Integer, ForeignKey("bible_verses.id"))
    summary_text = Column(Text)
    summary_type = Column(String(50))  # "ai_generated", "commentary", "study_note"
    source = Column(String(100))  # "groq_api", "web_scraping", etc.
    confidence_score = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    query = Column(String(500))
    search_type = Column(String(50))  # "semantic", "exact", "topical"
    results_count = Column(Integer)
    user_session = Column(String(100))  # For tracking user sessions
    created_at = Column(DateTime, default=datetime.utcnow)
