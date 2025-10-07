from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import uvicorn
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

from rate_limiter import rate_limiter
from models.bible_models import Base, BibleVerse, BibleBook, BibleVersion
from data.database import get_db, engine
from data.bible_loader import BibleDataLoader
from data.vector_search import BibleVectorSearch  # We'll add vector_search next
from utils.config import Config  # For config parsing, optional
from utils.helpers import setup_logging  # For standardized logging
from services.web_search import WebSearchService
from services.llm_service import LLMService
from data.oshb_loader import load_verse_interlinear
import requests as http

# Load env from backend/.env if present
env_path = Path(__file__).resolve().parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Bible Reader Pro API",
    description="AI-powered Bible reading platform with semantic search and interlinear translations",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production to your frontend domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

search_engine = None  # Global semantic search engine instance

@app.on_event("startup")
async def startup_event():
    global search_engine
    db = next(get_db())

    try:
        search_engine = BibleVectorSearch(db)
        logger.info("Bible Vector Search engine initialized")

        version_count = db.query(BibleVersion).count()
        if version_count == 0:
            logger.info("Loading basic Bible data...")
            loader = BibleDataLoader(db)
            loader.load_bible_versions()
            loader.load_bible_books()
            loader.load_chapter_verses("Genesis", 1, "KJV")
            logger.info("Basic Bible data loaded")
    
    except Exception as e:
        logger.error(f"Startup error: {e}")
    finally:
        db.close()

@app.get("/")
async def root():
    return {
        "message": "Bible Reader Pro API is running!",
        "version": "1.0.0",
        "docs": "/api/docs"
    }

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/api/versions")
async def get_bible_versions(db: Session = Depends(get_db)):
    versions = db.query(BibleVersion).filter(BibleVersion.is_active == True).all()
    return [
        {
            "id": v.id,
            "name": v.name,
            "abbreviation": v.abbreviation,
            "language": v.language,
            "description": v.description
        }
        for v in versions
    ]

@app.get("/api/books")
async def get_bible_books(db: Session = Depends(get_db)):
    books = db.query(BibleBook).order_by(BibleBook.book_order).all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "book_order": b.book_order,
            "testament": b.testament,
            "chapters_count": b.chapters_count
        }
        for b in books
    ]

@app.get("/api/verses/{version}/{book}/{chapter}")
async def get_chapter_verses(
    version: str,
    book: str,
    chapter: int,
    db: Session = Depends(get_db)
):
    # Helper function to get verses from DB
    def get_verses_from_db(ver, bk, ch, database):
        bible_version = database.query(BibleVersion).filter(
            BibleVersion.abbreviation.ilike(ver)
        ).first()
        
        bible_book = database.query(BibleBook).filter(
            BibleBook.name.ilike(bk)
        ).first()
        
        if not bible_version or not bible_book:
            return None
        
        verses = database.query(BibleVerse).filter(
            BibleVerse.version_id == bible_version.id,
            BibleVerse.book_id == bible_book.id,
            BibleVerse.chapter == ch
        ).order_by(BibleVerse.verse_number).all()
        
        return verses
    
    # Always check KJV first (instant, cached)
    kjv_verses = get_verses_from_db("KJV", book, chapter, db)
    
    if version.upper() == "KJV":
        if not kjv_verses:
            # Attempt on-demand load for missing KJV chapters
            try:
                loader = BibleDataLoader(db)
                if loader.load_chapter_verses(book, chapter, "KJV"):
                    kjv_verses = get_verses_from_db("KJV", book, chapter, db)
            except Exception as e:
                logger.warning(f"KJV on-demand load failed: {e}")
        if not kjv_verses:
            raise HTTPException(status_code=404, detail="Chapter not found")
        return {
            "reference": f"{book} {chapter}",
            "version": "KJV",
            "verses": [
                {
                    "verse_number": v.verse_number,
                    "text": v.text,
                    "verse_id": v.id
                }
                for v in kjv_verses
            ]
        }
    
    # For ESV/NIV, try to fetch if rate limit allows
    if rate_limiter.can_request(version.upper()):
        try:
            verses = get_verses_from_db(version.upper(), book, chapter, db)
            if verses:
                return {
                    "reference": f"{book} {chapter}",
                    "version": version.upper(),
                    "verses": [
                        {
                            "verse_number": v.verse_number,
                            "text": v.text,
                            "verse_id": v.id
                        }
                        for v in verses
                    ]
                }
            else:
                # Try to fetch from API
                loader = BibleDataLoader(db)
                success = loader.load_chapter_verses(book, chapter, version)
                if success:
                    verses = get_verses_from_db(version.upper(), book, chapter, db)
                    if verses:
                        return {
                            "reference": f"{book} {chapter}",
                            "version": version.upper(),
                            "verses": [
                                {
                                    "verse_number": v.verse_number,
                                    "text": v.text,
                                    "verse_id": v.id
                                }
                                for v in verses
                            ]
                        }
        except Exception as e:
            logger.warning(f"Failed to fetch {version}: {e}")
    
    # Fallback to KJV with notice
    if not kjv_verses:
        raise HTTPException(status_code=404, detail="Chapter not found in any version")
    
    return {
        "reference": f"{book} {chapter}",
        "version": version.upper(),
        "fallback_used": "KJV",
        "notice": f"{version} temporarily unavailable due to rate limits. Showing KJV.",
        "verses": [
            {
                "verse_number": v.verse_number,
                "text": v.text,
                "verse_id": v.id
            }
            for v in kjv_verses
        ]
    }

@app.get("/api/verse/{version}/{book}/{chapter}/{verse}")
async def get_single_verse(
    version: str,
    book: str,
    chapter: int,
    verse: int,
    db: Session = Depends(get_db)
):
    # Helper function to get single verse from DB
    def get_single_verse_from_db(ver, bk, ch, vs, database):
        bible_version = database.query(BibleVersion).filter(
            BibleVersion.abbreviation.ilike(ver)
        ).first()
        
        bible_book = database.query(BibleBook).filter(
            BibleBook.name.ilike(bk)
        ).first()
        
        if not bible_version or not bible_book:
            return None
        
        bible_verse = database.query(BibleVerse).filter(
            BibleVerse.version_id == bible_version.id,
            BibleVerse.book_id == bible_book.id,
            BibleVerse.chapter == ch,
            BibleVerse.verse_number == vs
        ).first()
        
        return bible_verse
    
    # Always check KJV first
    kjv_verse = get_single_verse_from_db("KJV", book, chapter, verse, db)
    
    if version.upper() == "KJV":
        if not kjv_verse:
            raise HTTPException(status_code=404, detail="Verse not found")
        return {
            "reference": f"{book} {chapter}:{verse}",
            "version": "KJV",
            "text": kjv_verse.text,
            "verse_id": kjv_verse.id
        }
    
    # For ESV/NIV, try if rate limit allows
    if rate_limiter.can_request(version.upper()):
        try:
            bible_verse = get_single_verse_from_db(version.upper(), book, chapter, verse, db)
            if bible_verse:
                return {
                    "reference": f"{book} {chapter}:{verse}",
                    "version": version.upper(),
                    "text": bible_verse.text,
                    "verse_id": bible_verse.id
                }
        except Exception as e:
            logger.warning(f"Failed to fetch {version} verse: {e}")
    
    # Fallback to KJV
    if not kjv_verse:
        raise HTTPException(status_code=404, detail="Verse not found")
    
    return {
        "reference": f"{book} {chapter}:{verse}",
        "version": version.upper(),
        "fallback_used": "KJV",
        "notice": f"{version} temporarily unavailable. Showing KJV.",
        "text": kjv_verse.text,
        "verse_id": kjv_verse.id
    }



@app.get("/api/search")
async def search_verses(
    q: str = Query(..., description="Search query"),
    search_type: str = Query("semantic", regex="^(semantic|exact|topical)$"),
    version: str = Query("KJV", description="Bible version"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    global search_engine
    
    if not search_engine:
        search_engine = BibleVectorSearch(db)
    
    try:
        # Default to KJV if ESV/NIV not available
        actual_version = "KJV" if version.upper() in ["ESV", "NIV"] and not rate_limiter.can_request(version.upper()) else version

        if search_type == "semantic":
            results = search_engine.semantic_search(q, top_k=limit, version_abbr=actual_version)
        elif search_type == "topical":
            results = search_engine.topical_search(q, top_k=limit, version_abbr=version)
        elif search_type == "exact":
            bible_version = db.query(BibleVersion).filter(
                BibleVersion.abbreviation == version.upper()
            ).first()
            if not bible_version:
                raise HTTPException(status_code=404, detail="Version not found")
            verses = db.query(BibleVerse, BibleBook).join(BibleBook).filter(
                BibleVerse.version_id == bible_version.id,
                BibleVerse.text.ilike(f"%{q}%")
            ).limit(limit).all()
            results = [
                {
                    "verse_id": v.BibleVerse.id,
                    "book_name": v.BibleBook.name,
                    "chapter": v.BibleVerse.chapter,
                    "verse_number": v.BibleVerse.verse_number,
                    "text": v.BibleVerse.text,
                    "version": version,
                    "reference": f"{v.BibleBook.name} {v.BibleVerse.chapter}:{v.BibleVerse.verse_number}"
                }
                for v in verses
            ]
        return {
            "query": q,
            "search_type": search_type,
            "version": version,
            "total_results": len(results) if isinstance(results, list) else results.get("total_results", 0),
            "results": results if isinstance(results, list) else results.get("verses", [])
        }
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@app.post("/api/load-bible")
async def load_bible_data(
    version: str = "KJV",
    books: Optional[List[str]] = None,
    db: Session = Depends(get_db)
):
    try:
        loader = BibleDataLoader(db)
        if not books:
            books = ["Genesis", "Matthew", "Psalms"]
        for book in books:
            success = loader.load_chapter_verses(book, 1, version)
            if not success:
                logger.warning(f"Failed to load {book} 1")
        return {"message": f"Loaded sample chapters for {len(books)} books", "version": version}
    except Exception as e:
        logger.error(f"Load error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load Bible data")

@app.post("/api/create-embeddings")
async def create_embeddings(
    version: str = "KJV",
    db: Session = Depends(get_db)
):
    global search_engine
    try:
        if not search_engine:
            search_engine = BibleVectorSearch(db)
        success = search_engine.create_embeddings_for_verses(version)
        if success:
            return {"message": f"Embeddings created for {version}"}
        else:
            raise HTTPException(status_code=400, detail="Failed to create embeddings")
    except Exception as e:
        logger.error(f"Embeddings error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create embeddings")

@app.post("/api/load-full-bible")
async def load_full_bible(
    versions: List[str] = Query(default=["KJV", "ESV", "NIV"]),
    sample_only: bool = False,
    db: Session = Depends(get_db)
):
    """Load complete Bible data for specified versions"""
    try:
        loader = BibleDataLoader(db)
        
        results = {}
        
        for version in versions:
            results[version] = {"loaded_books": 0, "loaded_chapters": 0, "errors": []}
            
            # Get all books
            books = db.query(BibleBook).order_by(BibleBook.book_order).all()
            
            for book in books:
                try:
                    if sample_only:
                        # Load only first chapter of each book for quick testing
                        success = loader.load_chapter_verses(book.name, 1, version)
                        if success:
                            results[version]["loaded_chapters"] += 1
                    else:
                        # Load ALL chapters of each book
                        for chapter in range(1, book.chapters_count + 1):
                            success = loader.load_chapter_verses(book.name, chapter, version)
                            if success:
                                results[version]["loaded_chapters"] += 1
                            else:
                                results[version]["errors"].append(f"{book.name} {chapter}")
                    
                    results[version]["loaded_books"] += 1
                    
                except Exception as e:
                    results[version]["errors"].append(f"{book.name}: {str(e)}")
        
        return {
            "message": "Bible data loading completed",
            "results": results,
            "sample_only": sample_only
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load Bible data: {str(e)}")


# Initialize web search service
web_search = WebSearchService()

@app.get("/api/web-search")
async def web_search_endpoint(
    q: str = Query(..., description="Search query"),
    sources: List[str] = Query(["google", "reddit", "youtube"], description="Sources to search")
):
    """Search the web for information"""
    try:
        # Normalize sources to support both repeated query params and comma-separated single value
        if isinstance(sources, list) and len(sources) == 1 and isinstance(sources[0], str) and "," in sources[0]:
            sources = [s.strip() for s in sources[0].split(',') if s.strip()]

        results = {}
        
        if "google" in sources:
            results["google"] = web_search.search_google(q, 5)
        if "reddit" in sources:
            results["reddit"] = web_search.search_reddit(q, 3)
        if "youtube" in sources:
            results["youtube"] = web_search.search_youtube(q, 3)
        
        return {
            "query": q,
            "sources_searched": sources,
            "results": results,
            "total_results": sum(len(v) for v in results.values())
        }
    
    except Exception as e:
        logger.error(f"Web search error: {e}")
        raise HTTPException(status_code=500, detail="Web search failed")



# Initialize LLM service
llm_service = LLMService()

@app.post("/api/comprehensive-search")
async def comprehensive_search(
    query: str = Query(..., description="Your question"),
    include_web: bool = True,
    max_bible_results: int = 10,
    db: Session = Depends(get_db)
):
    try:
        global search_engine
        
        if not search_engine:
            search_engine = BibleVectorSearch(db)
        
        # Search Bible semantically (always KJV for speed)
        bible_results = search_engine.topical_search(
            query, top_k=max_bible_results, version_abbr="KJV"
        )
        logger.info(f"Bible results type: {type(bible_results)}, content: {bible_results}")
        
        # Handle different return formats
        if isinstance(bible_results, dict):
            bible_verses = bible_results.get("verses", [])
        else:
            bible_verses = bible_results if isinstance(bible_results, list) else []
        
        # Web search if requested
        web_results = {}
        if include_web:
            web_data = web_search.comprehensive_web_search(query)
            web_results = {
                "google": web_data.get("google_results", []),
                "reddit": web_data.get("reddit_results", []),
                "youtube": web_data.get("youtube_results", [])
            }
        
        # Generate comprehensive answer
        # Always synthesize an answer, passing empty bible_verses list if none found
        comprehensive_answer = llm_service.synthesize_comprehensive_answer(
        query, bible_verses, web_results
)

        
        return {
            "query": query,
            "comprehensive_answer": comprehensive_answer,
            "bible_evidence": {
                "total_verses": len(bible_verses),
                "verses": bible_verses[:5]  # Top 5 only
            },
            "web_evidence": web_results if include_web else {},
        }
        
    except Exception as e:
        logger.error(f"Comprehensive search error: {e}")
        return {
            "query": query,
            "error": f"Search failed: {str(e)}",
            "comprehensive_answer": "Unable to process query at this time."
        }


# AI Insights: summarize arbitrary user text with optional web context
@app.post("/api/ai-insights")
async def ai_insights(
    text: str = Query(..., description="Passage or verses to summarize"),
    include_web: bool = True
):
    try:
        bible_like = [{
            "reference": "User Passage",
            "text": text
        }]

        web_results = {}
        if include_web:
            web_data = web_search.comprehensive_web_search(text[:200])
            web_results = {
                "google": web_data.get("google_results", []),
                "reddit": web_data.get("reddit_results", []),
                "youtube": web_data.get("youtube_results", [])
            }

        summary = llm_service.synthesize_comprehensive_answer(
            text, bible_like, web_results
        )

        return {
            "summary": summary,
            "web_evidence": web_results
        }
    except Exception as e:
        logger.error(f"AI insights error: {e}")
        raise HTTPException(status_code=500, detail="AI insights failed")


@app.get("/api/interlinear")
async def interlinear(
    book: str = Query(...),
    chapter: int = Query(...),
    verse: int = Query(...)
):
    try:
        data_dir = str(Path(__file__).resolve().parent / "data")
        tokens = load_verse_interlinear(data_dir, book, chapter, verse)
        return {
            "book": book,
            "chapter": chapter,
            "verse": verse,
            "tokens": tokens
        }
    except Exception as e:
        logger.error(f"Interlinear error: {e}")
        raise HTTPException(status_code=500, detail="Interlinear lookup failed")


# API.Bible integration (requires API_BIBLE_KEY in env)
API_BIBLE_BASE = "https://api.scripture.api.bible/v1"

def _get_api_bible_key() -> str:
    key = os.getenv("API_BIBLE_KEY")
    if key:
        return key
    _ensure_env_vars(["API_BIBLE_KEY"])  # attempt fallback parse
    return os.getenv("API_BIBLE_KEY", "")

def _ensure_env_vars(keys):
    missing = [k for k in keys if not os.getenv(k)]
    if not missing:
        return
    try:
        # Fallback parse of backend/.env even if some lines are malformed
        raw_path = Path(__file__).resolve().parent / ".env"
        if raw_path.exists():
            raw = raw_path.read_text(encoding="utf-8", errors="ignore")
            for k in missing:
                if k + "=" in raw:
                    # take substring after k=
                    start = raw.find(k + "=") + len(k) + 1
                    end = len(raw)
                    for sep in ["\r\n", "\n", "\r"]:
                        idx = raw.find(sep, start)
                        if idx != -1:
                            end = min(end, idx)
                    val = raw[start:end].strip()
                    if val:
                        os.environ[k] = val
    except Exception:
        pass


@app.get("/api/translations-config")
async def translations_config():
    _ensure_env_vars([
        "API_BIBLE_ENGLISH_ID",
        "API_BIBLE_HEBREW_ID",
        "API_BIBLE_HINDI_ID",
        "API_BIBLE_TELUGU_ID",
    ])
    return {
        "default": "KJV_LOCAL",
        "options": [
            {"id": "KJV_LOCAL", "label": "English (KJV Local)"},
            {"id": os.getenv("API_BIBLE_ENGLISH_ID", ""), "label": "English (API.Bible)", "provider": "apibible"},
            {"id": os.getenv("API_BIBLE_HEBREW_ID", ""), "label": "Hebrew (API.Bible)", "provider": "apibible"},
            {"id": os.getenv("API_BIBLE_HINDI_ID", ""), "label": "Hindi", "provider": "apibible"},
            {"id": os.getenv("API_BIBLE_TELUGU_ID", ""), "label": "Telugu", "provider": "apibible"},
        ]
    }


@app.get("/api/chapter-apibible")
async def chapter_apibible(
    bible_id: str = Query(..., description="API.Bible Bible ID"),
    reference: str = Query(..., description="Reference string e.g., 'Genesis 1'"),
):
    api_bible_key = _get_api_bible_key()
    if not api_bible_key:
        raise HTTPException(status_code=400, detail="API_BIBLE_KEY not configured")
    try:
        url = f"{API_BIBLE_BASE}/bibles/{bible_id}/passages"
        headers = {"api-key": api_bible_key}
        params = {
            "reference": reference,
            "contentType": "html",
            "includeVerseNumbers": True,
            "includeTitles": False,
            "includeNotes": False,
            "includeChapterNumbers": True,
        }
        resp = http.get(url, headers=headers, params=params, timeout=20)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {
            "reference": reference,
            "bible_id": bible_id,
            "content": data.get("content", ""),
            "copyright": data.get("copyright", ""),
        }
    except Exception as e:
        logger.error(f"API.Bible fetch failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch chapter from API.Bible")



if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
