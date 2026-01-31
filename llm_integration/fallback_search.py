"""Fallback search implementation for when LLM is unavailable."""

import re
from typing import List, Dict, Any
from difflib import SequenceMatcher
import logging


class FallbackSearcher:
    """Text-based search when LLM is not available."""
    
    def __init__(self):
        """Initialize fallback search system."""
        self.logger = logging.getLogger(__name__)
        
        # Common stopwords to ignore in search
        self.stopwords = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 
            'from', 'about', 'into', 'through', 'during', 'before', 'after', 'above', 
            'below', 'up', 'down', 'out', 'off', 'over', 'under', 'again', 'further', 
            'then', 'once', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 
            'might', 'must', 'can', 'a', 'an', 'this', 'that', 'these', 'those'
        }
    
    def calculate_relevance(self, query: str, document_text: str, document_path: str = "") -> Dict[str, Any]:
        """
        Calculate relevance score using text matching algorithms.
        
        Args:
            query: Search query
            document_text: Document content
            document_path: Path to document (for context)
            
        Returns:
            Dictionary with relevance analysis similar to LLM format
        """
        try:
            # Normalize text
            query_lower = query.lower()
            doc_lower = document_text.lower()
            
            # Extract keywords from query and document
            query_words = self._extract_keywords(query_lower)
            doc_words = self._extract_keywords(doc_lower)
            
            if not query_words:
                return self._create_zero_result("Empty query")
            
            if not doc_words:
                return self._create_zero_result("Empty document")
            
            # Calculate various similarity metrics
            exact_matches = self._calculate_exact_matches(query_words, doc_words)
            fuzzy_score = self._fuzzy_match_score(query_words, doc_words)
            phrase_score = self._phrase_match_score(query_lower, doc_lower)
            position_score = self._position_based_score(query_lower, doc_lower)
            
            # Weighted combination of scores (fixed coefficients)
            relevance = (
                exact_matches * 0.40 +      # Exact word matches (most important) - 40%
                fuzzy_score * 0.25 +        # Similar words - 25%
                phrase_score * 0.25 +       # Phrase matches - 25%
                position_score * 0.10       # Position of matches - 10%
            )
            
            relevance = min(100.0, max(0.0, relevance))
            
            # Generate key matches
            key_matches = self._find_key_matches(query_words, document_text)
            
            # Generate simple summary
            summary = self._generate_simple_summary(document_text)
            
            # Generate reasoning
            reasoning = self._generate_reasoning(exact_matches, fuzzy_score, phrase_score, query_words)
            
            # Calculate confidence based on match quality
            confidence = min(1.0, relevance / 100.0 * 0.8)  # Max 0.8 for text search
            
            result = {
                'relevance_score': round(relevance, 1),
                'confidence': round(confidence, 2),
                'key_matches': key_matches[:5],  # Limit to top 5
                'summary': summary,
                'reasoning': reasoning,
                'method': 'text_search'
            }
            
            self.logger.debug(f"Fallback search score: {relevance:.1f} for query '{query[:30]}...'")
            return result
            
        except Exception as e:
            self.logger.error(f"Fallback search failed: {e}")
            return self._create_zero_result(f"Search error: {str(e)}")
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful words from text."""
        # Find words (letters, numbers, basic punctuation)
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Filter out stopwords and very short words
        keywords = []
        for word in words:
            if len(word) > 2 and word not in self.stopwords:
                keywords.append(word)
        
        return keywords
    
    def _calculate_exact_matches(self, query_words: List[str], doc_words: List[str]) -> float:
        """Calculate score based on exact word matches."""
        if not query_words:
            return 0.0
        
        doc_word_set = set(doc_words)
        matches = sum(1 for word in query_words if word in doc_word_set)
        
        return (matches / len(query_words)) * 100
    
    def _fuzzy_match_score(self, query_words: List[str], doc_words: List[str]) -> float:
        """Calculate fuzzy matching score using string similarity."""
        if not query_words or not doc_words:
            return 0.0
        
        total_similarity = 0
        match_count = 0
        
        for q_word in query_words:
            best_match = 0
            for d_word in doc_words:
                # Use SequenceMatcher for similarity
                similarity = SequenceMatcher(None, q_word, d_word).ratio()
                if similarity > 0.7:  # Only consider good matches
                    best_match = max(best_match, similarity)
            
            if best_match > 0:
                total_similarity += best_match
                match_count += 1
        
        if match_count == 0:
            return 0.0
        
        return (total_similarity / len(query_words)) * 100
    
    def _phrase_match_score(self, query: str, document_text: str) -> float:
        """Calculate score based on phrase matches."""
        # Check for exact phrase match
        if query in document_text:
            return 100.0
        
        # Check for partial phrase matches
        query_words = query.split()
        if len(query_words) < 2:
            return 0.0
        
        # Look for sequences of query words
        max_sequence = 0
        for i in range(len(query_words)):
            for j in range(i + 2, len(query_words) + 1):
                phrase = ' '.join(query_words[i:j])
                if phrase in document_text:
                    max_sequence = max(max_sequence, j - i)
        
        return (max_sequence / len(query_words)) * 100
    
    def _position_based_score(self, query: str, document_text: str) -> float:
        """Give higher scores for matches near the beginning of the document."""
        # Find first occurrence of query or query words
        words = query.split()
        first_match_pos = len(document_text)
        
        for word in words:
            pos = document_text.find(word)
            if pos != -1:
                first_match_pos = min(first_match_pos, pos)
        
        if first_match_pos == len(document_text):
            return 0.0
        
        # Score based on position (earlier = higher score)
        position_ratio = first_match_pos / len(document_text)
        return max(0, (1 - position_ratio) * 100)
    
    def _find_key_matches(self, query_words: List[str], document_text: str) -> List[str]:
        """Find key matching phrases in the document."""
        matches = []
        doc_lower = document_text.lower()
        
        # Find exact word matches with context
        for word in query_words:
            pattern = rf'\b\w*{re.escape(word)}\w*\b'
            found_matches = re.finditer(pattern, doc_lower)
            
            for match in found_matches:
                start = max(0, match.start() - 20)
                end = min(len(document_text), match.end() + 20)
                context = document_text[start:end].strip()
                
                # Clean up the context
                context = ' '.join(context.split())
                if context not in matches and len(context) > len(word):
                    matches.append(context)
                
                if len(matches) >= 10:  # Limit to prevent too many matches
                    break
        
        return matches
    
    def _generate_simple_summary(self, document_text: str, max_length: int = 150) -> str:
        """Generate a simple summary by taking first meaningful sentences."""
        if len(document_text) <= max_length:
            return document_text.strip()
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', document_text)
        
        summary = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            if len(summary + sentence) <= max_length:
                summary += sentence + ". "
            else:
                break
        
        if not summary:
            # Fallback: just truncate
            summary = document_text[:max_length].strip() + "..."
        
        return summary.strip()
    
    def _generate_reasoning(self, exact_score: float, fuzzy_score: float, 
                          phrase_score: float, query_words: List[str]) -> str:
        """Generate reasoning explanation for the score."""
        reasons = []
        
        if exact_score > 0:
            reasons.append(f"Found exact matches for {exact_score:.0f}% of query words")
        
        if fuzzy_score > 0:
            reasons.append(f"Found similar words (fuzzy match score: {fuzzy_score:.0f}%)")
        
        if phrase_score > 0:
            reasons.append(f"Found phrase matches (score: {phrase_score:.0f}%)")
        
        if not reasons:
            reasons.append("No significant matches found")
        
        return "; ".join(reasons) + f" (query: {len(query_words)} words)"
    
    def _create_zero_result(self, reason: str) -> Dict[str, Any]:
        """Create a zero-score result with explanation."""
        return {
            'relevance_score': 0.0,
            'confidence': 0.0,
            'key_matches': [],
            'summary': '',
            'reasoning': reason,
            'method': 'text_search'
        }