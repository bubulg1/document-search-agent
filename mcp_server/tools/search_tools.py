"""Search tools for document search and analysis with LLM integration."""

import asyncio
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Any, Optional
import time

from .document_discovery import DocumentDiscoveryTool
from .text_extraction import TextExtractionTool
import sys
sys.path.append('.')
from llm_integration.ollama_client import OllamaClient
from llm_integration.cache import LLMCache
from llm_integration.fallback_search import FallbackSearcher
from config.settings import settings


class SearchTool:
    """Advanced search tool with LLM-powered relevance scoring and filtering."""
    
    def __init__(self, discovery_tool: DocumentDiscoveryTool, extraction_tool: TextExtractionTool, settings=None):
        """
        Initialize search tool with LLM integration.
        
        Args:
            discovery_tool: Tool for discovering documents
            extraction_tool: Tool for extracting text content
            settings: Configuration settings object
        """
        self.discovery_tool = discovery_tool
        self.extraction_tool = extraction_tool
        self.logger = logging.getLogger(__name__)
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Import settings if not provided
        if settings is None:
            from config.settings import settings
        
        # Initialize LLM components
        self.llm_client = OllamaClient(
            base_url=settings.llm.base_url,
            model=settings.llm.model,
            timeout=settings.llm.timeout
        )
        
        # Initialize cache if enabled
        if settings.cache.enable_cache:
            self.cache = LLMCache(
                cache_dir=settings.cache.cache_dir,
                max_age_days=settings.cache.cache_ttl_hours // 24 or 7
            )
        else:
            self.cache = None
        
        # Initialize fallback searcher
        self.fallback_searcher = FallbackSearcher()
        
        self.logger.info("SearchTool initialized with LLM integration")
    
    
    async def search_documents(
        self,
        query: str,
        directory_path: str,
        file_types: List[str] = None,
        include_subdirs: bool = True,
        max_results: int = 50,
        use_ai_ranking: bool = True
    ) -> Dict[str, Any]:
        """
        Search documents with AI-powered relevance scoring.
        
        Args:
            query: Search query string
            directory_path: Directory to search
            file_types: File extensions to include
            include_subdirs: Whether to search subdirectories recursively
            max_results: Maximum results to return
            use_ai_ranking: Use LLM for relevance scoring
            
        Returns:
            {
                'query': str,
                'total_documents_found': int,
                'total_documents_analyzed': int,
                'processing_time': float,
                'results': [
                    {
                        'file_path': str,
                        'file_name': str,
                        'file_type': str,
                        'file_size': int,
                        'modified_date': str,
                        'relevance_score': float,
                        'confidence': float,
                        'key_matches': List[str],
                        'summary': str,
                        'reasoning': str
                    }
                ],
                'llm_available': bool,
                'errors': List[str]
            }
        """
        start_time = time.time()
        results = []
        errors = []
        llm_available = False
        
        try:
            self.logger.info(f"Starting search for '{query}' in {directory_path}")
            
            # Step 1: Discover documents
            documents = await self.discovery_tool.discover_documents(
                directory_path, file_types, include_subdirs, max_depth=10
            )
            
            if not documents:
                return self._create_empty_result(query, directory_path, start_time, errors)
            
            # Step 2: Extract text from documents
            extracted_docs = []
            for doc in documents:
                try:
                    text_result = await self.extraction_tool.extract_text_content(
                        doc['file_path'], include_metadata=True
                    )
                    
                    if text_result and text_result.get('extraction_successful'):
                        extracted_docs.append({
                            **doc,
                            'text': text_result.get('text_content', ''),
                            'text_stats': text_result.get('text_stats', {}),
                            'extraction_time': text_result.get('processing_time', 0)
                        })
                except Exception as e:
                    self.logger.error(f"Text extraction failed for {doc['file_path']}: {e}")
                    errors.append(f"Text extraction failed for {doc['file_name']}: {str(e)}")
            
            self.logger.info(f"Extracted text from {len(extracted_docs)}/{len(documents)} documents")
            
            # Step 3: AI analysis if available and requested
            if use_ai_ranking:
                try:
                    llm_available = await self.llm_client.is_available()
                    
                    if llm_available:
                        self.logger.info("Using LLM-powered relevance analysis")
                        results = await self._analyze_with_llm(query, extracted_docs, max_results)
                    else:
                        self.logger.info("LLM not available, using fallback text search")
                        results = await self._analyze_with_fallback(query, extracted_docs, max_results)
                        
                except Exception as e:
                    self.logger.error(f"LLM analysis failed: {e}")
                    errors.append(f"LLM analysis failed: {str(e)}")
                    results = await self._analyze_with_fallback(query, extracted_docs, max_results)
            else:
                self.logger.info("Using fallback text search (AI ranking disabled)")
                results = await self._analyze_with_fallback(query, extracted_docs, max_results)
            
            # Step 4: Sort by relevance score and limit results
            results = sorted(results, key=lambda x: x.get('relevance_score', 0), reverse=True)
            results = results[:max_results]
            
            processing_time = time.time() - start_time
            self.logger.info(f"Search completed: {len(results)} results in {processing_time:.3f}s")
            
            return {
                'query': query,
                'directory_path': directory_path,
                'total_documents_found': len(documents),
                'total_documents_analyzed': len(extracted_docs),
                'processing_time': processing_time,
                'results': results,
                'llm_available': llm_available,
                'errors': errors
            }
            
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            errors.append(f"Search failed: {str(e)}")
            return self._create_empty_result(query, directory_path, start_time, errors)
    
    async def _analyze_with_llm(self, query: str, documents: List[Dict], max_results: int) -> List[Dict]:
        """Analyze documents using LLM with caching - fixed TaskGroup issue."""
        results = []
        
        # Process documents sequentially to avoid TaskGroup issues
        for doc in documents:
            try:
                analysis = await self._analyze_document_with_llm(query, doc)
                
                if analysis:
                    results.append(self._create_result_entry(doc, analysis))
                else:
                    # Fallback to text search for this document
                    fallback_result = self.fallback_searcher.calculate_relevance(
                        query, doc.get('text', ''), doc['file_path']
                    )
                    if fallback_result:
                        results.append(self._create_result_entry(doc, fallback_result))
                        
            except Exception as e:
                self.logger.error(f"Document analysis failed for {doc['file_name']}: {e}")
                # Fallback to text search for this document
                try:
                    fallback_result = self.fallback_searcher.calculate_relevance(
                        query, doc.get('text', ''), doc['file_path']
                    )
                    if fallback_result:
                        results.append(self._create_result_entry(doc, fallback_result))
                except Exception as fallback_error:
                    self.logger.error(f"Fallback search also failed for {doc['file_name']}: {fallback_error}")
        
        return results
    
    async def _analyze_document_with_llm(self, query: str, doc: Dict) -> Optional[Dict]:
        """Analyze single document with LLM, using cache when possible."""
        try:
            doc_text = doc.get('text', '')
            if not doc_text.strip():
                return None
            
            # Check cache first
            if self.cache:
                cached_result = self.cache.get(query, doc_text, 'relevance')
                if cached_result:
                    self.logger.debug(f"Using cached result for {doc['file_name']}")
                    return cached_result['result']
            
            # Truncate text if too long
            max_text_length = getattr(settings.search, 'max_text_length_for_llm', 3000)
            if len(doc_text) > max_text_length:
                doc_text = doc_text[:max_text_length] + "..."
            
            # Analyze with LLM
            analysis = await self.llm_client.analyze_relevance(
                query=query,
                document_text=doc_text,
                document_path=doc['file_path']
            )
            
            if analysis and analysis.get('success'):
                # Cache the result
                if self.cache:
                    self.cache.set(query, doc_text, analysis, 'relevance')
                return analysis
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"LLM analysis failed for {doc['file_path']}: {e}")
            return None
    
    async def _analyze_with_fallback(self, query: str, documents: List[Dict], max_results: int) -> List[Dict]:
        """Analyze documents using fallback text search."""
        results = []
        
        for doc in documents:
            try:
                doc_text = doc.get('text', '')
                if not doc_text.strip():
                    continue
                
                analysis = self.fallback_searcher.calculate_relevance(
                    query, doc_text, doc['file_path']
                )
                
                if analysis:
                    results.append(self._create_result_entry(doc, analysis))
                    
            except Exception as e:
                self.logger.error(f"Fallback analysis failed for {doc['file_path']}: {e}")
        
        return results
    
    def _create_result_entry(self, doc: Dict, analysis: Dict) -> Dict:
        """Create standardized result entry."""
        return {
            'file_path': doc['file_path'],
            'file_name': doc['file_name'],
            'file_type': doc.get('file_extension', ''),
            'file_size': doc.get('file_size', 0),
            'modified_date': doc.get('modified_date', ''),
            'relevance_score': analysis.get('relevance_score', 0.0),
            'confidence': analysis.get('confidence', 0.0),
            'key_matches': analysis.get('key_matches', []),
            'summary': analysis.get('summary', ''),
            'reasoning': analysis.get('reasoning', ''),
            'analysis_method': analysis.get('method', 'llm'),
            'text_length': len(doc.get('text', '')),
            'extraction_time': doc.get('extraction_time', 0)
        }
    
    def _create_empty_result(self, query: str, directory_path: str, start_time: float, errors: List[str]) -> Dict:
        """Create empty result structure."""
        return {
            'query': query,
            'directory_path': directory_path,
            'total_documents_found': 0,
            'total_documents_analyzed': 0,
            'processing_time': time.time() - start_time,
            'results': [],
            'llm_available': False,
            'errors': errors
        }
    
    async def analyze_document_relevance(self, query: str, file_path: str) -> Dict[str, Any]:
        """Analyze single document relevance to query using LLM."""
        try:
            # Extract text from document
            text_result = await self.extraction_tool.extract_text_content(
                file_path, include_metadata=True
            )
            
            if not text_result.get('extraction_successful'):
                return {
                    'success': False,
                    'error': 'Text extraction failed',
                    'file_path': file_path
                }
            
            doc_text = text_result.get('text_content', '')
            if not doc_text.strip():
                return {
                    'success': False,
                    'error': 'No text content found',
                    'file_path': file_path
                }
            
            # Check if LLM is available
            if await self.llm_client.is_available():
                # Use LLM analysis
                analysis = await self.llm_client.analyze_relevance(
                    query=query,
                    document_text=doc_text,
                    document_path=file_path
                )
                analysis['method'] = 'llm'
            else:
                # Use fallback search
                analysis = self.fallback_searcher.calculate_relevance(
                    query, doc_text, file_path
                )
                analysis['method'] = 'text_search'
                analysis['success'] = True
            
            analysis['file_path'] = file_path
            analysis['extraction_time'] = text_result.get('processing_time', 0)
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Document relevance analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'file_path': file_path
            }
    
    async def generate_document_summary(self, file_path: str, max_words: int = 100) -> Dict[str, Any]:
        """Generate AI summary of document."""
        try:
            # Extract text from document
            text_result = await self.extraction_tool.extract_text_content(
                file_path, include_metadata=True
            )
            
            if not text_result.get('extraction_successful'):
                return {
                    'success': False,
                    'error': 'Text extraction failed',
                    'file_path': file_path
                }
            
            doc_text = text_result.get('text_content', '')
            if not doc_text.strip():
                return {
                    'success': False,
                    'error': 'No text content found',
                    'file_path': file_path
                }
            
            # Check cache first
            if self.cache:
                cache_key = f"summary_{max_words}"
                cached_result = self.cache.get(cache_key, doc_text, 'summary')
                if cached_result:
                    result = cached_result['result']
                    result['file_path'] = file_path
                    result['cached'] = True
                    return result
            
            # Generate summary
            if await self.llm_client.is_available():
                summary = await self.llm_client.generate_summary(doc_text, max_words)
                method = 'llm'
            else:
                # Fallback to simple summary
                summary = self.fallback_searcher._generate_simple_summary(doc_text, max_words * 7)  # Rough word to char conversion
                method = 'text_truncation'
            
            result = {
                'success': True,
                'summary': summary,
                'method': method,
                'file_path': file_path,
                'max_words': max_words,
                'text_length': len(doc_text),
                'extraction_time': text_result.get('processing_time', 0),
                'cached': False
            }
            
            # Cache the result
            if self.cache:
                cache_key = f"summary_{max_words}"
                self.cache.set(cache_key, doc_text, result, 'summary')
            
            return result
            
        except Exception as e:
            self.logger.error(f"Document summary generation failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'file_path': file_path
            }
    
    async def extract_document_keywords(self, file_path: str) -> Dict[str, Any]:
        """Extract keywords from document using LLM."""
        try:
            # Extract text from document
            text_result = await self.extraction_tool.extract_text_content(
                file_path, include_metadata=True
            )
            
            if not text_result.get('extraction_successful'):
                return {
                    'success': False,
                    'error': 'Text extraction failed',
                    'file_path': file_path
                }
            
            doc_text = text_result.get('text_content', '')
            if not doc_text.strip():
                return {
                    'success': False,
                    'error': 'No text content found',
                    'file_path': file_path
                }
            
            # Check cache first
            if self.cache:
                cached_result = self.cache.get("keywords", doc_text, 'keywords')
                if cached_result:
                    result = cached_result['result']
                    result['file_path'] = file_path
                    result['cached'] = True
                    return result
            
            # Extract keywords
            if await self.llm_client.is_available():
                keywords = await self.llm_client.extract_keywords(doc_text)
                method = 'llm'
            else:
                # Fallback to simple keyword extraction
                keywords = self.fallback_searcher._extract_keywords(doc_text)
                method = 'text_analysis'
            
            result = {
                'success': True,
                'keywords': keywords,
                'keyword_count': len(keywords),
                'method': method,
                'file_path': file_path,
                'text_length': len(doc_text),
                'extraction_time': text_result.get('processing_time', 0),
                'cached': False
            }
            
            # Cache the result
            if self.cache:
                self.cache.set("keywords", doc_text, result, 'keywords')
            
            return result
            
        except Exception as e:
            self.logger.error(f"Keyword extraction failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'file_path': file_path
            }