"""Query Intent Understanding MCP Tool for Phase 5."""

import json
import logging
from typing import Dict, Any, Optional

from llm_integration.query_parser import QueryIntentParser
from llm_integration.ollama_client import OllamaClient
from llm_integration.query_types import QueryIntent


class QueryIntentTool:
    """MCP tool for natural language query intent understanding."""
    
    def __init__(self):
        """Initialize the query intent tool."""
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        try:
            self.ollama_client = OllamaClient()
            self.parser = QueryIntentParser(self.ollama_client)
            self.logger.info("QueryIntentTool initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize QueryIntentTool: {e}")
            self.ollama_client = None
            self.parser = None
    
    async def parse_query_intent(self, query: str, include_detailed_analysis: bool = True) -> Dict[str, Any]:
        """
        Parse natural language query and extract structured intent.
        
        Args:
            query: Natural language query string
            include_detailed_analysis: Include detailed LLM analysis
            
        Returns:
            Dict containing structured query intent information
        """
        try:
            if not self.parser:
                return {
                    "success": False,
                    "error": "Query parser not initialized",
                    "fallback_keywords": self._extract_basic_keywords(query)
                }
            
            self.logger.info(f"Parsing query intent: '{query}'")
            
            # Parse the query into structured intent
            intent: QueryIntent = await self.parser.parse_query(query)
            
            # Convert to response format
            response = {
                "success": True,
                "query": query,
                "intent": intent.to_dict()
            }
            
            # Add simplified fields for easier consumption
            response["simplified"] = {
                "intent_type": intent.intent_type.value,
                "confidence": intent.confidence,
                "main_topics": intent.main_topics,
                "keywords": intent.keywords + intent.expanded_keywords,
                "file_types": [ft.value for ft in intent.constraints.file_types],
                "time_constraint": intent.constraints.time_constraint.value if intent.constraints.time_constraint else None,
                "needs_clarification": len(intent.clarifying_questions) > 0,
                "clarifying_questions": intent.clarifying_questions[:3]  # Limit to top 3
            }
            
            # Add search suggestions for low confidence queries
            if intent.confidence < 0.6:
                response["suggestions"] = await self._generate_search_suggestions(intent)
            
            self.logger.info(f"Query parsed successfully: {intent.intent_type.value} (confidence: {intent.confidence:.2f})")
            return response
            
        except Exception as e:
            self.logger.error(f"Error parsing query intent: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "fallback_keywords": self._extract_basic_keywords(query)
            }
    
    async def analyze_search_intent(self, query: str) -> Dict[str, Any]:
        """
        Focused analysis for search intent extraction.
        
        Args:
            query: Natural language query string
            
        Returns:
            Dict with search-focused intent analysis
        """
        try:
            full_intent = await self.parse_query_intent(query, include_detailed_analysis=True)
            
            if not full_intent.get("success", False):
                return full_intent
            
            intent_data = full_intent["intent"]
            
            # Extract search-relevant information
            search_intent = {
                "success": True,
                "original_query": query,
                "search_type": intent_data["intent_type"],
                "search_confidence": intent_data["confidence"],
                
                # Search terms
                "primary_keywords": intent_data["keywords"][:5],
                "expanded_keywords": intent_data["expanded_keywords"][:10],
                "semantic_concepts": intent_data["semantic_concepts"],
                
                # Filters
                "file_type_filters": intent_data["constraints"]["file_types"],
                "time_constraint": intent_data["constraints"]["time_constraint"],
                "date_range": {
                    "start": intent_data["constraints"]["date_range_start"],
                    "end": intent_data["constraints"]["date_range_end"]
                },
                
                # Query enhancement
                "enhanced_query_variants": self._generate_query_variants(intent_data),
                "search_strategy": self._determine_search_strategy(intent_data),
                
                # User guidance
                "clarification_needed": len(intent_data["clarifying_questions"]) > 0,
                "clarifying_questions": intent_data["clarifying_questions"],
                "confidence_level": self._interpret_confidence(intent_data["confidence"])
            }
            
            return search_intent
            
        except Exception as e:
            self.logger.error(f"Error analyzing search intent: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query
            }
    
    async def expand_query_terms(self, query: str) -> Dict[str, Any]:
        """
        Generate expanded search terms for better search recall.
        
        Args:
            query: Original search query
            
        Returns:
            Dict with expanded search terms and concepts
        """
        try:
            intent = await self.parse_query_intent(query, include_detailed_analysis=True)
            
            if not intent.get("success", False):
                return {
                    "success": False,
                    "error": "Failed to parse query for expansion",
                    "original_query": query
                }
            
            intent_data = intent["intent"]
            
            return {
                "success": True,
                "original_query": query,
                "original_keywords": intent_data["keywords"],
                "expanded_keywords": intent_data["expanded_keywords"], 
                "semantic_concepts": intent_data["semantic_concepts"],
                "suggested_searches": self._generate_alternative_searches(intent_data),
                "search_categories": self._categorize_search_terms(intent_data)
            }
            
        except Exception as e:
            self.logger.error(f"Error expanding query terms: {e}")
            return {
                "success": False,
                "error": str(e),
                "original_query": query
            }
    
    def _extract_basic_keywords(self, query: str) -> list:
        """Extract basic keywords as fallback."""
        import re
        
        # Simple keyword extraction
        words = re.findall(r'\b\w+\b', query.lower())
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        return keywords[:10]
    
    async def _generate_search_suggestions(self, intent: QueryIntent) -> Dict[str, Any]:
        """Generate search suggestions for ambiguous queries."""
        suggestions = {
            "alternative_phrasings": [],
            "specific_searches": [],
            "broader_searches": [],
            "related_topics": intent.semantic_concepts[:5]
        }
        
        # Generate alternative phrasings based on main topics
        for topic in intent.main_topics[:3]:
            suggestions["specific_searches"].append(f"Find documents about {topic}")
            suggestions["broader_searches"].append(f"Show all {topic} related files")
        
        # Add file type specific suggestions
        if intent.constraints.file_types:
            for file_type in intent.constraints.file_types[:2]:
                suggestions["alternative_phrasings"].append(
                    f"Search for {file_type.value} files containing: {' '.join(intent.keywords[:3])}"
                )
        
        return suggestions
    
    def _generate_query_variants(self, intent_data: Dict[str, Any]) -> list:
        """Generate alternative query formulations."""
        variants = []
        
        keywords = intent_data["keywords"][:3]
        expanded = intent_data["expanded_keywords"][:3]
        
        if keywords:
            # Keyword-focused variants
            variants.append(" ".join(keywords))
            
            # Add expanded terms
            if expanded:
                variants.append(" ".join(keywords + expanded[:2]))
            
            # Topic-focused variants
            for topic in intent_data["main_topics"][:2]:
                variants.append(f"{topic} {' '.join(keywords[:2])}")
        
        return variants[:5]  # Limit to 5 variants
    
    def _determine_search_strategy(self, intent_data: Dict[str, Any]) -> str:
        """Determine optimal search strategy based on intent."""
        confidence = intent_data["confidence"]
        has_time_constraint = intent_data["constraints"]["time_constraint"] is not None
        has_file_types = len(intent_data["constraints"]["file_types"]) > 0
        keyword_count = len(intent_data["keywords"])
        
        if confidence > 0.8 and keyword_count >= 3:
            return "precise_search"
        elif confidence > 0.6 and (has_time_constraint or has_file_types):
            return "filtered_search" 
        elif keyword_count >= 5:
            return "keyword_rich_search"
        else:
            return "exploratory_search"
    
    def _interpret_confidence(self, confidence: float) -> str:
        """Interpret confidence score as human-readable level."""
        if confidence >= 0.8:
            return "high"
        elif confidence >= 0.6:
            return "medium"
        elif confidence >= 0.4:
            return "low"
        else:
            return "very_low"
    
    def _generate_alternative_searches(self, intent_data: Dict[str, Any]) -> list:
        """Generate alternative search suggestions."""
        alternatives = []
        
        main_topics = intent_data["main_topics"][:2]
        keywords = intent_data["keywords"][:3]
        
        # Topic-based alternatives
        for topic in main_topics:
            alternatives.append(f"Recent documents about {topic}")
            alternatives.append(f"All {topic} files")
        
        # Keyword-based alternatives
        if len(keywords) >= 2:
            alternatives.append(f"Documents containing {keywords[0]} and {keywords[1]}")
        
        # File type alternatives
        file_types = intent_data["constraints"]["file_types"]
        if file_types:
            for ft in file_types[:2]:
                alternatives.append(f"All {ft} files with {keywords[0] if keywords else main_topics[0] if main_topics else 'content'}")
        
        return alternatives[:6]
    
    def _categorize_search_terms(self, intent_data: Dict[str, Any]) -> Dict[str, list]:
        """Categorize search terms by type."""
        return {
            "topics": intent_data["main_topics"][:5],
            "keywords": intent_data["keywords"][:10],
            "concepts": intent_data["semantic_concepts"][:5],
            "expanded_terms": intent_data["expanded_keywords"][:10],
            "technical_terms": [
                term for term in intent_data["expanded_keywords"] 
                if len(term) > 6  # Rough heuristic for technical terms
            ][:5]
        }