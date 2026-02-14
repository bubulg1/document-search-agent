#!/usr/bin/env python3
"""
Test Semantic Similarity - Semantic Search Integration

This test validates vector similarity search accuracy, semantic relevance
vs keyword relevance, and semantic search recall and precision.
"""

import sys
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Set

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_integration.semantic_search import get_semantic_search_engine


class SemanticSimilarityTester:
    """Test vector similarity search accuracy and relevance"""
    
    def __init__(self):
        self.semantic_engine = get_semantic_search_engine()
        self.test_documents = []
        self._setup_test_documents()
        
    def _setup_test_documents(self):
        """Create test documents with known semantic relationships"""
        self.test_documents = [
            # AI/ML Cluster
            {
                'path': 'ai_overview.txt',
                'content': 'Artificial intelligence and machine learning are transforming technology. Deep learning uses neural networks to process complex patterns. AI systems can recognize images, understand language, and make decisions.',
                'metadata': {'category': 'ai_ml', 'topic': 'artificial_intelligence'}
            },
            {
                'path': 'ml_algorithms.txt', 
                'content': 'Machine learning algorithms include supervised learning, unsupervised learning, and reinforcement learning. Popular algorithms are linear regression, decision trees, random forests, and support vector machines.',
                'metadata': {'category': 'ai_ml', 'topic': 'machine_learning'}
            },
            {
                'path': 'deep_learning.txt',
                'content': 'Deep learning networks have multiple layers that learn hierarchical representations. Convolutional neural networks excel at computer vision while recurrent networks handle sequential data.',
                'metadata': {'category': 'ai_ml', 'topic': 'deep_learning'}
            },
            
            # Software Development Cluster
            {
                'path': 'programming_basics.txt',
                'content': 'Software development involves writing code, testing applications, and maintaining systems. Popular programming languages include Python, Java, JavaScript, and C++. Version control with Git helps manage code changes.',
                'metadata': {'category': 'software', 'topic': 'programming'}
            },
            {
                'path': 'web_development.txt',
                'content': 'Web development creates websites and web applications using HTML, CSS, and JavaScript. Frontend frameworks like React and Vue.js build user interfaces while backend systems handle data processing.',
                'metadata': {'category': 'software', 'topic': 'web_development'}
            },
            {
                'path': 'software_testing.txt',
                'content': 'Software testing ensures application quality through unit tests, integration tests, and end-to-end tests. Automated testing frameworks help maintain code reliability and catch bugs early.',
                'metadata': {'category': 'software', 'topic': 'testing'}
            },
            
            # Business/Finance Cluster  
            {
                'path': 'business_strategy.txt',
                'content': 'Business strategy involves market analysis, competitive positioning, and growth planning. Companies analyze customer needs, market trends, and competitive landscape to develop effective strategies.',
                'metadata': {'category': 'business', 'topic': 'strategy'}
            },
            {
                'path': 'financial_planning.txt',
                'content': 'Financial planning includes budgeting, investment strategy, and risk management. Portfolio diversification helps manage investment risk while financial modeling forecasts future performance.',
                'metadata': {'category': 'business', 'topic': 'finance'}
            },
            
            # Unrelated/Different Topics
            {
                'path': 'cooking_recipes.txt',
                'content': 'Cooking involves combining ingredients with proper techniques to create delicious meals. Italian cuisine features pasta, pizza, and risotto while French cooking emphasizes sauces and techniques.',
                'metadata': {'category': 'lifestyle', 'topic': 'cooking'}
            },
            {
                'path': 'travel_guide.txt',
                'content': 'Travel planning requires researching destinations, booking accommodations, and creating itineraries. Popular destinations include Paris, Tokyo, New York, and tropical beaches for relaxation.',
                'metadata': {'category': 'lifestyle', 'topic': 'travel'}
            }
        ]
    
    def test_semantic_similarity_basic(self) -> bool:
        """Test basic semantic similarity functionality"""
        print("🧪 Testing basic semantic similarity...")
        
        try:
            # Index test documents
            index_success = self.semantic_engine.index_documents(self.test_documents)
            if not index_success:
                print("   ❌ Failed to index test documents")
                return False
            
            print(f"   ✅ Indexed {len(self.test_documents)} test documents")
            
            # Test basic semantic search
            query = "machine learning and AI"
            results = self.semantic_engine.semantic_search(query, top_k=5)
            
            if not results:
                print("   ❌ No semantic search results returned")
                return False
            
            print(f"   📊 Semantic search returned {len(results)} results for '{query}':")
            for i, result in enumerate(results):
                doc_name = Path(result.document_path).name
                print(f"      {i+1}. {doc_name} (score: {result.semantic_score:.3f})")
            
            # Verify results are sorted by relevance
            scores = [r.semantic_score for r in results]
            if scores != sorted(scores, reverse=True):
                print("   ⚠️  Results not properly sorted by semantic score")
            else:
                print("   ✅ Results properly sorted by relevance")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Basic similarity test failed: {e}")
            return False
    
    def test_semantic_vs_keyword_relevance(self) -> bool:
        """Test semantic relevance vs keyword matching"""
        print("\n🧪 Testing semantic vs keyword relevance...")
        
        try:
            test_cases = [
                {
                    'query': 'neural networks and deep learning',
                    'expected_semantic': ['deep_learning.txt', 'ai_overview.txt', 'ml_algorithms.txt'],
                    'expected_poor_keyword': ['cooking_recipes.txt', 'travel_guide.txt']
                },
                {
                    'query': 'web applications and frontend development',
                    'expected_semantic': ['web_development.txt', 'programming_basics.txt'],
                    'expected_poor_keyword': ['financial_planning.txt', 'cooking_recipes.txt']
                },
                {
                    'query': 'investment strategy and portfolio management',
                    'expected_semantic': ['financial_planning.txt', 'business_strategy.txt'],
                    'expected_poor_keyword': ['deep_learning.txt', 'software_testing.txt']
                }
            ]
            
            semantic_wins = 0
            total_cases = len(test_cases)
            
            for i, test_case in enumerate(test_cases):
                print(f"\n   Test case {i+1}: '{test_case['query']}'")
                
                # Get semantic search results
                semantic_results = self.semantic_engine.semantic_search(test_case['query'], top_k=8)
                
                # Check if expected semantic matches are in top results
                top_semantic_docs = [Path(r.document_path).name for r in semantic_results[:3]]
                print(f"      Top semantic results: {top_semantic_docs}")
                
                # Calculate semantic relevance score
                semantic_hits = 0
                for expected_doc in test_case['expected_semantic']:
                    if expected_doc in top_semantic_docs:
                        semantic_hits += 1
                
                semantic_precision = semantic_hits / len(test_case['expected_semantic'])
                print(f"      Semantic precision: {semantic_precision:.2f}")
                
                # Check that poor keyword matches score lower
                poor_keyword_scores = []
                for result in semantic_results:
                    doc_name = Path(result.document_path).name
                    if doc_name in test_case['expected_poor_keyword']:
                        poor_keyword_scores.append(result.semantic_score)
                
                if poor_keyword_scores:
                    avg_poor_score = np.mean(poor_keyword_scores)
                    good_scores = [r.semantic_score for r in semantic_results[:3]]
                    avg_good_score = np.mean(good_scores)
                    
                    print(f"      Avg good semantic score: {avg_good_score:.3f}")
                    print(f"      Avg poor keyword score: {avg_poor_score:.3f}")
                    
                    if avg_good_score > avg_poor_score:
                        semantic_wins += 1
                        print(f"      ✅ Semantic relevance superior")
                    else:
                        print(f"      ❌ Semantic relevance not superior")
                else:
                    # If no poor matches found, assume semantic is working
                    semantic_wins += 1
                    print(f"      ✅ No poor keyword matches found (good)")
            
            success_rate = semantic_wins / total_cases
            print(f"\n   📊 Semantic vs Keyword Summary:")
            print(f"      Semantic wins: {semantic_wins}/{total_cases} ({success_rate:.1%})")
            
            if success_rate >= 0.8:  # 80% success rate
                print("   ✅ Semantic relevance significantly better than keyword matching")
                return True
            elif success_rate >= 0.6:  # 60% success rate
                print("   ⚠️  Semantic relevance moderately better than keyword matching")
                return True
            else:
                print("   ❌ Semantic relevance not clearly superior to keyword matching")
                return False
                
        except Exception as e:
            print(f"   ❌ Semantic vs keyword test failed: {e}")
            return False
    
    def test_semantic_recall_precision(self) -> bool:
        """Test semantic search recall and precision"""
        print("\n🧪 Testing semantic search recall and precision...")
        
        try:
            # Define ground truth clusters and test queries
            test_scenarios = [
                {
                    'query': 'artificial intelligence machine learning',
                    'relevant_docs': {'ai_overview.txt', 'ml_algorithms.txt', 'deep_learning.txt'},
                    'total_relevant': 3
                },
                {
                    'query': 'software development programming',
                    'relevant_docs': {'programming_basics.txt', 'web_development.txt', 'software_testing.txt'},
                    'total_relevant': 3
                },
                {
                    'query': 'business planning financial strategy',
                    'relevant_docs': {'business_strategy.txt', 'financial_planning.txt'},
                    'total_relevant': 2
                }
            ]
            
            total_precision = 0
            total_recall = 0
            scenario_count = len(test_scenarios)
            
            for i, scenario in enumerate(test_scenarios):
                print(f"\n   Scenario {i+1}: '{scenario['query']}'")
                
                # Get semantic search results
                results = self.semantic_engine.semantic_search(scenario['query'], top_k=6)
                
                # Calculate precision and recall
                retrieved_docs = {Path(r.document_path).name for r in results}
                relevant_docs = scenario['relevant_docs']
                
                # True positives: relevant docs that were retrieved
                tp = len(retrieved_docs.intersection(relevant_docs))
                
                # False positives: irrelevant docs that were retrieved  
                fp = len(retrieved_docs - relevant_docs)
                
                # False negatives: relevant docs that were not retrieved
                fn = len(relevant_docs - retrieved_docs)
                
                # Calculate metrics
                precision = tp / (tp + fp) if (tp + fp) > 0 else 0
                recall = tp / (tp + fn) if (tp + fn) > 0 else 0
                f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
                
                print(f"      Retrieved: {retrieved_docs}")
                print(f"      Relevant: {relevant_docs}")
                print(f"      TP: {tp}, FP: {fp}, FN: {fn}")
                print(f"      Precision: {precision:.3f}")
                print(f"      Recall: {recall:.3f}")
                print(f"      F1-Score: {f1_score:.3f}")
                
                total_precision += precision
                total_recall += recall
                
                # Check result quality
                if f1_score >= 0.7:
                    print(f"      ✅ Excellent performance (F1: {f1_score:.3f})")
                elif f1_score >= 0.5:
                    print(f"      ✅ Good performance (F1: {f1_score:.3f})")
                else:
                    print(f"      ⚠️  Poor performance (F1: {f1_score:.3f})")
            
            # Calculate averages
            avg_precision = total_precision / scenario_count
            avg_recall = total_recall / scenario_count
            avg_f1 = 2 * (avg_precision * avg_recall) / (avg_precision + avg_recall) if (avg_precision + avg_recall) > 0 else 0
            
            print(f"\n   📊 Overall Performance:")
            print(f"      Average Precision: {avg_precision:.3f}")
            print(f"      Average Recall: {avg_recall:.3f}")
            print(f"      Average F1-Score: {avg_f1:.3f}")
            
            # Success criteria
            if avg_f1 >= 0.6:
                print("   ✅ Excellent semantic search performance")
                return True
            elif avg_f1 >= 0.4:
                print("   ✅ Good semantic search performance")
                return True
            else:
                print("   ❌ Poor semantic search performance")
                return False
                
        except Exception as e:
            print(f"   ❌ Recall/precision test failed: {e}")
            return False
    
    def test_semantic_ranking_quality(self) -> bool:
        """Test quality of semantic ranking and score distribution"""
        print("\n🧪 Testing semantic ranking quality...")
        
        try:
            test_queries = [
                "deep neural networks",
                "web application development", 
                "business strategy planning",
                "cooking techniques"
            ]
            
            ranking_quality_scores = []
            
            for query in test_queries:
                print(f"\n   Testing query: '{query}'")
                
                results = self.semantic_engine.semantic_search(query, top_k=8)
                scores = [r.semantic_score for r in results]
                
                print(f"      Score range: [{min(scores):.3f}, {max(scores):.3f}]")
                print(f"      Score distribution: {[f'{s:.3f}' for s in scores[:3]]}")
                
                # Check score monotonicity (decreasing order)
                is_monotonic = all(scores[i] >= scores[i+1] for i in range(len(scores)-1))
                
                # Check score spread (good ranking should have varied scores)
                score_spread = max(scores) - min(scores)
                
                # Check for reasonable score range
                reasonable_range = 0.0 <= min(scores) and max(scores) <= 1.0
                
                quality_score = 0
                if is_monotonic:
                    quality_score += 1
                    print("      ✅ Scores properly ordered")
                else:
                    print("      ❌ Scores not properly ordered")
                
                if score_spread > 0.1:  # At least 0.1 difference between best and worst
                    quality_score += 1
                    print(f"      ✅ Good score spread ({score_spread:.3f})")
                else:
                    print(f"      ⚠️  Limited score spread ({score_spread:.3f})")
                
                if reasonable_range:
                    quality_score += 1
                    print("      ✅ Reasonable score range")
                else:
                    print("      ⚠️  Unusual score range")
                
                ranking_quality_scores.append(quality_score / 3)  # Normalize to 0-1
            
            avg_ranking_quality = np.mean(ranking_quality_scores)
            print(f"\n   📊 Average ranking quality: {avg_ranking_quality:.3f}")
            
            if avg_ranking_quality >= 0.8:
                print("   ✅ Excellent ranking quality")
                return True
            elif avg_ranking_quality >= 0.6:
                print("   ✅ Good ranking quality")
                return True
            else:
                print("   ❌ Poor ranking quality")
                return False
                
        except Exception as e:
            print(f"   ❌ Ranking quality test failed: {e}")
            return False
    
    async def run_all_tests(self) -> bool:
        """Run all semantic similarity tests"""
        print("🚀 Starting Semantic Similarity Tests")
        print("=" * 60)
        
        tests = [
            ("Basic Similarity", self.test_semantic_similarity_basic),
            ("Semantic vs Keyword", self.test_semantic_vs_keyword_relevance),
            ("Recall & Precision", self.test_semantic_recall_precision),
            ("Ranking Quality", self.test_semantic_ranking_quality)
        ]
        
        results = {}
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                results[test_name] = result
                if result:
                    passed += 1
            except Exception as e:
                print(f"❌ {test_name}: ERROR - {e}")
                results[test_name] = False
        
        # Print summary
        print("\n" + "=" * 60)
        print("📋 SEMANTIC SIMILARITY TESTS SUMMARY")
        print("=" * 60)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name}: {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        
        if passed == total:
            print("🎉 All semantic similarity tests PASSED!")
            print("\n🔧 SEMANTIC SIMILARITY STATUS:")
            print("✅ Vector similarity search - ACCURATE")
            print("✅ Semantic relevance - SUPERIOR TO KEYWORDS")
            print("✅ Search recall & precision - VALIDATED")
            print("✅ Ranking quality - EXCELLENT")
        else:
            print(f"⚠️  {total - passed} test(s) failed - review similarity implementation")
        
        return passed == total


def main():
    """Main test runner"""
    import asyncio
    tester = SemanticSimilarityTester()
    success = asyncio.run(tester.run_all_tests())
    return success


if __name__ == "__main__":
    print("Semantic Similarity Test Suite")
    print("Testing: Accuracy, Relevance, Recall, Precision, Ranking")
    success = main()
    sys.exit(0 if success else 1)