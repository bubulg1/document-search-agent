#!/usr/bin/env python3
"""
Enhanced Query Processing for Phase 5 Step 4
==========================================

Provides intelligent query expansion, synonym generation, temporal processing,
and search query reformulation to improve search recall and precision.

Features:
- Technical term synonym expansion
- Temporal reference processing ("few months ago" → date ranges)
- Query reformulation with multiple search variants
- Context-aware query enhancement
- Domain-specific terminology expansion
"""

import re
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

@dataclass
class QueryExpansion:
    """Represents an expanded query with variants and metadata."""
    original_query: str
    expanded_terms: List[str]
    synonyms: Dict[str, List[str]]
    temporal_constraints: Dict[str, Any]
    search_variants: List[str]
    confidence_score: float
    processing_metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for compatibility."""
        return {
            'original_query': self.original_query,
            'expanded_terms': self.expanded_terms,
            'synonyms': self.synonyms,
            'temporal_info': self.temporal_constraints,
            'variants': self.search_variants,
            'confidence': self.confidence_score,
            'metadata': self.processing_metadata
        }

class QueryEnhancer:
    """
    Enhanced query processing system for intelligent search expansion.
    
    Transforms user queries into comprehensive search parameters through:
    - Technical term expansion and synonym generation
    - Temporal reference processing
    - Multi-variant query reformulation
    - Context-aware enhancement
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize QueryEnhancer with domain knowledge and configurations.
        
        Args:
            config_path: Optional path to configuration file
        """
        self.logger = logging.getLogger(__name__)
        self.current_date = datetime.now()
        
        # Technical terminology mappings
        self.technical_synonyms = {
            # AI/ML Terms
            "RAG": ["Retrieval Augmented Generation", "retrieval augmented generation", "document retrieval", "vector search", "knowledge retrieval"],
            "AI": ["Artificial Intelligence", "artificial intelligence", "machine learning", "ML", "neural networks", "deep learning"],
            "ML": ["Machine Learning", "machine learning", "artificial intelligence", "AI", "data science", "predictive modeling"],
            "LLM": ["Large Language Model", "large language model", "language model", "transformer", "neural language model"],
            "NLP": ["Natural Language Processing", "natural language processing", "text processing", "language understanding"],
            "API": ["Application Programming Interface", "application programming interface", "web service", "endpoint", "REST API"],
            
            # Document Types
            "presentation": ["PowerPoint", "slides", "slide deck", "PPTX", "keynote", "deck"],
            "spreadsheet": ["Excel", "worksheet", "workbook", "XLSX", "CSV", "data sheet"],
            "document": ["Word document", "text file", "DOCX", "PDF", "report", "file"],
            "report": ["analysis", "summary", "findings", "study", "research", "documentation"],
            
            # Business Terms
            "quarterly": ["Q1", "Q2", "Q3", "Q4", "quarter", "three months", "3 months"],
            "annual": ["yearly", "year", "12 months", "full year", "per year"],
            "budget": ["financial plan", "allocation", "expenses", "costs", "spending"],
            "revenue": ["income", "sales", "earnings", "profit", "turnover"],
            "performance": ["metrics", "KPIs", "results", "outcomes", "statistics"],
            
            # Technical Documentation
            "documentation": ["docs", "manual", "guide", "specification", "readme", "instructions"],
            "tutorial": ["guide", "how-to", "walkthrough", "training", "lesson", "course"],
            "specification": ["spec", "requirements", "definition", "standard", "protocol"],
            
            # Project Management
            "project": ["initiative", "program", "work", "task", "assignment", "development"],
            "meeting": ["conference", "discussion", "session", "call", "gathering", "standup"],
            "review": ["evaluation", "assessment", "analysis", "examination", "audit"],
        }
        
        # Temporal processing patterns
        self.temporal_patterns = {
            # Relative time expressions
            r'\b(?:last|past)\s+(\d+)\s+(day|days|week|weeks|month|months|year|years)\b': self._process_past_duration,
            r'\b(\d+)\s+(day|days|week|weeks|month|months|year|years)\s+ago\b': self._process_ago_duration,
            r'\b(?:last|previous)\s+(week|month|quarter|year)\b': self._process_last_period,
            r'\b(?:this|current)\s+(week|month|quarter|year)\b': self._process_current_period,
            r'\b(?:next|upcoming)\s+(week|month|quarter|year)\b': self._process_next_period,
            
            # Specific time references
            r'\b(yesterday|today|tomorrow)\b': self._process_specific_day,
            r'\b(Q[1-4]|quarter\s+[1-4])\b': self._process_quarter,
            r'\b(\d{4})\b': self._process_year,
            
            # Seasonal references
            r'\b(spring|summer|fall|autumn|winter)\s*(\d{4})?\b': self._process_season,
        }
        
        # Query expansion rules
        self.expansion_rules = {
            # File type inference
            'presentation_indicators': ['slides', 'powerpoint', 'ppt', 'deck', 'presentation'],
            'document_indicators': ['doc', 'document', 'word', 'text', 'report'],
            'spreadsheet_indicators': ['excel', 'sheet', 'data', 'numbers', 'calculation'],
            'pdf_indicators': ['pdf', 'report', 'documentation', 'manual'],
            
            # Topic clustering
            'financial_terms': ['budget', 'revenue', 'profit', 'cost', 'expense', 'financial', 'money'],
            'technical_terms': ['code', 'development', 'programming', 'software', 'technical', 'system'],
            'business_terms': ['strategy', 'planning', 'management', 'operations', 'business'],
            'research_terms': ['analysis', 'study', 'research', 'investigation', 'findings'],
        }
        
        self.logger.info("QueryEnhancer initialized with technical synonyms and temporal processing")
    
    def expand_query(self, query: str, context: Optional[Dict[str, Any]] = None) -> QueryExpansion:
        """
        Main query expansion method that combines all enhancement techniques.
        
        Args:
            query: Original user query
            context: Optional context from conversation history
            
        Returns:
            QueryExpansion object with all enhancements
        """
        self.logger.info(f"Expanding query: '{query}'")
        
        # Extract and expand technical terms
        expanded_terms, synonyms = self.generate_synonyms(query)
        
        # Process temporal references
        temporal_constraints = self.process_temporal_references(query)
        
        # Generate search variants
        search_variants = self.reformulate_for_search(query, expanded_terms, context)
        
        # Calculate confidence score
        confidence_score = self._calculate_confidence(query, expanded_terms, temporal_constraints)
        
        # Collect processing metadata
        metadata = {
            'processing_timestamp': self.current_date.isoformat(),
            'original_terms_count': len(query.split()),
            'expanded_terms_count': len(expanded_terms),
            'synonyms_found': len(synonyms),
            'temporal_refs_found': len(temporal_constraints),
            'variants_generated': len(search_variants)
        }
        
        expansion = QueryExpansion(
            original_query=query,
            expanded_terms=expanded_terms,
            synonyms=synonyms,
            temporal_constraints=temporal_constraints,
            search_variants=search_variants,
            confidence_score=confidence_score,
            processing_metadata=metadata
        )
        
        self.logger.info(f"Query expansion complete: {len(search_variants)} variants generated")
        return expansion
    
    def generate_synonyms(self, query: str) -> Tuple[List[str], Dict[str, List[str]]]:
        """
        Generate synonyms and expanded terms for technical terminology.
        
        Args:
            query: Input query string
            
        Returns:
            Tuple of (expanded_terms_list, synonyms_dict)
        """
        query_lower = query.lower()
        expanded_terms = []
        found_synonyms = {}
        
        # Check for exact matches in technical synonyms
        for term, synonyms in self.technical_synonyms.items():
            # Case-insensitive matching
            if term.lower() in query_lower or any(term.lower() in word.lower() for word in query.split()):
                expanded_terms.extend(synonyms)
                found_synonyms[term] = synonyms
                self.logger.debug(f"Found technical term '{term}' with {len(synonyms)} synonyms")
        
        # Domain-specific expansion based on query context
        expanded_terms.extend(self._expand_by_domain(query))
        
        # Remove duplicates while preserving order
        unique_expanded = []
        seen = set()
        for term in expanded_terms:
            if term.lower() not in seen:
                unique_expanded.append(term)
                seen.add(term.lower())
        
        return unique_expanded, found_synonyms
    
    def process_temporal_references(self, query: str) -> Dict[str, Any]:
        """
        Process temporal references and convert them to specific date ranges.
        
        Args:
            query: Input query string
            
        Returns:
            Dictionary with temporal constraints and date ranges
        """
        temporal_constraints = {}
        query_lower = query.lower()
        
        # Process each temporal pattern
        for pattern, processor in self.temporal_patterns.items():
            matches = re.finditer(pattern, query_lower, re.IGNORECASE)
            for match in matches:
                try:
                    constraint = processor(match)
                    if constraint:
                        # Use match text as key to handle multiple temporal references
                        key = match.group(0)
                        temporal_constraints[key] = constraint
                        self.logger.debug(f"Processed temporal reference '{key}': {constraint}")
                except Exception as e:
                    self.logger.warning(f"Failed to process temporal pattern '{match.group(0)}': {e}")
        
        return temporal_constraints
    
    def reformulate_for_search(self, query: str, expanded_terms: List[str], context: Optional[Dict[str, Any]] = None) -> List[str]:
        """
        Create multiple search variants for improved recall.
        
        Args:
            query: Original query
            expanded_terms: List of expanded terms
            context: Optional conversation context
            
        Returns:
            List of reformulated search query variants
        """
        variants = []
        
        # 1. Original query (always include)
        variants.append(query)
        
        # 2. Query with expanded technical terms
        if expanded_terms:
            # Replace technical terms with their expansions
            expanded_query = self._substitute_technical_terms(query, expanded_terms)
            if expanded_query != query:
                variants.append(expanded_query)
        
        # 3. Keyword-focused variants
        keywords = self._extract_keywords(query)
        if len(keywords) > 1:
            # Different combinations of keywords
            variants.append(" ".join(keywords))
            if len(keywords) >= 3:
                # Most important keywords only
                variants.append(" ".join(keywords[:3]))
        
        # 4. Domain-specific variants
        domain_variants = self._generate_domain_variants(query)
        variants.extend(domain_variants)
        
        # 5. Context-aware variants (if context available)
        if context:
            context_variants = self._generate_context_variants(query, context)
            variants.extend(context_variants)
        
        # 6. Semantic variants
        semantic_variants = self._generate_semantic_variants(query)
        variants.extend(semantic_variants)
        
        # Remove duplicates and limit variants
        unique_variants = []
        seen = set()
        for variant in variants:
            if variant.lower() not in seen and len(variant.strip()) > 0:
                unique_variants.append(variant.strip())
                seen.add(variant.lower())
        
        # Limit to reasonable number of variants
        return unique_variants[:8]
    
    def _process_past_duration(self, match: re.Match) -> Dict[str, Any]:
        """Process 'last X days/weeks/months' patterns."""
        amount = int(match.group(1))
        unit = match.group(2).rstrip('s')  # Remove plural 's'
        
        if unit == 'day':
            end_date = self.current_date
            start_date = end_date - timedelta(days=amount)
        elif unit == 'week':
            end_date = self.current_date
            start_date = end_date - timedelta(weeks=amount)
        elif unit == 'month':
            end_date = self.current_date
            start_date = end_date - timedelta(days=amount * 30)  # Approximate
        elif unit == 'year':
            end_date = self.current_date
            start_date = end_date - timedelta(days=amount * 365)  # Approximate
        else:
            return {}
        
        return {
            'type': 'past_duration',
            'amount': amount,
            'unit': unit,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        }
    
    def _process_ago_duration(self, match: re.Match) -> Dict[str, Any]:
        """Process 'X days/weeks/months ago' patterns."""
        # Similar logic to past_duration but more specific
        return self._process_past_duration(match)
    
    def _process_last_period(self, match: re.Match) -> Dict[str, Any]:
        """Process 'last week/month/quarter/year' patterns."""
        period = match.group(1)
        current_date = self.current_date
        
        if period == 'week':
            # Last Monday to Sunday
            days_since_monday = current_date.weekday()
            start_date = current_date - timedelta(days=days_since_monday + 7)
            end_date = start_date + timedelta(days=6)
        elif period == 'month':
            # Last month
            if current_date.month == 1:
                start_date = datetime(current_date.year - 1, 12, 1)
                end_date = datetime(current_date.year, 1, 1) - timedelta(days=1)
            else:
                start_date = datetime(current_date.year, current_date.month - 1, 1)
                end_date = datetime(current_date.year, current_date.month, 1) - timedelta(days=1)
        elif period == 'quarter':
            # Last quarter
            current_quarter = (current_date.month - 1) // 3 + 1
            if current_quarter == 1:
                last_quarter = 4
                year = current_date.year - 1
            else:
                last_quarter = current_quarter - 1
                year = current_date.year
            
            start_month = (last_quarter - 1) * 3 + 1
            start_date = datetime(year, start_month, 1)
            end_date = datetime(year, start_month + 2, 1) + timedelta(days=31)
            end_date = end_date.replace(day=1) - timedelta(days=1)
        elif period == 'year':
            # Last year
            start_date = datetime(current_date.year - 1, 1, 1)
            end_date = datetime(current_date.year - 1, 12, 31)
        else:
            return {}
        
        return {
            'type': 'last_period',
            'period': period,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        }
    
    def _process_current_period(self, match: re.Match) -> Dict[str, Any]:
        """Process 'this week/month/quarter/year' patterns."""
        period = match.group(1)
        current_date = self.current_date
        
        if period == 'week':
            # This Monday to Sunday
            days_since_monday = current_date.weekday()
            start_date = current_date - timedelta(days=days_since_monday)
            end_date = start_date + timedelta(days=6)
        elif period == 'month':
            # This month
            start_date = datetime(current_date.year, current_date.month, 1)
            if current_date.month == 12:
                end_date = datetime(current_date.year + 1, 1, 1) - timedelta(days=1)
            else:
                end_date = datetime(current_date.year, current_date.month + 1, 1) - timedelta(days=1)
        elif period == 'quarter':
            # This quarter
            current_quarter = (current_date.month - 1) // 3 + 1
            start_month = (current_quarter - 1) * 3 + 1
            start_date = datetime(current_date.year, start_month, 1)
            end_date = datetime(current_date.year, start_month + 2, 1) + timedelta(days=31)
            end_date = end_date.replace(day=1) - timedelta(days=1)
        elif period == 'year':
            # This year
            start_date = datetime(current_date.year, 1, 1)
            end_date = datetime(current_date.year, 12, 31)
        else:
            return {}
        
        return {
            'type': 'current_period',
            'period': period,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        }
    
    def _process_next_period(self, match: re.Match) -> Dict[str, Any]:
        """Process 'next week/month/quarter/year' patterns."""
        period = match.group(1)
        # Similar to current_period but shifted forward
        # Implementation would be similar to _process_current_period but with date arithmetic
        return {'type': 'next_period', 'period': period, 'note': 'Future date processing'}
    
    def _process_specific_day(self, match: re.Match) -> Dict[str, Any]:
        """Process 'yesterday/today/tomorrow' patterns."""
        day_ref = match.group(1)
        
        if day_ref == 'yesterday':
            target_date = self.current_date - timedelta(days=1)
        elif day_ref == 'today':
            target_date = self.current_date
        elif day_ref == 'tomorrow':
            target_date = self.current_date + timedelta(days=1)
        else:
            return {}
        
        return {
            'type': 'specific_day',
            'reference': day_ref,
            'date': target_date.isoformat(),
            'date_range': target_date.strftime('%Y-%m-%d')
        }
    
    def _process_quarter(self, match: re.Match) -> Dict[str, Any]:
        """Process quarter references like 'Q1', 'quarter 2'."""
        quarter_text = match.group(1)
        
        if quarter_text.startswith('Q'):
            quarter_num = int(quarter_text[1])
        else:
            quarter_num = int(quarter_text.split()[1])
        
        # Assume current year unless specified otherwise
        year = self.current_date.year
        start_month = (quarter_num - 1) * 3 + 1
        start_date = datetime(year, start_month, 1)
        
        # End of quarter
        end_month = start_month + 2
        end_date = datetime(year, end_month, 1) + timedelta(days=31)
        end_date = end_date.replace(day=1) - timedelta(days=1)
        
        return {
            'type': 'quarter',
            'quarter': quarter_num,
            'year': year,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        }
    
    def _process_year(self, match: re.Match) -> Dict[str, Any]:
        """Process year references."""
        year = int(match.group(1))
        start_date = datetime(year, 1, 1)
        end_date = datetime(year, 12, 31)
        
        return {
            'type': 'year',
            'year': year,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        }
    
    def _process_season(self, match: re.Match) -> Dict[str, Any]:
        """Process seasonal references."""
        season = match.group(1)
        year_text = match.group(2)
        year = int(year_text) if year_text else self.current_date.year
        
        season_months = {
            'spring': [3, 4, 5],
            'summer': [6, 7, 8], 
            'fall': [9, 10, 11],
            'autumn': [9, 10, 11],
            'winter': [12, 1, 2]
        }
        
        months = season_months.get(season, [])
        if not months:
            return {}
        
        if season == 'winter':
            # Winter spans year boundary
            start_date = datetime(year - 1, 12, 1)
            end_date = datetime(year, 2, 28)  # Approximate
        else:
            start_date = datetime(year, months[0], 1)
            end_date = datetime(year, months[-1], 1) + timedelta(days=31)
            end_date = end_date.replace(day=1) - timedelta(days=1)
        
        return {
            'type': 'season',
            'season': season,
            'year': year,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        }
    
    def _expand_by_domain(self, query: str) -> List[str]:
        """Expand query based on domain-specific terminology."""
        query_lower = query.lower()
        domain_expansions = []
        
        # Check each domain for relevant terms
        for domain, terms in self.expansion_rules.items():
            if any(term in query_lower for term in terms):
                # Add domain-specific expansions
                if 'financial' in domain:
                    domain_expansions.extend(['budget analysis', 'financial report', 'cost analysis'])
                elif 'technical' in domain:
                    domain_expansions.extend(['technical documentation', 'system design', 'code review'])
                elif 'business' in domain:
                    domain_expansions.extend(['business plan', 'strategy document', 'operational plan'])
                elif 'research' in domain:
                    domain_expansions.extend(['research paper', 'study results', 'analysis report'])
        
        return domain_expansions
    
    def _substitute_technical_terms(self, query: str, expanded_terms: List[str]) -> str:
        """Substitute technical terms with their expansions in the query."""
        result = query
        
        for term, synonyms in self.technical_synonyms.items():
            if term.lower() in query.lower():
                # Replace with the first (most common) synonym
                if synonyms:
                    result = re.sub(re.escape(term), synonyms[0], result, flags=re.IGNORECASE)
        
        return result
    
    def _extract_keywords(self, query: str) -> List[str]:
        """Extract important keywords from query."""
        # Remove common stop words and extract meaningful terms
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'about', 'show', 'find', 'get', 'give', 'me'}
        words = query.lower().split()
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Prioritize longer words and technical terms
        keywords.sort(key=lambda x: (len(x), x in [term.lower() for term in self.technical_synonyms.keys()]), reverse=True)
        
        return keywords
    
    def _generate_domain_variants(self, query: str) -> List[str]:
        """Generate domain-specific query variants."""
        variants = []
        query_lower = query.lower()
        
        # File type variants
        if any(indicator in query_lower for indicator in self.expansion_rules['presentation_indicators']):
            variants.append(query + " PowerPoint PPTX slides")
        
        if any(indicator in query_lower for indicator in self.expansion_rules['document_indicators']):
            variants.append(query + " Word document DOCX text")
        
        if any(indicator in query_lower for indicator in self.expansion_rules['spreadsheet_indicators']):
            variants.append(query + " Excel XLSX spreadsheet data")
        
        return variants
    
    def _generate_context_variants(self, query: str, context: Dict[str, Any]) -> List[str]:
        """Generate variants based on conversation context."""
        variants = []
        
        # Use context to inform query expansion
        if 'recent_topics' in context:
            for topic in context['recent_topics']:
                variants.append(f"{query} {topic}")
        
        if 'preferred_file_types' in context:
            file_types = " ".join(context['preferred_file_types'])
            variants.append(f"{query} {file_types}")
        
        return variants
    
    def _generate_semantic_variants(self, query: str) -> List[str]:
        """Generate semantic variants of the query."""
        variants = []
        
        # Action word variations
        action_mappings = {
            'find': ['search for', 'locate', 'get', 'show'],
            'show': ['display', 'present', 'find', 'get'],
            'get': ['retrieve', 'find', 'obtain', 'show'],
            'search': ['find', 'look for', 'locate', 'get']
        }
        
        for original, alternatives in action_mappings.items():
            if original in query.lower():
                for alt in alternatives:
                    variant = re.sub(re.escape(original), alt, query, flags=re.IGNORECASE)
                    if variant != query:
                        variants.append(variant)
        
        return variants
    
    def _calculate_confidence(self, query: str, expanded_terms: List[str], temporal_constraints: Dict[str, Any]) -> float:
        """Calculate confidence score for the query expansion."""
        base_score = 0.5
        
        # Higher confidence for queries with technical terms
        if expanded_terms:
            base_score += 0.2
        
        # Higher confidence for queries with temporal constraints
        if temporal_constraints:
            base_score += 0.2
        
        # Higher confidence for longer, more specific queries
        word_count = len(query.split())
        if word_count >= 5:
            base_score += 0.1
        
        return min(base_score, 1.0)
    
    def get_enhancement_summary(self, expansion: QueryExpansion) -> Dict[str, Any]:
        """Get a summary of query enhancements for debugging/analysis."""
        return {
            'original_query': expansion.original_query,
            'enhancements': {
                'synonyms_found': len(expansion.synonyms),
                'terms_expanded': len(expansion.expanded_terms),
                'temporal_constraints': len(expansion.temporal_constraints),
                'search_variants': len(expansion.search_variants),
                'confidence': expansion.confidence_score
            },
            'processing_metadata': expansion.processing_metadata
        }