"""Query Intent Understanding Engine for Phase 5."""

import json
import logging
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date, timedelta
import asyncio

from .ollama_client import OllamaClient
from .query_types import (
    QueryIntent, IntentType, DocumentType, TimeConstraint, 
    SearchConstraints, ExtractedEntity
)
from .prompt_templates import (
    QUERY_INTENT_ANALYSIS_PROMPT,
    ENTITY_EXTRACTION_PROMPT, 
    QUERY_EXPANSION_PROMPT
)


class QueryIntentParser:
    """
    Advanced natural language query parser for document search.
    
    Transforms natural language queries into structured search intents
    using LLM analysis combined with pattern matching.
    """
    
    def __init__(self, ollama_client: Optional[OllamaClient] = None):
        """Initialize the query intent parser."""
        self.ollama_client = ollama_client or OllamaClient()
        self.logger = logging.getLogger(__name__)
        
        # Pattern matchers for common query types
        self._init_patterns()
        
        self.logger.info("QueryIntentParser initialized")
    
    def _init_patterns(self):
        """Initialize regex patterns for entity extraction."""
        # Time constraint patterns - IMPROVED with better priority ordering
        self.time_patterns = {
            TimeConstraint.TODAY: [r'\btoday\b', r'\bthis day\b'],
            TimeConstraint.YESTERDAY: [r'\byesterday\b'],
            TimeConstraint.LAST_WEEK: [r'\blast week\b', r'\bpast week\b', r'\bthis week\b'],
            TimeConstraint.LAST_MONTH: [r'\blast month\b', r'\bpast month\b', r'\bthis month\b'],
            TimeConstraint.LAST_QUARTER: [r'\blast quarter\b', r'\bpast quarter\b', r'\bQ[1-4]\b', r'\bwithin.*quarter\b'],
            TimeConstraint.LAST_YEAR: [
                r'\blast year\b', r'\bpast year\b', r'\bthis year\b',
                r'\bfrom last year\b', r'\bfiles from last year\b'
            ],
            TimeConstraint.FEW_MONTHS_AGO: [
                r'\bfew months ago\b', r'\ba few months ago\b', r'\bseveral months ago\b',
                r'\bcouple.*months.*ago\b', r'\bmonths back\b', r'\bfew months back\b',
                r'\bseveral months back\b', r'\bbetween.*and.*\d{4}\b'
            ],
            TimeConstraint.RECENTLY: [
                r'\brecently\b', r'\blately\b', r'\bnot long ago\b', r'\brecent\b',
                r'\bin recent\b', r'\blatestly\b', r'\bfew weeks ago\b', r'\blast.*days\b',
                r'\bwithin.*last.*quarter\b', r'\bpast.*months\b'
            ]
        }
        
        # Document type patterns
        self.doctype_patterns = {
            DocumentType.POWERPOINT: [r'\bpresentation\b', r'\bppt\b', r'\bpptx\b', r'\bpowerpoint\b', r'\bslides\b', r'\bdeck\b'],
            DocumentType.WORD: [r'\bdocument\b', r'\bdoc\b', r'\bdocx\b', r'\bword\b'],
            DocumentType.PDF: [r'\bpdf\b'],
            DocumentType.TEXT: [r'\btext file\b', r'\btxt\b', r'\btext document\b'],
            DocumentType.SPREADSHEET: [r'\bspreadsheet\b', r'\bexcel\b', r'\bxlsx\b']
        }
        
        # Intent classification patterns - IMPROVED for better accuracy
        # Intent classification patterns - IMPROVED for better accuracy with priority patterns first
        self.intent_patterns = {
            # HIGH PRIORITY PATTERNS - specific overrides
            IntentType.FOLLOW_UP: [
                r'\bfind similar documents\b', r'\bsimilar documents\b', r'\bfind similar\b',
                r'\bshow me more\b', r'\bmore\b', r'\bwhat else\b', r'\badditional\b', 
                r'\bother\b', r'\bcontinue\b', r'\bnext\b', r'\bmore like\b', r'\bsimilar to\b',
                r'\bmore of these\b', r'\bmore results\b', r'\bmore.*like.*that\b', r'\bwhat about.*next\b'
            ],
            IntentType.EXPORT: [
                r'\bgenerate summary document\b', r'\bsummary document\b',
                r'\bexport\b', r'\bsave\b', r'\bdownload\b', r'\bcreate report\b',
                r'\bgenerate\b', r'\boutput\b', r'\bexport to pdf\b', r'\bsave results\b',
                r'\bcreate.*report\b', r'\bgenerate.*document\b', r'\bexport.*results\b',
                r'\bsave these\b', r'\bdownload.*results\b', r'\bcreate.*from.*findings\b',
                r'\bgenerate summary\b', r'\bgenerate.*summary\b'
            ],
            IntentType.HELP: [
                r'\bhow does this search work\b', r'\btell me about this document\b', 
                r'\bwhat file types can you search\b',
                r'\bhelp\b', r'\bhow does\b', r'\bwhat can\b', r'\bassist\b', r'\bguide\b', 
                r'\bsupport\b', r'\bhow do\b', r'\bwhat is\b', r'\bhow to\b',
                r'\bwhat.*types.*can\b', r'\bwhat.*can.*you\b',
                r'\bhow does.*work\b', r'\bwhat are.*capabilities\b', 
                r'\bwhat file types\b', r'\btell me about.*document\b'
            ],
            IntentType.SEARCH: [
                r'\bfind\b', r'\bsearch\b', r'\blook for\b', r'\bshow me\b', r'\bget\b', 
                r'\bneed\b', r'\bwant\b', r'\blocate\b', r'\bretrieve\b', r'\bdiscover\b',
                r'\bdisplay\b', r'\bwhere are\b'
            ],
            IntentType.CLARIFY: [
                r'\bcan you be more specific\b', r'\bwhat do you mean\b', r'\bwhat\?\s*$',
                r'\bclarify\b', r'\bexplain\b', r'\bspecific\b', r'\bdon\'t understand\b',
                r'\bcould you explain\b', r'\bwhat are my options\b', r'\bwhat did you find\b',
                r'\bwhat did you\b', r'\bwhat are you\b', r'\bwhat have you\b'
            ],
            IntentType.COMPARE: [
                r'\bcompare\b', r'\bdifference\b', r'\bcontrast\b', 
                r'\bversus\b', r'\bwhich\b', r'\bbetter\b', r'\bsimilarities\b',
                r'\bcompare.*documents\b', r'\bwhat.*difference\b', r'\bwhich.*more\b'
            ],
            IntentType.OPEN_DOCUMENT: [r'\bopen\b', r'\blaunch\b', r'\bstart\b'],
            IntentType.SUMMARIZE: [r'\bsummarize\b', r'\bsummary\b']
        }
    
    async def parse_query(self, user_input: str) -> QueryIntent:
        """
        Parse natural language query into structured QueryIntent.
        
        Args:
            user_input: Raw user query string
            
        Returns:
            QueryIntent: Structured representation of user's intent
        """
        try:
            self.logger.info(f"Parsing query: {user_input}")
            
            # Initialize basic intent structure
            intent = QueryIntent(
                original_query=user_input,
                intent_type=IntentType.SEARCH,  # Default
                confidence=0.5
            )
            
            # Step 1: Basic pattern matching for quick wins
            await self._apply_pattern_matching(intent)
            
            # Step 2: LLM-based intent analysis (if available)
            if self.ollama_client and await self.ollama_client.is_available():
                await self._llm_intent_analysis(intent)
                await self._llm_entity_extraction(intent)
                await self._llm_query_expansion(intent)
            else:
                self.logger.warning("LLM not available, using pattern matching only")
                await self._fallback_analysis(intent)
            
            # Step 3: Post-processing and validation
            await self._validate_and_refine_intent(intent)
            
            self.logger.info(f"Query parsed successfully: {intent.intent_type.value} with {intent.confidence:.2f} confidence")
            return intent
            
        except Exception as e:
            self.logger.error(f"Error parsing query '{user_input}': {e}")
            # Return basic fallback intent
            return QueryIntent(
                original_query=user_input,
                intent_type=IntentType.SEARCH,
                confidence=0.3,
                processing_notes=[f"Parsing error: {str(e)}"]
            )
    
    async def _apply_pattern_matching(self, intent: QueryIntent):
        """Apply regex pattern matching for basic entity extraction."""
        query_lower = intent.original_query.lower()
        
        # Extract time constraints with priority ordering
        time_priority_order = [
            TimeConstraint.YESTERDAY,
            TimeConstraint.TODAY, 
            TimeConstraint.LAST_WEEK,
            TimeConstraint.LAST_MONTH,
            TimeConstraint.LAST_QUARTER,
            TimeConstraint.LAST_YEAR,  # Process LAST_YEAR before FEW_MONTHS_AGO
            TimeConstraint.FEW_MONTHS_AGO,
            TimeConstraint.RECENTLY
        ]
        
        # Apply temporal pattern matching with better ordering
        for time_type in time_priority_order:
            patterns = self.time_patterns.get(time_type, [])
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    intent.constraints.time_constraint = time_type
                    entity = ExtractedEntity(
                        value=time_type.value,
                        type="time_constraint", 
                        confidence=0.9,  # Higher confidence for pattern matches
                        source_text=re.search(pattern, query_lower).group()
                    )
                    intent.entities.append(entity)
                    break
            if intent.constraints.time_constraint == time_type:
                break  # Stop at first match to respect priority
        
        # Extract document types
        detected_types = []
        for doc_type, patterns in self.doctype_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, query_lower)
                if match:
                    detected_types.append(doc_type)
                    entity = ExtractedEntity(
                        value=doc_type.value,
                        type="document_type",
                        confidence=0.7,
                        source_text=match.group()
                    )
                    intent.entities.append(entity)
                    break
        
        intent.constraints.file_types = detected_types
        
        # Extract intent classification with SIMPLE first-match-wins priority
        matched_intent = None
        matched_confidence = 0.5
        
        # Define priority order - most specific patterns first
        priority_order = [
            IntentType.FOLLOW_UP,    # "Find similar documents" should match first
            IntentType.EXPORT,       # "Generate summary document" should match first  
            IntentType.HELP,         # "How does this search work?" should match first
            IntentType.COMPARE,      # Compare patterns
            IntentType.CLARIFY,      # Clarification patterns
            IntentType.SEARCH,       # General search patterns (last to avoid overriding)
            IntentType.OPEN_DOCUMENT,
            IntentType.SUMMARIZE
        ]
        
        # Check each intent type in priority order - first match wins
        for intent_type in priority_order:
            if intent_type not in self.intent_patterns:
                continue
                
            patterns = self.intent_patterns[intent_type]
            
            for pattern in patterns:
                match = re.search(pattern, query_lower, re.IGNORECASE)
                if match:
                    # Found a match - use this intent type
                    matched_intent = intent_type
                    
                    # Calculate confidence based on pattern specificity
                    pattern_specificity = len(pattern) / 20.0  # Longer patterns = higher confidence
                    match_coverage = len(match.group()) / len(query_lower)  # How much of query matched
                    matched_confidence = min(0.95, 0.7 + pattern_specificity + match_coverage)
                    
                    intent.processing_notes.append(f"Priority match: {intent_type.value} (pattern: {pattern})")
                    break
            
            if matched_intent:
                break  # Found a match, stop looking
        
        # Apply the matched intent if found
        if matched_intent:
            intent.intent_type = matched_intent
            intent.confidence = max(intent.confidence, matched_confidence)
    
    async def _llm_intent_analysis(self, intent: QueryIntent):
        """Use LLM for comprehensive intent analysis."""
        try:
            prompt = QUERY_INTENT_ANALYSIS_PROMPT.format(query=intent.original_query)
            
            response = await self.ollama_client.generate_response(
                prompt, 
                temperature=0.1,  # Low temperature for consistent analysis
                max_tokens=2000
            )
            
            if response.get("success", False):
                analysis = self._parse_json_response(response["content"])
                if analysis:
                    await self._apply_llm_analysis(intent, analysis)
            else:
                intent.processing_notes.append(f"LLM analysis failed: {response.get('error', 'Unknown error')}")
                
        except Exception as e:
            self.logger.error(f"LLM intent analysis error: {e}")
            intent.processing_notes.append(f"LLM analysis error: {str(e)}")
    
    async def _llm_entity_extraction(self, intent: QueryIntent):
        """Use LLM for detailed entity extraction."""
        try:
            prompt = ENTITY_EXTRACTION_PROMPT.format(query=intent.original_query)
            
            response = await self.ollama_client.generate_response(
                prompt,
                temperature=0.1,
                max_tokens=1500
            )
            
            if response.get("success", False):
                extraction = self._parse_json_response(response["content"])
                if extraction and "entities" in extraction:
                    for entity_data in extraction["entities"]:
                        entity = ExtractedEntity(
                            value=entity_data.get("value", ""),
                            type=entity_data.get("type", "unknown"),
                            confidence=entity_data.get("confidence", 0.5),
                            source_text=entity_data.get("source_text", "")
                        )
                        intent.entities.append(entity)
            
        except Exception as e:
            self.logger.error(f"LLM entity extraction error: {e}")
            intent.processing_notes.append(f"Entity extraction error: {str(e)}")
    
    async def _llm_query_expansion(self, intent: QueryIntent):
        """Use LLM for query expansion with synonyms and related terms."""
        try:
            prompt = QUERY_EXPANSION_PROMPT.format(
                query=intent.original_query,
                topics=", ".join(intent.main_topics) if intent.main_topics else "general"
            )
            
            response = await self.ollama_client.generate_response(
                prompt,
                temperature=0.3,  # Slightly higher for creative synonym generation
                max_tokens=1000
            )
            
            if response.get("success", False):
                expansion = self._parse_json_response(response["content"])
                if expansion:
                    # Safely extend with lists only
                    def safe_extend(target_list, source_data, key):
                        """Safely extend a list with data from expansion response."""
                        if key in source_data:
                            data = source_data[key]
                            if isinstance(data, list):
                                # Filter to ensure all items are strings
                                string_items = [str(item) for item in data if isinstance(item, (str, int, float))]
                                target_list.extend(string_items)
                            elif isinstance(data, dict):
                                # If it's a dict, extract values
                                for value in data.values():
                                    if isinstance(value, list):
                                        string_items = [str(item) for item in value if isinstance(item, (str, int, float))]
                                        target_list.extend(string_items)
                    
                    # Apply safe extension for all expansion fields
                    safe_extend(intent.expanded_keywords, expansion, "expanded_keywords")
                    safe_extend(intent.semantic_concepts, expansion, "related_concepts")
                    safe_extend(intent.expanded_keywords, expansion, "synonyms")
                    safe_extend(intent.expanded_keywords, expansion, "technical_variations")
                    safe_extend(intent.expanded_keywords, expansion, "acronym_expansions")
                    
                    # Remove duplicates
                    intent.expanded_keywords = list(set(intent.expanded_keywords))
                    intent.semantic_concepts = list(set(intent.semantic_concepts))
            
        except Exception as e:
            self.logger.error(f"LLM query expansion error: {e}")
            intent.processing_notes.append(f"Query expansion error: {str(e)}")
    
    async def _apply_llm_analysis(self, intent: QueryIntent, analysis: Dict[str, Any]):
        """Apply LLM analysis results to intent object."""
        try:
            # ONLY update intent type if pattern matching didn't find a confident match
            # Pattern matching has higher priority for accuracy
            if "intent_type" in analysis and intent.confidence < 0.8:
                try:
                    llm_intent_type = IntentType(analysis["intent_type"])
                    # Only use LLM result if confidence is low from patterns
                    intent.intent_type = llm_intent_type
                    intent.processing_notes.append(f"LLM override: {llm_intent_type.value} (low pattern confidence)")
                except ValueError:
                    intent.processing_notes.append(f"Unknown intent type: {analysis['intent_type']}")
            elif "intent_type" in analysis:
                intent.processing_notes.append(f"Pattern match priority: kept {intent.intent_type.value} over LLM {analysis['intent_type']}")
            
            # Update confidence
            if "confidence" in analysis and isinstance(analysis["confidence"], (int, float)):
                intent.confidence = max(intent.confidence, float(analysis["confidence"]))
            
            # Update topics and keywords
            intent.main_topics.extend(analysis.get("main_topics", []))
            intent.keywords.extend(analysis.get("keywords", []))
            intent.semantic_concepts.extend(analysis.get("semantic_concepts", []))
            intent.expanded_keywords.extend(analysis.get("expanded_keywords", []))
            
            # Update document types
            for doc_type_str in analysis.get("document_types", []):
                try:
                    doc_type = self._map_document_type(doc_type_str)
                    if doc_type and doc_type not in intent.constraints.file_types:
                        intent.constraints.file_types.append(doc_type)
                except Exception as e:
                    intent.processing_notes.append(f"Invalid document type: {doc_type_str}")
            
            # Update time constraints - ONLY if pattern matching didn't find a confident match
            if "time_constraint" in analysis and analysis["time_constraint"]:
                try:
                    llm_time_constraint = TimeConstraint(analysis["time_constraint"])
                    # Check if we already have a pattern-matched time constraint
                    if intent.constraints.time_constraint is None:
                        # No pattern match, use LLM result
                        intent.constraints.time_constraint = llm_time_constraint
                        intent.processing_notes.append(f"LLM time constraint: {llm_time_constraint.value} (no pattern match)")
                    else:
                        # Pattern matching found a time constraint, keep it
                        intent.processing_notes.append(f"Pattern time constraint priority: kept {intent.constraints.time_constraint.value} over LLM {llm_time_constraint.value}")
                except ValueError:
                    intent.processing_notes.append(f"Invalid time constraint: {analysis['time_constraint']}")
            
            # Update ambiguities and questions
            intent.ambiguities.extend(analysis.get("ambiguities", []))
            intent.clarifying_questions.extend(analysis.get("clarifying_questions", []))
            intent.processing_notes.extend(analysis.get("processing_notes", []))
            
            # Remove duplicates
            intent.main_topics = list(set(intent.main_topics))
            intent.keywords = list(set(intent.keywords))
            intent.semantic_concepts = list(set(intent.semantic_concepts))
            intent.expanded_keywords = list(set(intent.expanded_keywords))
            
        except Exception as e:
            self.logger.error(f"Error applying LLM analysis: {e}")
            intent.processing_notes.append(f"Analysis application error: {str(e)}")
    
    async def _fallback_analysis(self, intent: QueryIntent):
        """Fallback analysis when LLM is not available."""
        query_lower = intent.original_query.lower()
        
        # Extract basic keywords
        # Remove common stop words and extract meaningful terms
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between', 'among', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'her', 'its', 'our', 'their', 'this', 'that', 'these', 'those'}
        
        words = re.findall(r'\b\w+\b', query_lower)
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        intent.keywords = keywords[:10]  # Limit to top 10 keywords
        intent.main_topics = keywords[:3]  # Top 3 as main topics
        
        intent.processing_notes.append("Used fallback pattern matching analysis")
    
    async def _validate_and_refine_intent(self, intent: QueryIntent):
        """Post-process and validate the parsed intent."""
        # Ensure minimum confidence
        if intent.confidence < 0.3:
            intent.confidence = 0.3
        
        # Cap confidence at reasonable maximum
        if intent.confidence > 0.95:
            intent.confidence = 0.95
        
        # If no specific document types found, add 'any' type
        if not intent.constraints.file_types:
            intent.constraints.file_types.append(DocumentType.ANY)
        
        # Generate clarifying questions if query is ambiguous
        if intent.confidence < 0.6 or intent.ambiguities:
            await self._generate_clarifying_questions(intent)
        
        # Limit list sizes for performance
        intent.keywords = intent.keywords[:15]
        intent.expanded_keywords = intent.expanded_keywords[:20]
        intent.semantic_concepts = intent.semantic_concepts[:10]
    
    async def _generate_clarifying_questions(self, intent: QueryIntent):
        """Generate clarifying questions for ambiguous queries."""
        questions = []
        
        # If no clear document type
        if len(intent.constraints.file_types) == 0 or DocumentType.ANY in intent.constraints.file_types:
            questions.append("What type of documents are you looking for? (presentations, documents, PDFs, etc.)")
        
        # If no clear time constraint
        if not intent.constraints.time_constraint:
            questions.append("What time period should I search in? (recent documents, last month, specific date, etc.)")
        
        # If very low confidence
        if intent.confidence < 0.5:
            questions.append("Could you provide more details about what you're looking for?")
        
        # If topic is unclear
        if not intent.main_topics:
            questions.append("What is the main topic or subject you're searching for?")
        
        intent.clarifying_questions.extend(questions)
    
    def _map_document_type(self, type_str: str) -> Optional[DocumentType]:
        """Map string to DocumentType enum."""
        mapping = {
            'pptx': DocumentType.POWERPOINT,
            'powerpoint': DocumentType.POWERPOINT,
            'presentation': DocumentType.POWERPOINT,
            'ppt': DocumentType.POWERPOINT,
            'slides': DocumentType.POWERPOINT,
            'docx': DocumentType.WORD,
            'word': DocumentType.WORD,
            'document': DocumentType.WORD,
            'doc': DocumentType.WORD,
            'pdf': DocumentType.PDF,
            'txt': DocumentType.TEXT,
            'text': DocumentType.TEXT,
            'xlsx': DocumentType.SPREADSHEET,
            'excel': DocumentType.SPREADSHEET,
            'spreadsheet': DocumentType.SPREADSHEET,
            'any': DocumentType.ANY
        }
        return mapping.get(type_str.lower())
    
    def _parse_json_response(self, response_text: str) -> Optional[Dict[str, Any]]:
        """Parse JSON response from LLM, handling common formatting issues."""
        try:
            # Try direct parsing first
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass
        
        # Try to extract JSON from markdown code blocks
        json_patterns = [
            r'```json\s*(.*?)\s*```',  # ```json ... ```
            r'```\s*({.*?})\s*```',    # ``` {...} ```
            r'```\s*([\s\S]*?)\s*```', # ``` any content ```
            r'{[\s\S]*?}',             # Any {...} pattern
        ]
        
        for pattern in json_patterns:
            matches = re.finditer(pattern, response_text, re.DOTALL)
            for match in matches:
                json_candidate = match.group(1) if match.lastindex and match.lastindex >= 1 else match.group(0)
                
                # Clean up the JSON candidate
                json_candidate = json_candidate.strip()
                
                # Remove any leading/trailing explanatory text
                lines = json_candidate.split('\n')
                json_lines = []
                in_json = False
                
                for line in lines:
                    line = line.strip()
                    if line.startswith('{') or in_json:
                        in_json = True
                        json_lines.append(line)
                        if line.endswith('}') and line.count('}') >= json_candidate.count('{'):
                            break
                
                if json_lines:
                    json_candidate = '\n'.join(json_lines)
                
                try:
                    parsed = json.loads(json_candidate)
                    self.logger.debug(f"Successfully parsed JSON: {json_candidate[:100]}...")
                    return parsed
                except json.JSONDecodeError as e:
                    self.logger.debug(f"Failed to parse JSON candidate: {e}")
                    continue
        
        # If all else fails, try to extract key-value pairs manually
        try:
            # Look for intent_type specifically for intent classification
            intent_match = re.search(r'"intent_type":\s*"([^"]+)"', response_text)
            confidence_match = re.search(r'"confidence":\s*([\d.]+)', response_text)
            
            if intent_match:
                result = {"intent_type": intent_match.group(1)}
                if confidence_match:
                    result["confidence"] = float(confidence_match.group(1))
                
                # Try to extract other common fields
                for field in ["main_topics", "keywords", "document_types", "time_constraint"]:
                    field_match = re.search(f'"{field}":\s*\[(.*?)\]', response_text, re.DOTALL)
                    if field_match:
                        try:
                            # Parse the array content
                            array_content = field_match.group(1)
                            # Simple parsing for string arrays
                            items = re.findall(r'"([^"]+)"', array_content)
                            if items:
                                result[field] = items
                        except Exception:
                            pass
                
                self.logger.debug(f"Extracted partial JSON from text: {result}")
                return result
        except Exception as e:
            self.logger.debug(f"Manual extraction failed: {e}")
        
        self.logger.error(f"Could not parse JSON from response: {response_text[:200]}...")
        return None
    
    async def extract_entities(self, query: str) -> List[ExtractedEntity]:
        """Extract entities from query (public interface)."""
        intent = await self.parse_query(query)
        return intent.entities
    
    async def classify_intent(self, query: str) -> IntentType:
        """Classify query intent (public interface).""" 
        intent = await self.parse_query(query)
        return intent.intent_type
    
    async def identify_constraints(self, query: str) -> SearchConstraints:
        """Identify search constraints (public interface)."""
        intent = await self.parse_query(query)
        return intent.constraints