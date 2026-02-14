"""Query intent understanding data structures for Phase 5."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime, date


class IntentType(Enum):
    """Types of user intents that can be classified."""
    SEARCH = "search"                    # Find documents
    CLARIFY = "clarify"                  # Ask for clarification
    FOLLOW_UP = "follow_up"              # Continue previous conversation
    EXPORT = "export"                    # Export results
    OPEN_DOCUMENT = "open_document"      # Open specific document
    SUMMARIZE = "summarize"              # Get document summary
    COMPARE = "compare"                  # Compare documents
    LIST_RECENT = "list_recent"          # Show recent activity
    HELP = "help"                        # Get help or guidance
    OTHER = "other"                      # Other/unclear intent


class DocumentType(Enum):
    """Document types that can be identified."""
    POWERPOINT = "pptx"
    WORD = "docx"  
    PDF = "pdf"
    TEXT = "txt"
    PRESENTATION = "presentation"        # Generic presentation
    DOCUMENT = "document"               # Generic document
    SPREADSHEET = "xlsx"                # Future extension
    ANY = "any"                         # No specific preference


class TimeConstraint(Enum):
    """Time-based search constraints."""
    TODAY = "today"
    YESTERDAY = "yesterday"
    LAST_WEEK = "last_week"
    LAST_MONTH = "last_month"
    LAST_QUARTER = "last_quarter"
    LAST_YEAR = "last_year"
    FEW_MONTHS_AGO = "few_months_ago"
    RECENTLY = "recently"
    SPECIFIC_DATE = "specific_date"
    DATE_RANGE = "date_range"
    NO_CONSTRAINT = "no_constraint"


@dataclass
class SearchConstraints:
    """Constraints extracted from user query."""
    file_types: List[DocumentType] = field(default_factory=list)
    time_constraint: Optional[TimeConstraint] = None
    specific_date: Optional[date] = None
    date_range_start: Optional[date] = None
    date_range_end: Optional[date] = None
    author_hints: List[str] = field(default_factory=list)
    size_preferences: List[str] = field(default_factory=list)  # "small", "large", etc.
    content_type_hints: List[str] = field(default_factory=list)  # "technical", "presentation", etc.


@dataclass
class ExtractedEntity:
    """An entity extracted from the query with confidence score."""
    value: str
    type: str  # "topic", "file_type", "date", "author", etc.
    confidence: float  # 0.0 to 1.0
    source_text: str  # Original text that led to this entity


@dataclass
class QueryIntent:
    """Complete structured representation of user's query intent."""
    original_query: str
    intent_type: IntentType
    confidence: float  # 0.0 to 1.0 confidence in classification
    
    # Extracted entities
    main_topics: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    entities: List[ExtractedEntity] = field(default_factory=list)
    
    # Search constraints
    constraints: SearchConstraints = field(default_factory=SearchConstraints)
    
    # Context and clarification
    ambiguities: List[str] = field(default_factory=list)  # Unclear aspects
    clarifying_questions: List[str] = field(default_factory=list)
    context_needed: List[str] = field(default_factory=list)
    
    # Semantic information
    semantic_concepts: List[str] = field(default_factory=list)  # Related concepts
    expanded_keywords: List[str] = field(default_factory=list)  # Synonyms/related terms
    
    # Metadata
    parsed_at: datetime = field(default_factory=datetime.now)
    processing_notes: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "original_query": self.original_query,
            "intent_type": self.intent_type.value,
            "confidence": self.confidence,
            "main_topics": self.main_topics,
            "keywords": self.keywords,
            "entities": [
                {
                    "value": e.value,
                    "type": e.type,
                    "confidence": e.confidence,
                    "source_text": e.source_text
                }
                for e in self.entities
            ],
            "constraints": {
                "file_types": [ft.value for ft in self.constraints.file_types],
                "time_constraint": self.constraints.time_constraint.value if self.constraints.time_constraint else None,
                "specific_date": self.constraints.specific_date.isoformat() if self.constraints.specific_date else None,
                "date_range_start": self.constraints.date_range_start.isoformat() if self.constraints.date_range_start else None,
                "date_range_end": self.constraints.date_range_end.isoformat() if self.constraints.date_range_end else None,
                "author_hints": self.constraints.author_hints,
                "size_preferences": self.constraints.size_preferences,
                "content_type_hints": self.constraints.content_type_hints
            },
            "ambiguities": self.ambiguities,
            "clarifying_questions": self.clarifying_questions,
            "context_needed": self.context_needed,
            "semantic_concepts": self.semantic_concepts,
            "expanded_keywords": self.expanded_keywords,
            "parsed_at": self.parsed_at.isoformat(),
            "processing_notes": self.processing_notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'QueryIntent':
        """Create QueryIntent from dictionary."""
        constraints = SearchConstraints(
            file_types=[DocumentType(ft) for ft in data.get("constraints", {}).get("file_types", [])],
            time_constraint=TimeConstraint(data.get("constraints", {}).get("time_constraint")) if data.get("constraints", {}).get("time_constraint") else None,
            specific_date=datetime.fromisoformat(data.get("constraints", {}).get("specific_date")).date() if data.get("constraints", {}).get("specific_date") else None,
            date_range_start=datetime.fromisoformat(data.get("constraints", {}).get("date_range_start")).date() if data.get("constraints", {}).get("date_range_start") else None,
            date_range_end=datetime.fromisoformat(data.get("constraints", {}).get("date_range_end")).date() if data.get("constraints", {}).get("date_range_end") else None,
            author_hints=data.get("constraints", {}).get("author_hints", []),
            size_preferences=data.get("constraints", {}).get("size_preferences", []),
            content_type_hints=data.get("constraints", {}).get("content_type_hints", [])
        )
        
        entities = [
            ExtractedEntity(
                value=e["value"],
                type=e["type"],
                confidence=e["confidence"],
                source_text=e["source_text"]
            )
            for e in data.get("entities", [])
        ]
        
        return cls(
            original_query=data["original_query"],
            intent_type=IntentType(data["intent_type"]),
            confidence=data["confidence"],
            main_topics=data.get("main_topics", []),
            keywords=data.get("keywords", []),
            entities=entities,
            constraints=constraints,
            ambiguities=data.get("ambiguities", []),
            clarifying_questions=data.get("clarifying_questions", []),
            context_needed=data.get("context_needed", []),
            semantic_concepts=data.get("semantic_concepts", []),
            expanded_keywords=data.get("expanded_keywords", []),
            parsed_at=datetime.fromisoformat(data.get("parsed_at", datetime.now().isoformat())),
            processing_notes=data.get("processing_notes", [])
        )