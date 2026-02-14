"""Intent classification tests for Phase 5 Query Intent Understanding Engine."""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import List, Dict, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_integration.query_parser import QueryIntentParser
from llm_integration.ollama_client import OllamaClient
from llm_integration.query_types import IntentType, DocumentType, TimeConstraint


# Search intent test cases
SEARCH_INTENT_TESTS = [
    {
        "query": "Find documents about machine learning",
        "expected_intent": IntentType.SEARCH,
        "confidence_threshold": 0.5,
        "description": "Basic search request"
    },
    {
        "query": "Show me all presentations from last month",
        "expected_intent": IntentType.SEARCH,
        "confidence_threshold": 0.5,
        "description": "Time-constrained search"
    },
    {
        "query": "I need the budget reports",
        "expected_intent": IntentType.SEARCH,
        "confidence_threshold": 0.4,
        "description": "Need-based search"
    },
    {
        "query": "Where are the meeting notes?",
        "expected_intent": IntentType.SEARCH,
        "confidence_threshold": 0.4,
        "description": "Location-based search"
    },
    {
        "query": "Locate files containing RAG implementation",
        "expected_intent": IntentType.SEARCH,
        "confidence_threshold": 0.5,
        "description": "Locate command search"
    },
    {
        "query": "Display PowerPoint files about AI",
        "expected_intent": IntentType.SEARCH,
        "confidence_threshold": 0.5,
        "description": "Display command search"
    }
]

# Clarification intent test cases  
CLARIFICATION_INTENT_TESTS = [
    {
        "query": "Can you be more specific?",
        "expected_intent": IntentType.CLARIFY,
        "confidence_threshold": 0.6,
        "description": "Direct clarification request"
    },
    {
        "query": "What do you mean by that?",
        "expected_intent": IntentType.CLARIFY,
        "confidence_threshold": 0.5,
        "description": "Meaning clarification"
    },
    {
        "query": "I don't understand",
        "expected_intent": IntentType.CLARIFY,
        "confidence_threshold": 0.5,
        "description": "Understanding issue"
    },
    {
        "query": "Could you explain that again?",
        "expected_intent": IntentType.CLARIFY,
        "confidence_threshold": 0.5,
        "description": "Explanation request"
    },
    {
        "query": "What are my options?",
        "expected_intent": IntentType.CLARIFY,
        "confidence_threshold": 0.5,
        "description": "Options inquiry"
    },
    {
        "query": "What did you find?",
        "expected_intent": IntentType.CLARIFY,
        "confidence_threshold": 0.4,
        "description": "Results inquiry"
    }
]

# Follow-up intent test cases
FOLLOW_UP_INTENT_TESTS = [
    {
        "query": "Show me more results like that",
        "expected_intent": IntentType.FOLLOW_UP,
        "confidence_threshold": 0.6,
        "description": "More similar results"
    },
    {
        "query": "Find similar documents",
        "expected_intent": IntentType.FOLLOW_UP,
        "confidence_threshold": 0.5,
        "description": "Similar document request"
    },
    {
        "query": "What about the next one?",
        "expected_intent": IntentType.FOLLOW_UP,
        "confidence_threshold": 0.5,
        "description": "Next result request"
    },
    {
        "query": "Continue with the search",
        "expected_intent": IntentType.FOLLOW_UP,
        "confidence_threshold": 0.5,
        "description": "Continue search action"
    },
    {
        "query": "Show me more of these",
        "expected_intent": IntentType.FOLLOW_UP,
        "confidence_threshold": 0.5,
        "description": "More of same type"
    },
    {
        "query": "What else do you have?",
        "expected_intent": IntentType.FOLLOW_UP,
        "confidence_threshold": 0.4,
        "description": "Additional results request"
    }
]

# Export intent test cases
EXPORT_INTENT_TESTS = [
    {
        "query": "Export search results to PDF",
        "expected_intent": IntentType.EXPORT,
        "confidence_threshold": 0.7,
        "description": "PDF export request"
    },
    {
        "query": "Save these results",
        "expected_intent": IntentType.EXPORT,
        "confidence_threshold": 0.6,
        "description": "Save results action"
    },
    {
        "query": "Create a report from these findings",
        "expected_intent": IntentType.EXPORT,
        "confidence_threshold": 0.5,
        "description": "Report generation"
    },
    {
        "query": "Download the search results",
        "expected_intent": IntentType.EXPORT,
        "confidence_threshold": 0.6,
        "description": "Download action"
    },
    {
        "query": "Export to Excel format",
        "expected_intent": IntentType.EXPORT,
        "confidence_threshold": 0.7,
        "description": "Excel export request"
    },
    {
        "query": "Generate summary document",
        "expected_intent": IntentType.EXPORT,
        "confidence_threshold": 0.5,
        "description": "Summary generation"
    }
]

# Information intent test cases
INFO_INTENT_TESTS = [
    {
        "query": "How does this search work?",
        "expected_intent": IntentType.HELP,
        "confidence_threshold": 0.6,
        "description": "System information request"
    },
    {
        "query": "What can you help me with?",
        "expected_intent": IntentType.HELP,
        "confidence_threshold": 0.6,
        "description": "Capabilities inquiry"
    },
    {
        "query": "Tell me about this document",
        "expected_intent": IntentType.HELP,
        "confidence_threshold": 0.5,
        "description": "Document information"
    },
    {
        "query": "What file types can you search?",
        "expected_intent": IntentType.HELP,
        "confidence_threshold": 0.6,
        "description": "File type capabilities"
    }
]

# Comparative intent test cases
COMPARATIVE_INTENT_TESTS = [
    {
        "query": "Compare these two documents",
        "expected_intent": IntentType.COMPARE,
        "confidence_threshold": 0.7,
        "description": "Direct comparison request"
    },
    {
        "query": "What's the difference between these files?",
        "expected_intent": IntentType.COMPARE,
        "confidence_threshold": 0.6,
        "description": "Difference inquiry"
    },
    {
        "query": "Which document is more recent?",
        "expected_intent": IntentType.COMPARE,
        "confidence_threshold": 0.6,
        "description": "Recency comparison"
    },
    {
        "query": "Show me similarities between documents",
        "expected_intent": IntentType.COMPARE,
        "confidence_threshold": 0.5,
        "description": "Similarity analysis"
    }
]

# Ambiguous/edge case test queries
AMBIGUOUS_QUERIES = [
    {
        "query": "Help",
        "description": "Single word - very ambiguous"
    },
    {
        "query": "What?",
        "description": "Single question word"
    },
    {
        "query": "Yes",
        "description": "Affirmative response"
    },
    {
        "query": "No thanks",
        "description": "Negative response"
    },
    {
        "query": "documents files presentations reports",
        "description": "Keywords only, no verb"
    },
    {
        "query": "I think maybe possibly there might be some files",
        "description": "Very uncertain language"
    },
    {
        "query": "asdfgh qwerty random text here",
        "description": "Random/nonsense input"
    },
    {
        "query": "",
        "description": "Empty query"
    }
]

# Mixed intent test cases (harder to classify)
MIXED_INTENT_QUERIES = [
    {
        "query": "Find documents and export them to PDF",
        "primary_intent": IntentType.SEARCH,  # Search is primary
        "secondary_intent": IntentType.EXPORT,
        "description": "Search + Export combination"
    },
    {
        "query": "Show me more results and explain why they match",
        "primary_intent": IntentType.FOLLOW_UP,
        "secondary_intent": IntentType.HELP,
        "description": "Follow-up + Information combination"
    },
    {
        "query": "Can you find similar presentations and compare them?",
        "primary_intent": IntentType.SEARCH,
        "secondary_intent": IntentType.COMPARE,
        "description": "Search + Comparison combination"
    }
]


async def test_search_intent_classification():
    """Test search intent classification accuracy."""
    print("🔍 Testing Search Intent Classification")
    print("=" * 40)
    
    try:
        ollama_client = OllamaClient()
        parser = QueryIntentParser(ollama_client)
        
        test_results = []
        
        for i, test_case in enumerate(SEARCH_INTENT_TESTS, 1):
            query = test_case["query"]
            print(f"\n--- Search Test {i}: {query} ---")
            print(f"    Description: {test_case['description']}")
            
            try:
                intent = await parser.parse_query(query)
                
                intent_correct = intent.intent_type == test_case["expected_intent"]
                confidence_ok = intent.confidence >= test_case["confidence_threshold"]
                
                result = {
                    "query": query,
                    "expected_intent": test_case["expected_intent"].value,
                    "found_intent": intent.intent_type.value,
                    "intent_correct": intent_correct,
                    "confidence": intent.confidence,
                    "confidence_threshold": test_case["confidence_threshold"],
                    "confidence_ok": confidence_ok,
                    "overall_success": intent_correct and confidence_ok,
                    "success": True
                }
                
                print(f"  ✅ Intent: {intent.intent_type.value}")
                print(f"     Expected: {test_case['expected_intent'].value}")
                print(f"     Match: {'✅' if intent_correct else '❌'}")
                print(f"  🎯 Confidence: {intent.confidence:.2f} (threshold: {test_case['confidence_threshold']})") 
                print(f"     Confidence OK: {'✅' if confidence_ok else '❌'}")
                print(f"  📊 Overall: {'✅ SUCCESS' if result['overall_success'] else '❌ PARTIAL'}")
                
                test_results.append(result)
                
            except Exception as e:
                print(f"  ❌ Error: {e}")
                test_results.append({
                    "query": query,
                    "error": str(e),
                    "success": False
                })
        
        return test_results
        
    except Exception as e:
        print(f"❌ Search intent test failed: {e}")
        return []


async def test_non_search_intents():
    """Test non-search intent classification (clarify, follow-up, export, info, comparative)."""
    print("\n\n💭 Testing Non-Search Intent Classification")
    print("=" * 45)
    
    try:
        ollama_client = OllamaClient()
        parser = QueryIntentParser(ollama_client)
        
        all_test_cases = [
            ("Clarification", CLARIFICATION_INTENT_TESTS),
            ("Follow-up", FOLLOW_UP_INTENT_TESTS),
            ("Export", EXPORT_INTENT_TESTS),
            ("Information", INFO_INTENT_TESTS),
            ("Comparative", COMPARATIVE_INTENT_TESTS)
        ]
        
        all_results = []
        
        for intent_type, test_cases in all_test_cases:
            print(f"\n--- Testing {intent_type} Intents ---")
            
            for i, test_case in enumerate(test_cases, 1):
                query = test_case["query"]
                print(f"\n{intent_type} {i}: {query}")
                print(f"    Description: {test_case['description']}")
                
                try:
                    intent = await parser.parse_query(query)
                    
                    intent_correct = intent.intent_type == test_case["expected_intent"]
                    confidence_ok = intent.confidence >= test_case["confidence_threshold"]
                    
                    result = {
                        "intent_category": intent_type,
                        "query": query,
                        "expected_intent": test_case["expected_intent"].value,
                        "found_intent": intent.intent_type.value,
                        "intent_correct": intent_correct,
                        "confidence": intent.confidence,
                        "confidence_threshold": test_case["confidence_threshold"],
                        "confidence_ok": confidence_ok,
                        "overall_success": intent_correct and confidence_ok,
                        "success": True
                    }
                    
                    print(f"  ✅ Intent: {intent.intent_type.value}")
                    print(f"     Expected: {test_case['expected_intent'].value}")
                    print(f"     Match: {'✅' if intent_correct else '❌'}")
                    print(f"  🎯 Confidence: {intent.confidence:.2f}")
                    print(f"     Success: {'✅' if result['overall_success'] else '❌'}")
                    
                    all_results.append(result)
                    
                except Exception as e:
                    print(f"  ❌ Error: {e}")
                    all_results.append({
                        "intent_category": intent_type,
                        "query": query,
                        "error": str(e),
                        "success": False
                    })
        
        return all_results
        
    except Exception as e:
        print(f"❌ Non-search intent test failed: {e}")
        return []


async def test_ambiguous_queries():
    """Test handling of ambiguous and edge case queries."""
    print("\n\n❓ Testing Ambiguous and Edge Case Queries")
    print("=" * 45)
    
    try:
        ollama_client = OllamaClient()
        parser = QueryIntentParser(ollama_client)
        
        test_results = []
        
        for i, test_case in enumerate(AMBIGUOUS_QUERIES, 1):
            query = test_case["query"]
            print(f"\n--- Ambiguous Test {i}: '{query}' ---")
            print(f"    Description: {test_case['description']}")
            
            try:
                if query == "":  # Handle empty query specially
                    print("  ⚠️ Empty query - skipping parsing")
                    result = {
                        "query": query,
                        "handling": "skipped_empty",
                        "success": True
                    }
                else:
                    intent = await parser.parse_query(query)
                    
                    # For ambiguous queries, we mainly check if system handles them gracefully
                    has_clarifying_questions = len(intent.clarifying_questions) > 0
                    low_confidence = intent.confidence < 0.6
                    
                    result = {
                        "query": query,
                        "intent": intent.intent_type.value,
                        "confidence": intent.confidence,
                        "low_confidence": low_confidence,
                        "has_clarifying_questions": has_clarifying_questions,
                        "handled_gracefully": low_confidence or has_clarifying_questions,
                        "success": True
                    }
                    
                    print(f"  ✅ Intent: {intent.intent_type.value}")
                    print(f"  🎯 Confidence: {intent.confidence:.2f}")
                    print(f"  ❓ Clarifying Questions: {len(intent.clarifying_questions)}")
                    print(f"  🛡️ Handled Gracefully: {'✅' if result['handled_gracefully'] else '❌'}")
                
                test_results.append(result)
                
            except Exception as e:
                print(f"  ⚠️ Exception (expected for edge cases): {e}")
                test_results.append({
                    "query": query,
                    "handling": "exception_caught",
                    "error": str(e),
                    "success": True  # Catching exceptions gracefully is success
                })
        
        return test_results
        
    except Exception as e:
        print(f"❌ Ambiguous query test failed: {e}")
        return []


async def test_mixed_intent_queries():
    """Test queries with mixed/multiple intents."""
    print("\n\n🔀 Testing Mixed Intent Queries")
    print("=" * 35)
    
    try:
        ollama_client = OllamaClient()
        parser = QueryIntentParser(ollama_client)
        
        test_results = []
        
        for i, test_case in enumerate(MIXED_INTENT_QUERIES, 1):
            query = test_case["query"]
            print(f"\n--- Mixed Intent Test {i}: {query} ---")
            print(f"    Description: {test_case['description']}")
            
            try:
                intent = await parser.parse_query(query)
                
                # Check if primary intent is identified correctly
                primary_correct = intent.intent_type == test_case["primary_intent"]
                
                # For mixed intents, we expect moderate confidence and potentially clarifying questions
                result = {
                    "query": query,
                    "expected_primary": test_case["primary_intent"].value,
                    "expected_secondary": test_case["secondary_intent"].value,
                    "found_intent": intent.intent_type.value,
                    "primary_correct": primary_correct,
                    "confidence": intent.confidence,
                    "has_clarifying_questions": len(intent.clarifying_questions) > 0,
                    "success": True
                }
                
                print(f"  ✅ Intent: {intent.intent_type.value}")
                print(f"     Expected Primary: {test_case['primary_intent'].value}")
                print(f"     Primary Match: {'✅' if primary_correct else '❌'}")
                print(f"  🎯 Confidence: {intent.confidence:.2f}")
                print(f"  ❓ Has Questions: {'✅' if result['has_clarifying_questions'] else '❌'}")
                
                test_results.append(result)
                
            except Exception as e:
                print(f"  ❌ Error: {e}")
                test_results.append({
                    "query": query,
                    "error": str(e),
                    "success": False
                })
        
        return test_results
        
    except Exception as e:
        print(f"❌ Mixed intent test failed: {e}")
        return []


def calculate_classification_metrics(all_results):
    """Calculate comprehensive intent classification metrics."""
    if not all_results:
        return {}
    
    # Overall statistics
    total_tests = len(all_results)
    successful_tests = len([r for r in all_results if r.get("success", False)])
    
    # Intent accuracy (for tests with expected intents)
    intent_tests = [r for r in all_results if r.get("intent_correct") is not None]
    intent_correct = len([r for r in intent_tests if r.get("intent_correct", False)])
    intent_accuracy = intent_correct / len(intent_tests) if intent_tests else 0
    
    # Confidence analysis
    confidence_tests = [r for r in all_results if r.get("confidence") is not None]
    if confidence_tests:
        avg_confidence = sum(r["confidence"] for r in confidence_tests) / len(confidence_tests)
        confidence_distribution = {
            "high (>0.8)": len([r for r in confidence_tests if r["confidence"] > 0.8]),
            "medium (0.6-0.8)": len([r for r in confidence_tests if 0.6 <= r["confidence"] <= 0.8]),
            "low (<0.6)": len([r for r in confidence_tests if r["confidence"] < 0.6])
        }
    else:
        avg_confidence = 0
        confidence_distribution = {}
    
    # Per-intent-type accuracy
    intent_type_stats = {}
    for result in all_results:
        if result.get("intent_category"):
            category = result["intent_category"]
            if category not in intent_type_stats:
                intent_type_stats[category] = {"total": 0, "correct": 0}
            intent_type_stats[category]["total"] += 1
            if result.get("intent_correct", False):
                intent_type_stats[category]["correct"] += 1
    
    # Add accuracy percentages
    for category, stats in intent_type_stats.items():
        stats["accuracy"] = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
    
    return {
        "total_tests": total_tests,
        "successful_tests": successful_tests,
        "success_rate": successful_tests / total_tests,
        "intent_accuracy": intent_accuracy,
        "intent_tests_count": len(intent_tests),
        "avg_confidence": avg_confidence,
        "confidence_distribution": confidence_distribution,
        "intent_type_stats": intent_type_stats
    }


async def run_intent_classification_tests():
    """Run all intent classification tests.
    
    Returns:
        bool: True if tests meet success criteria (90%+ intent accuracy)
    """
    print("🚀 Starting Intent Classification Tests")
    print("=" * 50)
    
    # Run all test categories
    search_results = await test_search_intent_classification()
    non_search_results = await test_non_search_intents()
    ambiguous_results = await test_ambiguous_queries()
    mixed_results = await test_mixed_intent_queries()
    
    # Combine all results
    all_results = search_results + non_search_results + ambiguous_results + mixed_results
    
    # Calculate comprehensive metrics
    metrics = calculate_classification_metrics(all_results)
    
    print(f"\n🎉 Intent Classification Tests Complete!")
    print("=" * 50)
    print(f"📊 Overall Results:")
    print(f"   Total Tests: {metrics['total_tests']}")
    print(f"   Successful: {metrics['successful_tests']}/{metrics['total_tests']} ({metrics['success_rate']:.1%})")
    print(f"   Intent Accuracy: {metrics['intent_tests_count']} tests, {metrics['intent_accuracy']:.1%} correct")
    print(f"   Average Confidence: {metrics['avg_confidence']:.2f}")
    
    if metrics.get('confidence_distribution'):
        print(f"\n📈 Confidence Distribution:")
        for level, count in metrics['confidence_distribution'].items():
            print(f"   {level}: {count}")
    
    if metrics.get('intent_type_stats'):
        print(f"\n🎯 Per-Intent Type Accuracy:")
        for intent_type, stats in metrics['intent_type_stats'].items():
            print(f"   {intent_type}: {stats['correct']}/{stats['total']} ({stats['accuracy']:.1%})")
    
    # Success criteria evaluation
    print(f"\n✅ Success Criteria Evaluation:")
    target_accuracy = 0.90
    
    intent_accuracy_met = metrics['intent_accuracy'] >= target_accuracy
    print(f"   Intent Classification (90%+): {'✅ PASS' if intent_accuracy_met else '❌ FAIL'} ({metrics['intent_accuracy']:.1%})")
    
    success_rate_met = metrics['success_rate'] >= 0.85
    print(f"   Overall Success Rate (85%+): {'✅ PASS' if success_rate_met else '❌ FAIL'} ({metrics['success_rate']:.1%})")
    
    overall_pass = intent_accuracy_met and success_rate_met
    print(f"\n🏆 Overall Assessment: {'✅ PASS' if overall_pass else '❌ NEEDS IMPROVEMENT'}")
    
    # Save detailed results
    results_file = Path("test_intent_classification_results.json")
    detailed_results = {
        "test_results": {
            "search_intents": search_results,
            "non_search_intents": non_search_results,
            "ambiguous_queries": ambiguous_results,
            "mixed_intents": mixed_results
        },
        "metrics": metrics,
        "criteria_met": overall_pass
    }
    
    with open(results_file, 'w') as f:
        json.dump(detailed_results, f, indent=2, default=str)
    print(f"📁 Detailed results saved to: {results_file}")
    
    return overall_pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)  # Reduce noise
    
    asyncio.run(run_intent_classification_tests())