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