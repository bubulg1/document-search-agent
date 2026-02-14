"""Ollama client for local LLM integration."""

import ollama
import json
import logging
from typing import Optional, Dict, Any, List
import time
import asyncio
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from .prompt_templates import (
    RELEVANCE_ANALYSIS_PROMPT,
    DOCUMENT_SUMMARY_PROMPT,
    KEYWORD_EXTRACTION_PROMPT
)


class OllamaClient:
    """Primary interface for communicating with local Ollama instance."""
    
    def __init__(self, 
                 base_url: str = "http://localhost:11434",
                 model: str = "llama3.2",
                 timeout: int = 30):
        """
        Initialize Ollama client
        
        Args:
            base_url: Ollama server URL
            model: Model name to use
            timeout: Request timeout in seconds
        """
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
        
        # Initialize client and thread pool for async execution
        try:
            self.client = ollama.Client(host=base_url)
            self.executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="ollama")
            self.logger.info(f"Ollama client initialized with model: {model}")
        except Exception as e:
            self.logger.error(f"Failed to initialize Ollama client: {e}")
            self.client = None
            self.executor = None
    
    async def is_available(self) -> bool:
        """Check if Ollama server is running and model is available."""
        try:
            if not self.client or not self.executor:
                return False
                
            # Check if server is running (async)
            start_time = time.time()
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(self.executor, self.client.list)
            server_check_time = time.time() - start_time
            
            self.logger.debug(f"Ollama server responded in {server_check_time:.3f}s")
            
            # Handle both dict and object response formats
            if isinstance(response, dict):
                models_data = response.get('models', [])
            else:
                models_data = getattr(response, 'models', [])
            
            # Check if our specific model is available
            available_models = []
            for model in models_data:
                if isinstance(model, dict):
                    model_name = model.get('model', model.get('name', ''))
                else:
                    model_name = getattr(model, 'model', getattr(model, 'name', ''))
                if model_name:
                    available_models.append(model_name)
            
            model_available = any(self.model in model_name for model_name in available_models)
            
            if model_available:
                self.logger.info(f"Model {self.model} is available")
                return True
            else:
                self.logger.warning(f"Model {self.model} not found. Available models: {available_models}")
                return False
                
        except Exception as e:
            self.logger.error(f"Ollama availability check failed: {e}")
            return False
    
    async def _get_available_models(self) -> list:
        """Get list of available models."""
        try:
            if not self.client or not self.executor:
                return []
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(self.executor, self.client.list)
            return [model.model for model in response.models]
        except Exception as e:
            self.logger.error(f"Failed to get available models: {e}")
            return []
    
    async def generate_response(self, prompt: str, temperature: float = 0.3, max_tokens: int = 1000, system_prompt: str = None) -> Dict[str, Any]:
        """
        Generate response from LLM with structured return format.
        
        Args:
            prompt: The user prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            system_prompt: Optional system prompt
            
        Returns:
            Dict with 'success', 'content', and optional 'error' keys
        """
        try:
            response = await self._make_request(prompt, system_prompt)
            if response:
                return {
                    "success": True,
                    "content": response
                }
            else:
                return {
                    "success": False,
                    "error": "LLM request failed"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _make_request(self, prompt: str, system_prompt: str = None) -> Optional[str]:
        """
        Make a request to Ollama with error handling and timeout.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            
        Returns:
            Response text or None if failed
        """
        try:
            if not self.client or not self.executor:
                return None
                
            start_time = time.time()
            
            # Prepare messages
            messages = []
            if system_prompt:
                messages.append({
                    'role': 'system',
                    'content': system_prompt
                })
            messages.append({
                'role': 'user', 
                'content': prompt
            })
            
            # Make the request asynchronously using thread pool
            def make_sync_request():
                return self.client.chat(
                    model=self.model,
                    messages=messages,
                    options={
                        'temperature': 0.3,
                        'top_p': 0.9,
                        'num_predict': 1000,
                    }
                )
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(self.executor, make_sync_request)
            
            request_time = time.time() - start_time
            response_text = response['message']['content']
            
            self.logger.debug(f"LLM request completed in {request_time:.3f}s")
            self.logger.debug(f"Response length: {len(response_text)} characters")
            
            return response_text
            
        except Exception as e:
            self.logger.error(f"Ollama request failed: {e}")
            return None
    
    async def analyze_relevance(self, 
                              query: str, 
                              document_text: str,
                              document_path: str = "") -> Dict[str, Any]:
        """
        Analyze document relevance to search query
        
        Args:
            query: User search query
            document_text: Extracted document text
            document_path: Path to document (for context)
            
        Returns:
            {
                'relevance_score': float (0-100),
                'confidence': float (0-1),
                'key_matches': List[str],
                'summary': str,
                'reasoning': str,
                'processing_time': float,
                'success': bool
            }
        """
        start_time = time.time()
        
        # Check cache first (if available through settings)
        try:
            from config.settings import settings
            if hasattr(settings.cache, 'enable_cache') and settings.cache.enable_cache:
                from .cache import LLMCache
                if not hasattr(self, '_cache'):
                    self._cache = LLMCache(
                        cache_dir=settings.cache.cache_dir,
                        max_age_days=getattr(settings.cache, 'cache_ttl_hours', 24) // 24 or 1
                    )
                
                cached_result = self._cache.get(query, document_text, 'relevance')
                if cached_result and 'result' in cached_result:
                    cached_result['result']['processing_time'] = time.time() - start_time
                    cached_result['result']['cached'] = True
                    self.logger.debug("Using cached relevance analysis")
                    return cached_result['result']
        except Exception as e:
            self.logger.debug(f"Cache check failed: {e}")
        
        try:
            # Truncate document text if too long
            max_text_length = 2000
            if len(document_text) > max_text_length:
                document_text = document_text[:max_text_length] + "..."
            
            # Format prompt
            prompt = RELEVANCE_ANALYSIS_PROMPT.format(
                query=query,
                document_text=document_text,
                document_path=document_path
            )
            
            # Make request
            response = await self._make_request(prompt)
            
            if not response:
                return self._create_error_result("LLM request failed", start_time)
            
            # Try to parse JSON response with better error handling
            try:
                # First, try to find JSON in the response
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                
                if json_start == -1 or json_end == 0:
                    # No JSON found, try to extract a simple score from text
                    self.logger.warning("No JSON found in LLM response, attempting text parsing")
                    result = self._parse_text_response(response, start_time)
                else:
                    json_text = response[json_start:json_end]
                    result_data = json.loads(json_text)
                    
                    # Validate and normalize result
                    result = self._validate_relevance_result(result_data)
                    result['processing_time'] = time.time() - start_time
                    result['success'] = True
                    result['method'] = 'llm'  # Mark as LLM-parsed result
                    
                    self.logger.info(f"Relevance analysis completed: score={result['relevance_score']:.1f}")
                
                # Cache the result if cache is available
                try:
                    if hasattr(self, '_cache'):
                        self._cache.set(query, document_text, result, 'relevance')
                except Exception as cache_error:
                    self.logger.debug(f"Failed to cache result: {cache_error}")
                
                return result
                
            except (json.JSONDecodeError, ValueError) as e:
                self.logger.error(f"Failed to parse LLM response as JSON: {e}")
                self.logger.debug(f"Raw response: {response[:500]}...")
                
                # Try to extract useful information from text response
                return self._parse_text_response(response, start_time)
                
        except Exception as e:
            self.logger.error(f"Relevance analysis failed: {e}")
            return self._create_error_result(str(e), start_time)
    
    async def generate_summary(self, 
                             document_text: str, 
                             max_words: int = 100) -> str:
        """Generate concise document summary."""
        try:
            # Truncate if too long
            if len(document_text) > 3000:
                document_text = document_text[:3000] + "..."
            
            prompt = DOCUMENT_SUMMARY_PROMPT.format(
                max_words=max_words,
                document_text=document_text
            )
            
            response = await self._make_request(prompt)
            
            if response:
                # Clean up response
                summary = response.strip()
                # Remove "Summary:" prefix if present
                if summary.lower().startswith("summary:"):
                    summary = summary[8:].strip()
                
                self.logger.debug(f"Generated summary: {len(summary)} characters")
                return summary
            else:
                return "Summary generation failed"
                
        except Exception as e:
            self.logger.error(f"Summary generation failed: {e}")
            return f"Summary generation error: {str(e)}"
    
    async def extract_keywords(self, text: str) -> List[str]:
        """Extract key terms and phrases from text."""
        try:
            # Truncate if too long
            if len(text) > 2000:
                text = text[:2000] + "..."
            
            prompt = KEYWORD_EXTRACTION_PROMPT.format(text=text)
            
            response = await self._make_request(prompt)
            
            if not response:
                return []
            
            try:
                # Extract JSON array from response
                json_start = response.find('[')
                json_end = response.rfind(']') + 1
                
                if json_start == -1 or json_end == 0:
                    # Fallback: extract keywords from plain text response
                    return self._extract_keywords_from_text(response)
                
                json_text = response[json_start:json_end]
                keywords = json.loads(json_text)
                
                # Validate keywords
                if isinstance(keywords, list):
                    keywords = [str(k).strip() for k in keywords if k]
                    self.logger.debug(f"Extracted {len(keywords)} keywords")
                    return keywords[:10]  # Limit to 10 keywords
                else:
                    return []
                    
            except json.JSONDecodeError as e:
                # Fallback to text parsing
                self.logger.warning(f"JSON parsing failed for keywords, using text extraction: {e}")
                return self._extract_keywords_from_text(response)
                
        except Exception as e:
            self.logger.error(f"Keyword extraction failed: {e}")
            return []
    
    def _parse_text_response(self, response: str, start_time: float) -> Dict[str, Any]:
        """Parse a text response when JSON parsing fails."""
        try:
            # Try to extract a relevance score from the text using regex
            import re
            
            score_patterns = [
                r'relevance[:\s]*(\d+)',
                r'score[:\s]*(\d+)',
                r'rating[:\s]*(\d+)',
                r'(\d+)[/\s]*100',
                r'(\d+)%'
            ]
            
            score = 50  # Default moderate score
            for pattern in score_patterns:
                match = re.search(pattern, response, re.IGNORECASE)
                if match:
                    potential_score = int(match.group(1))
                    if 0 <= potential_score <= 100:
                        score = potential_score
                        break
            
            # Extract key phrases that might be matches
            query_words = ["rag", "retrieval", "augmented", "generation", "vector", "search", "database"]
            key_matches = []
            
            for word in query_words:
                if word.lower() in response.lower():
                    key_matches.append(word)
            
            # Create a basic result structure
            result = {
                'relevance_score': score,
                'confidence': 0.6,  # Lower confidence for text parsing
                'key_matches': key_matches[:5],  # Limit to 5 matches
                'summary': response[:100] + "..." if len(response) > 100 else response,
                'reasoning': f"Text analysis found relevance score of {score} based on keyword matching",
                'processing_time': time.time() - start_time,
                'success': True,
                'method': 'text_parsing'
            }
            
            self.logger.info(f"Text parsing completed: score={score}")
            return result
            
        except Exception as e:
            self.logger.error(f"Text parsing also failed: {e}")
            return self._create_error_result(f"Both JSON and text parsing failed: {e}", start_time)

    def _validate_relevance_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize relevance analysis result."""
        validated = {
            'relevance_score': max(0.0, min(100.0, float(result.get('relevance_score', 0)))),
            'confidence': max(0.0, min(1.0, float(result.get('confidence', 0)))),
            'key_matches': result.get('key_matches', []),
            'summary': str(result.get('summary', '')),
            'reasoning': str(result.get('reasoning', ''))
        }
        
        # Ensure key_matches is a list
        if not isinstance(validated['key_matches'], list):
            validated['key_matches'] = []
        
        return validated

    def _extract_keywords_from_text(self, text: str) -> List[str]:
        """Extract keywords from plain text response."""
        try:
            import re
            
            # Split text into words and clean them
            words = re.findall(r'\b[A-Za-z]{3,}\b', text)
            
            # Filter out common words
            stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 'boy', 'did', 'may', 'she', 'use', 'your', 'said', 'each', 'make', 'most', 'over', 'said', 'some', 'time', 'very', 'when', 'much', 'then', 'them', 'well', 'were'}
            
            # Get unique words, filter stop words, and take most common
            from collections import Counter
            word_counts = Counter([w.lower() for w in words if w.lower() not in stop_words and len(w) > 3])
            
            # Return top keywords
            keywords = [word.title() for word, count in word_counts.most_common(10)]
            return keywords
            
        except Exception as e:
            self.logger.error(f"Text keyword extraction failed: {e}")
            return ['Document', 'Content', 'Analysis']  # Basic fallback
    def _create_error_result(self, error_msg: str, start_time: float) -> Dict[str, Any]:
        """Create error result for failed analysis."""
        return {
            'relevance_score': 0.0,
            'confidence': 0.0,
            'key_matches': [],
            'summary': 'Analysis failed',
            'reasoning': f'Error: {error_msg}',
            'processing_time': time.time() - start_time,
            'success': False
        }
    
    def _extract_keywords_from_text(self, text: str) -> List[str]:
        """Fallback keyword extraction from plain text."""
        import re
        
        # Simple extraction of quoted words or important-looking terms
        keywords = []
        
        # Find quoted terms
        quoted = re.findall(r'"([^"]*)"', text)
        keywords.extend(quoted)
        
        # Find terms after common prefixes
        patterns = [
            r'keywords?:?\s*([^\n]+)',
            r'terms?:?\s*([^\n]+)',
            r'phrases?:?\s*([^\n]+)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # Split by common delimiters
                terms = re.split(r'[,;]\s*', match.strip())
                keywords.extend([t.strip().strip('"\'') for t in terms if t.strip()])
        
        # Clean and deduplicate
        keywords = list(set(k for k in keywords if k and len(k) > 2))
        return keywords[:10]
    
    def cleanup(self):
        """Cleanup resources including thread pool executor."""
        try:
            if self.executor:
                self.executor.shutdown(wait=True)
                self.logger.info("Ollama client thread pool executor shut down")
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")