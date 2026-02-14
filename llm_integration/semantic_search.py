"""
Semantic Search Engine for Document Search Agent

Implements vector-based semantic search using sentence transformers,
with efficient embedding storage and hybrid search capabilities.
"""

import os
import json
import pickle
import hashlib
import logging
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from pathlib import Path
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from datetime import datetime

@dataclass
class SemanticSearchResult:
    """Result from semantic search operation"""
    document_path: str
    content: str
    semantic_score: float
    keyword_score: float = 0.0
    hybrid_score: float = 0.0
    embedding_vector: Optional[np.ndarray] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = {
            'document_path': self.document_path,
            'content': self.content,
            'semantic_score': float(self.semantic_score),
            'keyword_score': float(self.keyword_score),
            'hybrid_score': float(self.hybrid_score),
            'metadata': self.metadata or {}
        }
        return result

@dataclass
class DocumentEmbedding:
    """Document with its embedding vector"""
    document_path: str
    content: str
    embedding: np.ndarray
    metadata: Dict[str, Any]
    created_at: datetime
    content_hash: str

class SemanticSearchEngine:
    """
    Vector-based semantic search engine with hybrid search capabilities.
    
    Features:
    - Text embedding generation using sentence transformers
    - Efficient vector storage and retrieval with FAISS
    - Hybrid search combining semantic and keyword matching
    - Embedding caching to avoid regeneration
    - Scalable document indexing
    """
    
    def __init__(self, cache_dir: str = "cache/semantic", model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize semantic search engine.
        
        Args:
            cache_dir: Directory for caching embeddings and indexes
            model_name: Sentence transformer model to use
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.model_name = model_name
        self.model = None
        self.index = None
        self.document_embeddings: List[DocumentEmbedding] = []
        self.embedding_dim = None
        
        # Configuration
        self.semantic_weight = 0.7  # Weight for semantic similarity
        self.keyword_weight = 0.3   # Weight for keyword matching
        self.max_results = 50       # Maximum results to return
        
        # Cache files
        self.embeddings_cache_file = self.cache_dir / "document_embeddings.pkl"
        self.index_cache_file = self.cache_dir / "faiss_index.bin"
        self.metadata_cache_file = self.cache_dir / "index_metadata.json"
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Initialize model and load cache
        self._initialize_model()
        self._load_cached_data()
    
    def _initialize_model(self) -> bool:
        """Initialize the sentence transformer model"""
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            self.logger.warning("sentence-transformers not available. Semantic search disabled.")
            return False
            
        try:
            self.logger.info(f"Loading sentence transformer model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            self.logger.info(f"Model loaded successfully. Embedding dimension: {self.embedding_dim}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load sentence transformer model: {e}")
            return False
    
    def _load_cached_data(self):
        """Load cached embeddings and FAISS index"""
        try:
            # Load document embeddings
            if self.embeddings_cache_file.exists():
                with open(self.embeddings_cache_file, 'rb') as f:
                    self.document_embeddings = pickle.load(f)
                self.logger.info(f"Loaded {len(self.document_embeddings)} cached embeddings")
            
            # Load FAISS index
            if self.index_cache_file.exists() and FAISS_AVAILABLE:
                self.index = faiss.read_index(str(self.index_cache_file))
                self.logger.info("Loaded cached FAISS index")
                
            # Load metadata
            if self.metadata_cache_file.exists():
                with open(self.metadata_cache_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    self.logger.info(f"Loaded index metadata: {metadata}")
                    
        except Exception as e:
            self.logger.error(f"Failed to load cached data: {e}")
            # Reset on cache corruption
            self.document_embeddings = []
            self.index = None
    
    def _save_cached_data(self):
        """Save embeddings and FAISS index to cache"""
        try:
            # Save document embeddings
            with open(self.embeddings_cache_file, 'wb') as f:
                pickle.dump(self.document_embeddings, f)
            
            # Save FAISS index
            if self.index is not None and FAISS_AVAILABLE:
                faiss.write_index(self.index, str(self.index_cache_file))
            
            # Save metadata
            metadata = {
                'model_name': self.model_name,
                'embedding_dim': self.embedding_dim,
                'document_count': len(self.document_embeddings),
                'last_updated': datetime.now().isoformat()
            }
            with open(self.metadata_cache_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
                
            self.logger.info("Cached semantic search data saved")
            
        except Exception as e:
            self.logger.error(f"Failed to save cached data: {e}")
    
    def _compute_content_hash(self, content: str) -> str:
        """Compute hash for content to detect changes"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def generate_embeddings(self, texts: List[str]) -> Optional[np.ndarray]:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            Array of embeddings or None if model unavailable
        """
        if not self.model:
            self.logger.warning("Sentence transformer model not available")
            return None
            
        try:
            embeddings = self.model.encode(texts, show_progress_bar=len(texts) > 10)
            return np.array(embeddings)
        except Exception as e:
            self.logger.error(f"Failed to generate embeddings: {e}")
            return None
    
    def index_documents(self, documents: List[Dict[str, Any]], force_reindex: bool = False) -> bool:
        """
        Build semantic index for a collection of documents.
        
        Args:
            documents: List of document dictionaries with 'path', 'content', and 'metadata'
            force_reindex: Force regeneration of all embeddings
            
        Returns:
            True if indexing successful
        """
        if not self.model:
            self.logger.warning("Cannot index documents without sentence transformer model")
            return False
        
        try:
            new_embeddings = []
            texts_to_embed = []
            docs_to_embed = []
            
            # Check which documents need embedding
            existing_hashes = {emb.document_path: emb.content_hash for emb in self.document_embeddings}
            
            for doc in documents:
                path = doc['path']
                content = doc['content']
                content_hash = self._compute_content_hash(content)
                
                # Skip if already embedded and content unchanged
                if not force_reindex and path in existing_hashes and existing_hashes[path] == content_hash:
                    # Keep existing embedding
                    existing_emb = next(emb for emb in self.document_embeddings if emb.document_path == path)
                    new_embeddings.append(existing_emb)
                    continue
                
                # Queue for embedding
                texts_to_embed.append(content)
                docs_to_embed.append(doc)
            
            # Generate embeddings for new/changed documents
            if texts_to_embed:
                self.logger.info(f"Generating embeddings for {len(texts_to_embed)} documents")
                embeddings_array = self.generate_embeddings(texts_to_embed)
                
                if embeddings_array is not None:
                    for i, doc in enumerate(docs_to_embed):
                        doc_embedding = DocumentEmbedding(
                            document_path=doc['path'],
                            content=doc['content'],
                            embedding=embeddings_array[i],
                            metadata=doc.get('metadata', {}),
                            created_at=datetime.now(),
                            content_hash=self._compute_content_hash(doc['content'])
                        )
                        new_embeddings.append(doc_embedding)
            
            # Update document embeddings
            self.document_embeddings = new_embeddings
            
            # Build FAISS index if available
            if FAISS_AVAILABLE and self.document_embeddings:
                all_embeddings = np.vstack([emb.embedding for emb in self.document_embeddings])
                
                # Create FAISS index
                if all_embeddings.shape[0] > 1000:
                    # Use IVF index for large collections
                    quantizer = faiss.IndexFlatIP(self.embedding_dim)
                    self.index = faiss.IndexIVFFlat(quantizer, self.embedding_dim, min(100, all_embeddings.shape[0] // 10))
                    self.index.train(all_embeddings)
                else:
                    # Use flat index for smaller collections
                    self.index = faiss.IndexFlatIP(self.embedding_dim)
                
                # Add embeddings to index
                self.index.add(all_embeddings)
                self.logger.info(f"Built FAISS index with {self.index.ntotal} vectors")
            
            # Save to cache
            self._save_cached_data()
            
            self.logger.info(f"Successfully indexed {len(self.document_embeddings)} documents")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to index documents: {e}")
            return False
    
    def semantic_search(self, query: str, top_k: int = 10) -> List[SemanticSearchResult]:
        """
        Perform vector similarity search.
        
        Args:
            query: Search query text
            top_k: Number of top results to return
            
        Returns:
            List of semantic search results
        """
        if not self.model or not self.document_embeddings:
            self.logger.warning("Cannot perform semantic search: model or embeddings unavailable")
            return []
        
        try:
            # Generate query embedding
            query_embedding = self.generate_embeddings([query])
            if query_embedding is None:
                return []
            
            query_vector = query_embedding[0].reshape(1, -1)
            
            results = []
            
            if self.index is not None and FAISS_AVAILABLE:
                # Use FAISS for fast similarity search
                scores, indices = self.index.search(query_vector, min(top_k, len(self.document_embeddings)))
                
                for score, idx in zip(scores[0], indices[0]):
                    if idx >= 0 and idx < len(self.document_embeddings):
                        doc_emb = self.document_embeddings[idx]
                        result = SemanticSearchResult(
                            document_path=doc_emb.document_path,
                            content=doc_emb.content,
                            semantic_score=float(score),
                            metadata=doc_emb.metadata
                        )
                        results.append(result)
            else:
                # Fallback to numpy similarity calculation
                similarities = []
                for doc_emb in self.document_embeddings:
                    # Cosine similarity
                    doc_vector = doc_emb.embedding.reshape(1, -1)
                    similarity = np.dot(query_vector, doc_vector.T)[0][0]
                    similarities.append((similarity, doc_emb))
                
                # Sort by similarity and take top k
                similarities.sort(key=lambda x: x[0], reverse=True)
                
                for score, doc_emb in similarities[:top_k]:
                    result = SemanticSearchResult(
                        document_path=doc_emb.document_path,
                        content=doc_emb.content,
                        semantic_score=float(score),
                        metadata=doc_emb.metadata
                    )
                    results.append(result)
            
            self.logger.info(f"Semantic search for '{query}' returned {len(results)} results")
            return results
            
        except Exception as e:
            self.logger.error(f"Semantic search failed: {e}")
            return []
    
    def _keyword_score(self, query: str, content: str) -> float:
        """Calculate keyword-based relevance score"""
        query_words = set(query.lower().split())
        content_words = set(content.lower().split())
        
        if not query_words:
            return 0.0
        
        # Simple keyword overlap score
        overlap = len(query_words.intersection(content_words))
        return overlap / len(query_words)
    
    def hybrid_search(self, query: str, top_k: int = 10, 
                     semantic_weight: Optional[float] = None,
                     keyword_weight: Optional[float] = None) -> List[SemanticSearchResult]:
        """
        Combine semantic and keyword search with weighted scoring.
        
        Args:
            query: Search query text
            top_k: Number of top results to return
            semantic_weight: Weight for semantic similarity (default: self.semantic_weight)
            keyword_weight: Weight for keyword matching (default: self.keyword_weight)
            
        Returns:
            List of hybrid search results
        """
        if not self.document_embeddings:
            return []
        
        # Use default weights if not provided
        sem_weight = semantic_weight if semantic_weight is not None else self.semantic_weight
        key_weight = keyword_weight if keyword_weight is not None else self.keyword_weight
        
        # Normalize weights
        total_weight = sem_weight + key_weight
        if total_weight > 0:
            sem_weight /= total_weight
            key_weight /= total_weight
        
        try:
            # Get semantic search results (more than needed for hybrid ranking)
            semantic_results = self.semantic_search(query, top_k * 2)
            
            # Calculate hybrid scores
            hybrid_results = []
            for result in semantic_results:
                # Calculate keyword score
                keyword_score = self._keyword_score(query, result.content)
                
                # Combine scores
                hybrid_score = (sem_weight * result.semantic_score + 
                              key_weight * keyword_score)
                
                # Update result
                result.keyword_score = keyword_score
                result.hybrid_score = hybrid_score
                hybrid_results.append(result)
            
            # Also check documents that might have high keyword scores but low semantic scores
            semantic_paths = {r.document_path for r in semantic_results}
            for doc_emb in self.document_embeddings:
                if doc_emb.document_path not in semantic_paths:
                    keyword_score = self._keyword_score(query, doc_emb.content)
                    if keyword_score > 0.1:  # Threshold for keyword relevance
                        hybrid_score = key_weight * keyword_score
                        result = SemanticSearchResult(
                            document_path=doc_emb.document_path,
                            content=doc_emb.content,
                            semantic_score=0.0,
                            keyword_score=keyword_score,
                            hybrid_score=hybrid_score,
                            metadata=doc_emb.metadata
                        )
                        hybrid_results.append(result)
            
            # Sort by hybrid score and return top k
            hybrid_results.sort(key=lambda x: x.hybrid_score, reverse=True)
            final_results = hybrid_results[:top_k]
            
            self.logger.info(f"Hybrid search for '{query}' returned {len(final_results)} results "
                           f"(semantic_weight={sem_weight:.2f}, keyword_weight={key_weight:.2f})")
            
            return final_results
            
        except Exception as e:
            self.logger.error(f"Hybrid search failed: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get semantic search engine statistics"""
        return {
            'model_name': self.model_name,
            'model_available': self.model is not None,
            'embedding_dimension': self.embedding_dim,
            'indexed_documents': len(self.document_embeddings),
            'faiss_available': FAISS_AVAILABLE,
            'faiss_index_size': self.index.ntotal if self.index else 0,
            'cache_dir': str(self.cache_dir),
            'semantic_weight': self.semantic_weight,
            'keyword_weight': self.keyword_weight
        }
    
    def clear_cache(self):
        """Clear all cached data"""
        try:
            for cache_file in [self.embeddings_cache_file, self.index_cache_file, self.metadata_cache_file]:
                if cache_file.exists():
                    cache_file.unlink()
            
            self.document_embeddings = []
            self.index = None
            self.logger.info("Semantic search cache cleared")
            
        except Exception as e:
            self.logger.error(f"Failed to clear cache: {e}")

# Singleton instance for global access
_semantic_search_engine = None

def get_semantic_search_engine() -> SemanticSearchEngine:
    """Get or create global semantic search engine instance"""
    global _semantic_search_engine
    if _semantic_search_engine is None:
        _semantic_search_engine = SemanticSearchEngine()
    return _semantic_search_engine