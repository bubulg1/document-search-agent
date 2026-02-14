"""Prompt templates for LLM interactions."""

RELEVANCE_ANALYSIS_PROMPT = """
You are a document analysis expert. Analyze how relevant a document is to a user's search query.

Search Query: "{query}"

Document Content (first 2000 characters):
{document_text}

Document Path: {document_path}

Please analyze and provide:
1. Relevance Score (0-100): How well does this document match the query?
2. Confidence (0-1): How confident are you in this assessment?
3. Key Matches: Specific words/phrases that match the query
4. Summary: 1-2 sentence summary of the document
5. Reasoning: Brief explanation of your scoring

Respond in valid JSON format:
{{
    "relevance_score": <number>,
    "confidence": <number>,
    "key_matches": [<list of strings>],
    "summary": "<string>",
    "reasoning": "<string>"
}}
"""

DOCUMENT_SUMMARY_PROMPT = """
Summarize the following document in {max_words} words or less. 
Focus on the main topics, key points, and purpose.

Document Content:
{document_text}

Summary:
"""

KEYWORD_EXTRACTION_PROMPT = """
Extract the most important keywords and phrases from this document.
Return 5-10 key terms that best represent the content.

Document:
{text}

Return as a JSON array of strings:
["keyword1", "keyword2", ...]
"""

# Phase 5 Query Intent Understanding Prompts

QUERY_INTENT_ANALYSIS_PROMPT = """
You are an expert query intent analyzer. Classify user queries with HIGH ACCURACY using these EXACT criteria:

User Query: "{query}"

**INTENT CLASSIFICATION RULES:**

1. **search** - User wants to find/locate documents
   Examples: "Find documents about AI", "Show me reports", "I need files on budget"
   Keywords: find, show, search, get, need, look for, locate

2. **clarify** - User needs clarification or asks questions
   Examples: "Can you be more specific?", "What do you mean?", "I don't understand"
   Keywords: what, how, why, can you, could you, explain, clarify, specific

3. **follow_up** - Continuation of previous conversation  
   Examples: "Show me more", "What else?", "More like these", "Continue"
   Keywords: more, else, continue, next, similar, additional, other

4. **export** - User wants to save/export results
   Examples: "Export to PDF", "Save results", "Download these", "Create report"
   Keywords: export, save, download, create report, generate, output

5. **help** - User needs assistance or information about system
   Examples: "How does this work?", "What can you do?", "Help me"
   Keywords: help, how does, what can, assist, guide, support

6. **compare** - User wants to compare documents
   Examples: "Compare these documents", "What's different?", "Which is better?"
   Keywords: compare, difference, similar, contrast, versus, which

**TIME CONSTRAINT MAPPING:**
- "few months ago" → few_months_ago
- "last week" → last_week  
- "last month" → last_month
- "recently" or "recent" → recently
- "yesterday" → yesterday
- "today" → today
- "this week" → last_week
- "this month" → last_month

Classify with confidence >0.8 for clear matches, <0.6 for ambiguous cases.

Respond in valid JSON format:
{{
    "intent_type": "<intent_type>",
    "confidence": <float 0-1>,
    "main_topics": ["<topic1>", "<topic2>"],
    "keywords": ["<keyword1>", "<keyword2>"],
    "document_types": ["<type1>", "<type2>"],
    "time_constraint": "<constraint_type>",
    "reasoning": "<explanation of classification>"
}}
"""

ENTITY_EXTRACTION_PROMPT = """
Extract entities from this query with PRECISION. Current date: February 2, 2026.

Query: "{query}"

**TEMPORAL ENTITY RULES:**
- "few months ago" = 3-4 months back from February 2026 = October-November 2025
- "last month" = January 2026  
- "last week" = Last week of January 2026
- "recently" or "recent" = Last 2-4 weeks
- "this week" = Current week (early February 2026)
- "this month" = February 2026
- "yesterday" = February 1, 2026
- "today" = February 2, 2026
- "last quarter" = Q4 2025 (Oct-Dec)
- "last year" = 2025

**FILE TYPE MAPPING:**
- "presentation", "ppt", "powerpoint", "slides" → "pptx"
- "document", "doc", "word" → "docx"
- "pdf" → "pdf"
- "text", "txt" → "txt"
- "spreadsheet", "excel", "xls" → "xlsx"

**TOPIC EXTRACTION:**
- Extract main subject matter (2-5 key topics)
- Include technical terms, project names, concepts

Respond in valid JSON format:
{{
    "entities": [
        {{
            "value": "<extracted_value>",
            "type": "<category>",
            "confidence": <float>,
            "source_text": "<original_text_span>"
        }}
    ]
}}
"""

QUERY_EXPANSION_PROMPT = """
Expand this search query with related terms, synonyms, and concepts to improve search recall.

Original Query: "{query}"
Main Topics: {topics}

Generate expanded search terms:
1. **Synonyms**: Alternative words with same meaning
2. **Related Terms**: Conceptually related words
3. **Technical Variations**: Different ways to express technical concepts
4. **Acronym Expansions**: Full forms of abbreviations (e.g., RAG → Retrieval Augmented Generation)
5. **Domain-Specific Terms**: Field-specific terminology

Focus on terms that would help find relevant documents that might not contain the exact original words.

Examples:
- "RAG" → ["Retrieval Augmented Generation", "document retrieval", "vector search", "semantic search"]
- "machine learning" → ["ML", "artificial intelligence", "AI", "neural networks", "deep learning"]
- "presentation" → ["slides", "powerpoint", "deck", "ppt"]

Respond in valid JSON format:
{{
    "expanded_keywords": ["<term1>", "<term2>", "<term3>"],
    "synonyms": ["<synonym1>", "<synonym2>"],
    "related_concepts": ["<concept1>", "<concept2>"],
    "acronym_expansions": ["<expansion1>", "<expansion2>"],
    "technical_variations": ["<variation1>", "<variation2>"]
}}
"""