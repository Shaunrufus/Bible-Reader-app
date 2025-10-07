import json
import logging

# Attempt to import heavy, non-pure-Python dependencies. If unavailable in Lambda,
# we fall back to a minimal, pure-Python implementation to avoid large package sizes.
try:
    import numpy as np  # type: ignore
    import faiss  # type: ignore
    from sentence_transformers import SentenceTransformer  # type: ignore
    _HAVE_VECTOR_STACK = True
except Exception:  # pragma: no cover - environment-based
    _HAVE_VECTOR_STACK = False

from models.bible_models import BibleVerse, VerseEmbedding, BibleBook, BibleVersion

logger = logging.getLogger(__name__)


if _HAVE_VECTOR_STACK:
    class BibleVectorSearch:
        def __init__(self, db, model_name="paraphrase-MiniLM-L3-v2"):
            self.db = db
            self.model_name = model_name
            self.model = SentenceTransformer(model_name)
            self.dimension = 384
            self.index = None
            self.verse_id_mapping = {}

        def create_embeddings_for_verses(self, version_abbr="KJV", batch_size=100):
            version = self.db.query(BibleVersion).filter(
                BibleVersion.abbreviation == version_abbr
            ).first()
            if not version:
                logger.error(f"Version {version_abbr} not found")
                return False

            verses = self.db.query(BibleVerse).filter(
                BibleVerse.version_id == version.id
            ).order_by(BibleVerse.id).all()
            if not verses:
                logger.error(f"No verses found for version {version_abbr}")
                return False
            for i in range(0, len(verses), batch_size):
                batch_verses = verses[i:i + batch_size]
                batch_texts = [verse.text for verse in batch_verses]
                embeddings = self.model.encode(batch_texts, show_progress_bar=False)
                for verse, embedding in zip(batch_verses, embeddings):
                    existing = self.db.query(VerseEmbedding).filter(
                        VerseEmbedding.verse_id == verse.id,
                        VerseEmbedding.embedding_model == self.model_name
                    ).first()
                    if not existing:
                        verse_embedding = VerseEmbedding(
                            verse_id=verse.id,
                            embedding_model=self.model_name,
                            embedding_vector=json.dumps(embedding.tolist())
                        )
                        self.db.add(verse_embedding)
                self.db.commit()
            logger.info(f"Completed creating embeddings for {version_abbr}")
            return True

        def build_faiss_index(self, version_abbr="KJV"):
            version = self.db.query(BibleVersion).filter(
                BibleVersion.abbreviation == version_abbr
            ).first()
            embeddings_query = self.db.query(VerseEmbedding, BibleVerse).with_entities(VerseEmbedding, BibleVerse).join(
                BibleVerse, VerseEmbedding.verse_id == BibleVerse.id
            ).filter(
                BibleVerse.version_id == version.id,
                VerseEmbedding.embedding_model == self.model_name
            ).order_by(BibleVerse.id)
            embeddings_data = embeddings_query.all()
            if not embeddings_data:
                logger.warning("No embeddings found to build index.")
                return False
            try:
                logger.debug(f"First embeddings row type: {type(embeddings_data[0])}")
            except Exception:
                pass
            embeddings_matrix = []
            self.verse_id_mapping = {}
            for idx, item in enumerate(embeddings_data):
                # Normalize item to (embedding_record, verse)
                embedding_record = None
                verse = None

                # Case 1: ORM returned a tuple (VerseEmbedding, BibleVerse)
                if isinstance(item, tuple):
                    if len(item) == 2:
                        embedding_record, verse = item
                    else:
                        # Unexpected tuple shape; skip safely
                        continue
                # Case 2: SQLAlchemy Row or sequence with two elements
                elif hasattr(item, '__len__') and not isinstance(item, (str, bytes)):
                    try:
                        if len(item) == 2:
                            embedding_record, verse = item[0], item[1]
                    except Exception:
                        embedding_record = None
                        verse = None
                # Case 3: SQLAlchemy RowMapping via _mapping (fallback)
                elif hasattr(item, '_mapping'):
                    mapping = item._mapping
                    embedding_record = mapping.get(0) if hasattr(mapping, 'get') else None
                    verse = mapping.get(1) if hasattr(mapping, 'get') else None
                # Case 4: Single ORM instance (likely VerseEmbedding)
                elif hasattr(item, 'embedding_vector'):
                    embedding_record = item
                    verse = getattr(item, 'verse', None)
                # Case 5: Mixed attributes on a container-like object
                else:
                    embedding_record = getattr(item, 'VerseEmbedding', None)
                    verse = getattr(item, 'BibleVerse', None)

                # Fallback: fetch verse by foreign key if still missing
                if embedding_record is not None and verse is None:
                    verse = self.db.query(BibleVerse).filter(BibleVerse.id == embedding_record.verse_id).first()

                if verse is None:
                    continue

                embedding_vector = json.loads(embedding_record.embedding_vector)
                embeddings_matrix.append(embedding_vector)
                self.verse_id_mapping[idx] = verse.id

            embeddings_matrix = np.array(embeddings_matrix, dtype=np.float32)
            self.index = faiss.IndexFlatIP(self.dimension)
            self.index.add(embeddings_matrix)
            logger.info(f"FAISS index built successfully with {self.index.ntotal} vectors")
            return True

        def semantic_search(self, query, top_k=10, version_abbr="KJV"):
            if self.index is None:
                built = self.build_faiss_index(version_abbr)
                if (not built or self.index is None):
                    # Try to create embeddings on-demand, then rebuild
                    try:
                        created = self.create_embeddings_for_verses(version_abbr)
                        if created:
                            built = self.build_faiss_index(version_abbr)
                    except Exception as e:
                        logger.error(f"Failed on-demand embeddings: {e}")
                if not built or self.index is None:
                    logger.warning("No index available for semantic search")
                    return []
            query_embedding = self.model.encode([query])
            query_embedding = query_embedding.astype(np.float32)
            similarities, indices = self.index.search(query_embedding, top_k)
            results = []
            for sim, idx in zip(similarities[0], indices[0]):
                if idx == -1:
                    continue
                verse_id = self.verse_id_mapping.get(idx)
                if verse_id:
                    verse = self.db.query(BibleVerse).join(BibleBook).join(BibleVersion).filter(
                        BibleVerse.id == verse_id
                    ).first()
                    if verse:
                        results.append({
                            'verse_id': verse.id,
                            'book_name': verse.book.name,
                            'chapter': verse.chapter,
                            'verse_number': verse.verse_number,
                            'text': verse.text,
                            'version': verse.version.abbreviation,
                            'similarity_score': float(sim),
                            'reference': f"{verse.book.name} {verse.chapter}:{verse.verse_number}"
                        })
            return results

        def topical_search(self, topic, top_k=20, version_abbr="KJV"):
            expanded_queries = [
                topic,
                f"{topic} in the Bible",
                f"Biblical {topic}",
                f"Scripture about {topic}"
            ]
            all_results = []
            seen_verse_ids = set()
            for query in expanded_queries:
                results = self.semantic_search(query, top_k=top_k//len(expanded_queries)+5, version_abbr=version_abbr)
                for result in results:
                    if result['verse_id'] not in seen_verse_ids:
                        all_results.append(result)
                        seen_verse_ids.add(result['verse_id'])
            all_results.sort(key=lambda x: x['similarity_score'], reverse=True)
            final_results = all_results[:top_k]
            grouped_results = {}
            for result in final_results:
                book_name = result['book_name']
                if book_name not in grouped_results:
                    grouped_results[book_name] = []
                grouped_results[book_name].append(result)
            return {
                'topic': topic,
                'total_results': len(final_results),
                'verses': final_results,
                'grouped_by_book': grouped_results
            }
else:
    # Minimal, dependency-free fallback to keep Lambda small. Semantic methods return
    # empty results to avoid importing heavy ML stacks.
    class BibleVectorSearch:
        def __init__(self, db, model_name="paraphrase-MiniLM-L3-v2"):
            self.db = db
            self.model_name = model_name

        def create_embeddings_for_verses(self, version_abbr="KJV", batch_size=100):
            logger.info("Vector stack unavailable; skipping embeddings creation.")
            return False

        def build_faiss_index(self, version_abbr="KJV"):
            logger.info("Vector stack unavailable; skipping FAISS index build.")
            return False

        def semantic_search(self, query, top_k=10, version_abbr="KJV"):
            logger.info("Vector stack unavailable; semantic search disabled; returning empty list.")
            return []

        def topical_search(self, topic, top_k=20, version_abbr="KJV"):
            logger.info("Vector stack unavailable; topical search disabled; returning empty result.")
            return {
                'topic': topic,
                'total_results': 0,
                'verses': [],
                'grouped_by_book': {}
            }
