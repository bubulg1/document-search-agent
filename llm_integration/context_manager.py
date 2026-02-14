#!/usr/bin/env python3
"""
Conversation Context Memory System for Phase 5 Step 3
====================================================

Manages conversation history, search context, and user preferences
to enable intelligent follow-up conversations and reference resolution.

Features:
- Persistent conversation storage with SQLite
- Context-aware query understanding
- Reference resolution ("that document", "the first one")
- User preference learning and adaptation
- Efficient context retrieval for follow-ups
"""

import sqlite3
import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict
import difflib

@dataclass
class ConversationExchange:
    """Represents a single conversation exchange."""
    id: Optional[int]
    session_id: str
    timestamp: datetime
    user_query: str
    ai_response: str
    search_results: List[Dict[str, Any]]
    context_used: Dict[str, Any]
    preferences_updated: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationExchange':
        """Create from dictionary."""
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


@dataclass
class UserPreferences:
    """User preferences and behavioral patterns."""
    preferred_file_types: Dict[str, int] = None  # file_type -> count
    preferred_directories: Dict[str, int] = None  # directory -> count
    search_patterns: Dict[str, int] = None  # pattern -> frequency
    time_preferences: Dict[str, Any] = None  # when user typically searches
    interaction_style: str = "balanced"  # formal, casual, technical, balanced
    response_length: str = "balanced"  # brief, detailed, comprehensive, balanced
    
    def __post_init__(self):
        """Initialize default values for mutable fields."""
        if self.preferred_file_types is None:
            self.preferred_file_types = {}
        if self.preferred_directories is None:
            self.preferred_directories = {}
        if self.search_patterns is None:
            self.search_patterns = {}
        if self.time_preferences is None:
            self.time_preferences = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserPreferences':
        """Create from dictionary."""
        return cls(**data)


class ConversationContext:
    """
    Main context manager for conversation memory and understanding.
    
    Handles:
    - Conversation history storage and retrieval
    - Reference resolution for follow-up queries  
    - User preference tracking and adaptation
    - Context-aware search assistance
    """
    
    def __init__(self, db_path: Optional[str] = None, session_id: Optional[str] = None):
        """Initialize context manager with optional database path."""
        self.logger = logging.getLogger(__name__)
        
        # Database setup
        if db_path is None:
            db_path = Path(__file__).parent.parent / "cache" / "conversation_context.db"
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Session management
        self.session_id = session_id or self._generate_session_id()
        
        # In-memory caches for performance
        self.recent_exchanges: List[ConversationExchange] = []
        self.current_results_cache: List[Dict[str, Any]] = []
        self.user_preferences: Optional[UserPreferences] = None
        
        # Reference resolution patterns
        self.reference_patterns = {
            'ordinal': re.compile(r'\b(first|second|third|fourth|fifth|last|previous)\s+(one|document|file|result)\b', re.IGNORECASE),
            'demonstrative': re.compile(r'\b(this|that|these|those)\s+(document|file|presentation|report|one)\b', re.IGNORECASE),
            'numeric': re.compile(r'\b(#?\d+|number\s+\d+)\b', re.IGNORECASE),
            'recent': re.compile(r'\b(latest|recent|newest|most\s+recent)\s+(document|file|search|result)\b', re.IGNORECASE),
        }
        
        # Initialize database
        self._init_database()
        self._load_user_preferences()
        self._load_recent_exchanges()
        
    def _generate_session_id(self) -> str:
        """Generate a unique session identifier."""
        return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(datetime.now().timestamp()))}"[:32]
    
    def _init_database(self) -> None:
        """Initialize SQLite database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversation_exchanges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    user_query TEXT NOT NULL,
                    ai_response TEXT NOT NULL,
                    search_results TEXT,  -- JSON
                    context_used TEXT,    -- JSON
                    preferences_updated TEXT  -- JSON
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    id INTEGER PRIMARY KEY,
                    session_id TEXT UNIQUE,
                    preferences TEXT NOT NULL,  -- JSON
                    last_updated TEXT NOT NULL
                )
            """)
            
            # Create indexes for efficient queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_session_timestamp ON conversation_exchanges(session_id, timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON conversation_exchanges(timestamp)")
            
    def _load_user_preferences(self) -> None:
        """Load user preferences from database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT preferences FROM user_preferences WHERE session_id = ?",
                (self.session_id,)
            )
            result = cursor.fetchone()
            
            if result:
                prefs_data = json.loads(result[0])
                self.user_preferences = UserPreferences.from_dict(prefs_data)
            else:
                # Initialize default preferences
                self.user_preferences = UserPreferences(
                    preferred_file_types={'DOCX': 1, 'PDF': 1, 'PPTX': 1, 'TXT': 1},
                    preferred_directories={},
                    search_patterns={},
                    time_preferences={},
                    interaction_style='casual',
                    response_length='detailed'
                )
                self._save_user_preferences()
    
    def _save_user_preferences(self) -> None:
        """Save user preferences to database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO user_preferences (session_id, preferences, last_updated)
                VALUES (?, ?, ?)
            """, (
                self.session_id,
                json.dumps(self.user_preferences.to_dict()),
                datetime.now().isoformat()
            ))
    
    def _load_recent_exchanges(self, limit: int = 20) -> None:
        """Load recent conversation exchanges for quick access."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM conversation_exchanges 
                WHERE session_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (self.session_id, limit))
            
            self.recent_exchanges = []
            for row in cursor.fetchall():
                exchange = ConversationExchange(
                    id=row[0],
                    session_id=row[1],
                    timestamp=datetime.fromisoformat(row[2]),
                    user_query=row[3],
                    ai_response=row[4],
                    search_results=json.loads(row[5]) if row[5] else [],
                    context_used=json.loads(row[6]) if row[6] else {},
                    preferences_updated=json.loads(row[7]) if row[7] else {}
                )
                self.recent_exchanges.append(exchange)
                
            # Reverse to get chronological order
            self.recent_exchanges.reverse()
    
    def add_exchange(
        self,
        user_query: str,
        ai_response: str,
        search_results: List[Dict[str, Any]] = None,
        resolved_references: Dict[str, Any] = None,
        metadata: Dict[str, Any] = None
    ) -> None:
        """
        Add a new conversation exchange to memory.
        
        Args:
            user_query: The user's input query
            ai_response: The AI's response
            search_results: Any search results returned
            resolved_references: Any references that were resolved
            metadata: Additional metadata about the exchange
        """
        search_results = search_results or []
        resolved_references = resolved_references or {}
        metadata = metadata or {}
        
        # Merge resolved references into context
        context_used = {"resolved_references": resolved_references}
        context_used.update(metadata)
        
        # Update current results cache
        if search_results:
            self.current_results_cache = search_results
        
        # Analyze and update user preferences
        preferences_updated = self._analyze_and_update_preferences(user_query, search_results, metadata)
        
        # Create exchange record
        exchange = ConversationExchange(
            id=None,
            session_id=self.session_id,
            timestamp=datetime.now(),
            user_query=user_query,
            ai_response=ai_response,
            search_results=search_results,
            context_used=context_used,
            preferences_updated=preferences_updated
        )
        
        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO conversation_exchanges 
                (session_id, timestamp, user_query, ai_response, search_results, context_used, preferences_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                exchange.session_id,
                exchange.timestamp.isoformat(),
                exchange.user_query,
                exchange.ai_response,
                json.dumps(exchange.search_results),
                json.dumps(exchange.context_used),
                json.dumps(exchange.preferences_updated)
            ))
            exchange.id = cursor.lastrowid
        
        # Add to recent exchanges cache
        self.recent_exchanges.append(exchange)
        
        # Keep recent exchanges cache at reasonable size
        if len(self.recent_exchanges) > 50:
            self.recent_exchanges = self.recent_exchanges[-30:]
        
        self.logger.info(f"Added exchange to context: '{user_query[:50]}...'")
    
    def get_relevant_context(self, current_query: str, max_exchanges: int = 5) -> Dict[str, Any]:
        """
        Get relevant conversation context for the current query.
        
        Args:
            current_query: The current user query
            max_exchanges: Maximum number of exchanges to return
            
        Returns:
            Dict containing relevant context information
        """
        relevant_exchanges = []
        context_info = {
            'recent_exchanges': [],
            'relevant_results': [],
            'user_preferences': self.user_preferences.to_dict(),
            'reference_resolution': {},
            'suggested_context': []
        }
        
        # 1. Get recent exchanges for context
        recent_limit = min(max_exchanges, len(self.recent_exchanges))
        if recent_limit > 0:
            # Return actual ConversationExchange objects for full access
            context_info['recent_exchanges'] = self.recent_exchanges[-recent_limit:]
            
            # Also provide a simplified view for display
            context_info['recent_exchanges_summary'] = [
                {
                    'timestamp': ex.timestamp.isoformat(),
                    'user_query': ex.user_query,
                    'ai_response': ex.ai_response[:200] + '...' if len(ex.ai_response) > 200 else ex.ai_response,
                    'search_results_count': len(ex.search_results)
                }
                for ex in self.recent_exchanges[-recent_limit:]
            ]
        
        # 2. Check for references that need resolution
        reference_info = self._detect_references(current_query)
        if reference_info:
            context_info['reference_resolution'] = reference_info
            
        # 3. Find contextually relevant results from recent searches
        relevant_results = self._find_relevant_results(current_query)
        context_info['relevant_results'] = relevant_results
        
        # 4. Generate context suggestions
        context_info['suggested_context'] = self._generate_context_suggestions(current_query)
        
        return context_info
    
    def resolve_references(self, query: str) -> Tuple[str, Dict[str, Any]]:
        """
        Resolve references in a query to specific documents or results.
        
        Args:
            query: User query that may contain references
            
        Returns:
            Tuple of (resolved_query, resolution_info)
        """
        resolution_info = {}
        resolved_query = query
        
        # Check for various types of references
        references = self._detect_references(query)
        
        if references:
            resolution_info['detected_references'] = references
            
            for ref_type, matches in references.items():
                for match in matches:
                    resolved_ref = self._resolve_single_reference(ref_type, match)
                    if resolved_ref:
                        resolution_info[f'{ref_type}_resolved'] = resolved_ref
                        # Replace reference with specific file reference
                        if 'file_path' in resolved_ref:
                            file_name = Path(resolved_ref['file_path']).name
                            resolved_query = resolved_query.replace(match, f'"{file_name}"')
        
        return resolved_query, resolution_info
    
    def _detect_references(self, query: str) -> Dict[str, List[str]]:
        """Detect different types of references in a query."""
        references = {}
        
        for ref_type, pattern in self.reference_patterns.items():
            matches = pattern.findall(query)
            if matches:
                if ref_type == 'ordinal':
                    references[ref_type] = [' '.join(match) for match in matches]
                elif ref_type == 'demonstrative':
                    references[ref_type] = [' '.join(match) for match in matches]
                else:
                    references[ref_type] = matches
        
        return references
    
    def _resolve_single_reference(self, ref_type: str, reference: str) -> Optional[Dict[str, Any]]:
        """Resolve a single reference to a specific document."""
        if not self.current_results_cache:
            return None
        
        try:
            if ref_type == 'ordinal':
                ordinal_map = {
                    'first': 0, 'second': 1, 'third': 2, 'fourth': 3, 'fifth': 4,
                    'last': -1, 'previous': -1
                }
                
                for ordinal, index in ordinal_map.items():
                    if ordinal in reference.lower():
                        if abs(index) <= len(self.current_results_cache):
                            result = self.current_results_cache[index]
                            return {
                                'file_path': result.get('file_path'),
                                'file_name': result.get('file_name'),
                                'reference_type': 'ordinal',
                                'resolved_from': reference
                            }
            
            elif ref_type == 'numeric':
                # Extract number
                number_match = re.search(r'\d+', reference)
                if number_match:
                    index = int(number_match.group()) - 1  # Convert to 0-based
                    if 0 <= index < len(self.current_results_cache):
                        result = self.current_results_cache[index]
                        return {
                            'file_path': result.get('file_path'),
                            'file_name': result.get('file_name'),
                            'reference_type': 'numeric',
                            'resolved_from': reference
                        }
            
            elif ref_type == 'demonstrative':
                # For "this/that document", use the most recent/relevant result
                if self.current_results_cache:
                    result = self.current_results_cache[0]  # First result
                    return {
                        'file_path': result.get('file_path'),
                        'file_name': result.get('file_name'),
                        'reference_type': 'demonstrative',
                        'resolved_from': reference
                    }
                    
        except (IndexError, ValueError) as e:
            self.logger.warning(f"Error resolving reference '{reference}': {e}")
            
        return None
    
    def _find_relevant_results(self, current_query: str) -> List[Dict[str, Any]]:
        """Find results from recent searches that might be relevant to current query."""
        relevant_results = []
        
        # Look through recent exchanges for similar queries or relevant results
        for exchange in self.recent_exchanges[-5:]:  # Last 5 exchanges
            if exchange.search_results:
                # Simple relevance scoring based on query similarity
                similarity = difflib.SequenceMatcher(
                    None, 
                    current_query.lower(), 
                    exchange.user_query.lower()
                ).ratio()
                
                if similarity > 0.3:  # 30% similarity threshold
                    relevant_results.extend(exchange.search_results[:3])  # Top 3 results
        
        # Remove duplicates based on file_path
        seen_paths = set()
        unique_results = []
        for result in relevant_results:
            path = result.get('file_path')
            if path and path not in seen_paths:
                seen_paths.add(path)
                unique_results.append(result)
        
        return unique_results[:5]  # Return top 5 relevant results
    
    def _generate_context_suggestions(self, current_query: str) -> List[str]:
        """Generate contextual suggestions based on conversation history."""
        suggestions = []
        
        # Analyze recent search patterns
        recent_types = defaultdict(int)
        recent_directories = defaultdict(int)
        
        for exchange in self.recent_exchanges[-10:]:
            for result in exchange.search_results:
                if 'file_extension' in result:
                    recent_types[result['file_extension']] += 1
                if 'directory' in result:
                    recent_directories[result['directory']] += 1
        
        # Suggest based on frequent patterns
        if recent_types:
            most_common_type = max(recent_types.keys(), key=recent_types.get)
            suggestions.append(f"You often search for {most_common_type.upper()} files")
        
        if recent_directories:
            most_common_dir = max(recent_directories.keys(), key=recent_directories.get)
            dir_name = Path(most_common_dir).name
            suggestions.append(f"You frequently search in the '{dir_name}' directory")
        
        # Add time-based suggestions
        current_hour = datetime.now().hour
        if 9 <= current_hour <= 17:
            suggestions.append("Consider searching for work-related documents")
        else:
            suggestions.append("You might be looking for personal or study materials")
        
        return suggestions[:3]  # Limit to 3 suggestions
    
    def _analyze_and_update_preferences(
        self, 
        user_query: str, 
        search_results: List[Dict[str, Any]],
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Analyze interaction and update user preferences."""
        metadata = metadata or {}
        preferences_updated = {}
        
        # Update search patterns
        query_lower = user_query.lower()
        for word in query_lower.split():
            if len(word) > 3:  # Ignore short words
                self.user_preferences.search_patterns[word] = (
                    self.user_preferences.search_patterns.get(word, 0) + 1
                )
        
        # Use metadata if provided for preferences
        if 'preferred_file_types' in metadata:
            for file_type in metadata['preferred_file_types']:
                self.user_preferences.preferred_file_types[file_type] = (
                    self.user_preferences.preferred_file_types.get(file_type, 0) + 1
                )
        
        if 'preferred_directory' in metadata:
            directory = metadata['preferred_directory']
            self.user_preferences.preferred_directories[directory] = (
                self.user_preferences.preferred_directories.get(directory, 0) + 1
            )
        
        # Update preferred file types based on results engaged with
        if search_results:
            for result in search_results[:3]:  # Top 3 results are assumed more relevant
                if 'file_extension' in result:
                    ext = result['file_extension'].upper()
                    self.user_preferences.preferred_file_types[ext] = (
                        self.user_preferences.preferred_file_types.get(ext, 0) + 1
                    )
                    preferences_updated['added_file_type'] = ext
                
                if 'directory' in result:
                    directory = result['directory']
                    self.user_preferences.preferred_directories[directory] = (
                        self.user_preferences.preferred_directories.get(directory, 0) + 1
                    )
                    preferences_updated['added_directory'] = directory
        
        # Update time preferences
        current_time = datetime.now()
        hour_key = f"hour_{current_time.hour}"
        day_key = f"day_{current_time.strftime('%A')}"
        
        time_prefs = self.user_preferences.time_preferences
        time_prefs[hour_key] = time_prefs.get(hour_key, 0) + 1
        time_prefs[day_key] = time_prefs.get(day_key, 0) + 1
        
        # Save updated preferences
        if preferences_updated:
            self._save_user_preferences()
        
        return preferences_updated
    
    def get_user_preferences(self) -> UserPreferences:
        """Get current user preferences."""
        return self.user_preferences
    
    def get_conversation_history(self, limit: int = 20, session_id: str = None) -> List[ConversationExchange]:
        """
        Get conversation history from the database.
        
        Args:
            limit: Maximum number of exchanges to retrieve
            session_id: Session ID to filter by (None for current session)
            
        Returns:
            List of ConversationExchange objects
        """
        target_session = session_id or self.session_id
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT exchange_id, session_id, timestamp, user_query, ai_response, 
                       search_results, resolved_references, file_references, metadata
                FROM conversation_exchanges 
                WHERE session_id = ?
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (target_session, limit))
            
            exchanges = []
            for row in cursor.fetchall():
                exchange = ConversationExchange(
                    id=row[0],
                    session_id=row[1],
                    timestamp=datetime.fromisoformat(row[2]),
                    user_query=row[3],
                    ai_response=row[4],
                    search_results=json.loads(row[5]) if row[5] else [],
                    context_used={
                        'resolved_references': json.loads(row[6]) if row[6] else {},
                        'file_references': json.loads(row[7]) if row[7] else {},
                        'metadata': json.loads(row[8]) if row[8] else {}
                    },
                    preferences_updated={}
                )
                exchanges.append(exchange)
            
            # Return in chronological order (oldest first)
            return list(reversed(exchanges))
    
    def update_user_preferences(self, preferences: Dict[str, Any]) -> None:
        """Manually update user preferences."""
        for key, value in preferences.items():
            if hasattr(self.user_preferences, key):
                setattr(self.user_preferences, key, value)
        
        self._save_user_preferences()
        self.logger.info(f"Updated user preferences: {list(preferences.keys())}")
    
    def get_conversation_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get a summary of conversation activity over the specified period."""
        since_date = datetime.now() - timedelta(days=days)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT COUNT(*) as exchange_count,
                       MIN(timestamp) as first_interaction,
                       MAX(timestamp) as last_interaction
                FROM conversation_exchanges 
                WHERE session_id = ? AND timestamp >= ?
            """, (self.session_id, since_date.isoformat()))
            
            stats = cursor.fetchone()
            
        return {
            'period_days': days,
            'exchange_count': stats[0],
            'first_interaction': stats[1],
            'last_interaction': stats[2],
            'user_preferences': self.user_preferences.to_dict(),
            'active_session': self.session_id
        }
    
    def clear_session_context(self) -> None:
        """Clear current session context while preserving preferences."""
        self.recent_exchanges.clear()
        self.current_results_cache.clear()
        self.session_id = self._generate_session_id()
        self.logger.info("Cleared session context, started new session")


# Singleton instance for application-wide use
_context_manager_instance: Optional[ConversationContext] = None

def get_context_manager(session_id: Optional[str] = None) -> ConversationContext:
    """Get the global context manager instance."""
    global _context_manager_instance
    if _context_manager_instance is None or (session_id and session_id != _context_manager_instance.session_id):
        _context_manager_instance = ConversationContext(session_id=session_id)
    return _context_manager_instance


if __name__ == "__main__":
    # Example usage and testing
    logging.basicConfig(level=logging.INFO)
    
    # Create context manager
    context = ConversationContext()
    
    # Simulate conversation
    context.add_exchange(
        "Find my PowerPoint presentations about machine learning",
        "I found 5 presentations about machine learning...",
        [
            {"file_path": "/docs/ml_intro.pptx", "file_name": "ml_intro.pptx", "file_extension": ".pptx"},
            {"file_path": "/docs/neural_networks.pptx", "file_name": "neural_networks.pptx", "file_extension": ".pptx"}
        ]
    )
    
    # Test reference resolution
    resolved_query, resolution_info = context.resolve_references("Open the first one")
    print(f"Resolved: '{resolved_query}'")
    print(f"Resolution info: {resolution_info}")
    
    # Get conversation summary
    summary = context.get_conversation_summary()
    print(f"Conversation summary: {summary}")