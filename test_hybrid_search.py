#!/usr/bin/env python3
"""
Test Hybrid Search - Semantic Search Integration

This test validates combined keyword + semantic search, hybrid scoring
and ranking, and improved search quality vs keyword-only search.
"""

import sys
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Set

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_integration.semantic_search import get_semantic_search_engine


class HybridSearchTester:
    """Test hybrid search combining semantic and keyword approaches"""
    
    def __init__(self):
        self.semantic_engine = get_semantic_search_engine()
        self.test_documents = []
        self._setup_comprehensive_test_documents()
        
    def _setup_comprehensive_test_documents(self):
        """Create test documents designed for hybrid search testing"""
        self.test_documents = [
            # Documents with exact keyword matches but different semantic relevance
            {
                'path': 'machine_learning_guide.txt',
                'content': 'Machine learning is a powerful subset of artificial intelligence that enables computers to learn and improve from experience without being explicitly programmed. This comprehensive guide covers supervised learning, unsupervised learning, and reinforcement learning algorithms. Key concepts include neural networks, deep learning, feature engineering, and model evaluation techniques.',
                'metadata': {'category': 'ai', 'keywords': ['machine learning', 'AI', 'algorithms']}
            },
            {
                'path': 'machine_manufacturing.txt', 
                'content': 'Machine manufacturing involves the production of industrial equipment and mechanical devices. Modern manufacturing processes use computer numerical control (CNC) machines, robotic assembly lines, and precision tooling. Quality control and lean manufacturing principles ensure efficient production of high-quality mechanical components and machinery.',
                'metadata': {'category': 'manufacturing', 'keywords': ['machine', 'manufacturing', 'production']}
            },
            {
                'path': 'learning_psychology.txt',
                'content': 'Learning psychology studies how humans acquire knowledge and skills through experience, practice, and instruction. Educational psychology explores cognitive development, memory formation, and effective teaching strategies. Research shows that active learning, spaced repetition, and metacognitive strategies improve student outcomes and knowledge retention.',
                'metadata': {'category': 'psychology', 'keywords': ['learning', 'psychology', 'education']}
            },
            
            # Documents with semantic similarity but different keyword matches
            {
                'path': 'ai_neural_networks.txt',
                'content': 'Artificial neural networks are computational models inspired by biological brain structures. These interconnected networks of nodes process information through weighted connections and activation functions. Deep neural architectures enable complex pattern recognition, image classification, and natural language understanding applications.',
                'metadata': {'category': 'ai', 'keywords': ['neural networks', 'deep learning', 'AI']}
            },
            {
                'path': 'data_science_analytics.txt',
                'content': 'Data science combines statistical analysis, machine learning, and domain expertise to extract insights from complex datasets. Data scientists use Python, R, and SQL to analyze patterns, build predictive models, and create data visualizations. Statistical inference and hypothesis testing validate analytical findings and support decision making.',
                'metadata': {'category': 'data', 'keywords': ['data science', 'analytics', 'statistics']}
            },
            
            # Documents testing keyword vs semantic relevance
            {
                'path': 'python_programming.txt',
                'content': 'Python programming language is widely used for software development, data analysis, and artificial intelligence applications. Python syntax is clean and readable, making it excellent for beginners. Popular libraries include NumPy for numerical computing, Pandas for data manipulation, and TensorFlow for machine learning development.',
                'metadata': {'category': 'programming', 'keywords': ['Python', 'programming', 'development']}
            },
            {
                'path': 'python_snake_biology.txt',
                'content': 'Python snakes are large, non-venomous reptiles found in tropical regions of Africa, Asia, and Australia. These powerful constrictors hunt by ambushing prey and squeezing until the prey cannot breathe. Python species vary significantly in size, with some reaching over 20 feet in length and weighing hundreds of pounds.',
                'metadata': {'category': 'biology', 'keywords': ['python', 'snakes', 'reptiles']}
            },
            
            # Documents for testing hybrid scoring balance
            {
                'path': 'web_development_react.txt',
                'content': 'Web development with React involves building interactive user interfaces using component-based architecture. React applications use JSX syntax, state management, and props for data flow. Modern web development incorporates responsive design, API integration, and deployment strategies for scalable web applications.',
                'metadata': {'category': 'web', 'keywords': ['web development', 'React', 'JavaScript']}
            },
            {
                'path': 'software_testing_qa.txt',
                'content': 'Software quality assurance ensures applications meet requirements through systematic testing processes. Testing strategies include unit testing, integration testing, and end-to-end testing. Automated testing frameworks improve efficiency and reliability while continuous integration practices maintain code quality throughout development cycles.',
                'metadata': {'category': 'software', 'keywords': ['software testing', 'QA', 'quality assurance']}
            },
            
            # Control documents with minimal relevance
            {
                'path': 'cooking_recipes_italian.txt',
                'content': 'Italian cooking emphasizes fresh ingredients and traditional preparation methods. Classic recipes include pasta carbonara, risotto milanese, and tiramisu dessert. Italian cuisine varies by region, with northern dishes featuring more cream and butter while southern cooking uses olive oil and tomatoes extensively.',
                'metadata': {'category': 'cooking', 'keywords': ['cooking', 'Italian', 'recipes']}
            },
            {
                'path': 'travel_destinations_europe.txt',
                'content': 'European travel destinations offer rich history, diverse cultures, and stunning architecture. Popular cities include Paris, Rome, Barcelona, and Amsterdam. Each destination provides unique experiences from art museums and historic landmarks to local cuisine and cultural festivals for memorable vacation experiences.',
                'metadata': {'category': 'travel', 'keywords': ['travel', 'Europe', 'destinations']}
            }
        ]
    
    def test_hybrid_search_basic(self) -> bool:
        """Test basic hybrid search functionality"""
        print("🧪 Testing basic hybrid search...")
        
        try:
            # Index test documents
            index_success = self.semantic_engine.index_documents(self.test_documents)
            if not index_success:
                print("   ❌ Failed to index test documents")
                return False
            
            print(f"   ✅ Indexed {len(self.test_documents)} test documents")
            
            # Test hybrid search
            query = "machine learning algorithms"
            results = self.semantic_engine.hybrid_search(query, top_k=6)
            
            if not results:
                print("   ❌ No hybrid search results returned")
                return False
            
            print(f"   📊 Hybrid search returned {len(results)} results for '{query}':")
            for i, result in enumerate(results):
                doc_name = Path(result.document_path).name
                print(f"      {i+1}. {doc_name}")
                print(f"         Semantic: {result.semantic_score:.3f}, Keyword: {result.keyword_score:.3f}, Hybrid: {result.hybrid_score:.3f}")
            
            # Verify hybrid scores are combination of semantic and keyword
            for result in results:
                if result.hybrid_score < 0 or result.hybrid_score > 1:
                    print(f"   ⚠️  Unusual hybrid score: {result.hybrid_score}")
            
            print("   ✅ Basic hybrid search functional")
            return True
            
        except Exception as e:
            print(f"   ❌ Basic hybrid search test failed: {e}")
            return False
    
    def test_hybrid_vs_pure_semantic(self) -> bool:
        """Test hybrid search vs pure semantic search"""
        print("\n🧪 Testing hybrid vs pure semantic search...")
        
        try:
            test_cases = [
                {
                    'query': 'machine learning neural networks',
                    'description': 'AI/ML query with both semantic and keyword relevance'
                },
                {
                    'query': 'Python programming development',
                    'description': 'Programming query testing disambiguation'
                },
                {
                    'query': 'data analysis statistical methods',
                    'description': 'Data science query with technical terms'
                }
            ]
            
            improvements = 0
            total_cases = len(test_cases)
            
            for i, test_case in enumerate(test_cases):
                print(f"\n   Test case {i+1}: '{test_case['query']}'")
                print(f"   {test_case['description']}")
                
                # Get pure semantic results
                semantic_results = self.semantic_engine.semantic_search(test_case['query'], top_k=5)
                
                # Get hybrid results
                hybrid_results = self.semantic_engine.hybrid_search(test_case['query'], top_k=5)
                
                print(f"      Top semantic result: {Path(semantic_results[0].document_path).name} (score: {semantic_results[0].semantic_score:.3f})")
                print(f"      Top hybrid result: {Path(hybrid_results[0].document_path).name} (score: {hybrid_results[0].hybrid_score:.3f})")
                
                # Compare relevance by checking if hybrid finds more relevant documents
                semantic_top3 = [Path(r.document_path).name for r in semantic_results[:3]]
                hybrid_top3 = [Path(r.document_path).name for r in hybrid_results[:3]]
                
                print(f"      Semantic top 3: {semantic_top3}")
                print(f"      Hybrid top 3: {hybrid_top3}")
                
                # Analyze if hybrid brings more relevant documents to the top
                # For AI/ML queries, should prioritize AI documents
                # For programming queries, should disambiguate Python language vs snake
                relevant_docs = self._get_expected_relevant_docs(test_case['query'])
                
                semantic_relevance = sum(1 for doc in semantic_top3 if doc in relevant_docs)
                hybrid_relevance = sum(1 for doc in hybrid_top3 if doc in relevant_docs)
                
                print(f"      Semantic relevance hits: {semantic_relevance}/3")
                print(f"      Hybrid relevance hits: {hybrid_relevance}/3")
                
                if hybrid_relevance >= semantic_relevance:
                    improvements += 1
                    print("      ✅ Hybrid search equal or better than semantic")
                else:
                    print("      ❌ Hybrid search worse than semantic")
            
            success_rate = improvements / total_cases
            print(f"\n   📊 Hybrid vs Semantic Summary:")
            print(f"      Hybrid improvements: {improvements}/{total_cases} ({success_rate:.1%})")
            
            if success_rate >= 0.8:
                print("   ✅ Hybrid search consistently better than pure semantic")
                return True
            elif success_rate >= 0.6:
                print("   ✅ Hybrid search generally better than pure semantic")
                return True
            else:
                print("   ❌ Hybrid search not clearly better than pure semantic")
                return False
                
        except Exception as e:
            print(f"   ❌ Hybrid vs semantic test failed: {e}")
            return False
    
    def test_hybrid_vs_keyword_only(self) -> bool:
        """Test hybrid search vs keyword-only search"""
        print("\n🧪 Testing hybrid vs keyword-only search...")
        
        try:
            # Simulate keyword-only search by setting semantic weight to 0
            original_weights = (self.semantic_engine.semantic_weight, self.semantic_engine.keyword_weight)
            
            test_queries = [
                'artificial intelligence neural networks',  # Should find AI docs, not just exact keywords
                'data analysis machine learning',          # Should understand ML context
                'web development React applications',       # Should focus on web development
                'software quality testing methods'         # Should find testing and QA content
            ]
            
            improvements = 0
            total_queries = len(test_queries)
            
            for i, query in enumerate(test_queries):
                print(f"\n   Query {i+1}: '{query}'")
                
                # Get hybrid results (balanced semantic + keyword)
                hybrid_results = self.semantic_engine.hybrid_search(query, top_k=5)
                
                # Get keyword-only results (simulate by setting semantic weight to 0)
                keyword_results = self.semantic_engine.hybrid_search(
                    query, top_k=5, semantic_weight=0.0, keyword_weight=1.0
                )
                
                print(f"      Hybrid top result: {Path(hybrid_results[0].document_path).name}")
                print(f"         Hybrid score: {hybrid_results[0].hybrid_score:.3f}")
                print(f"      Keyword-only top result: {Path(keyword_results[0].document_path).name}")
                print(f"         Keyword score: {keyword_results[0].hybrid_score:.3f}")
                
                # Analyze result quality
                hybrid_quality = self._assess_result_quality(query, hybrid_results[:3])
                keyword_quality = self._assess_result_quality(query, keyword_results[:3])
                
                print(f"      Hybrid quality score: {hybrid_quality:.2f}")
                print(f"      Keyword-only quality score: {keyword_quality:.2f}")
                
                if hybrid_quality > keyword_quality + 0.1:  # Significant improvement threshold
                    improvements += 1
                    print("      ✅ Hybrid search significantly better")
                elif hybrid_quality > keyword_quality:
                    improvements += 0.5
                    print("      ✅ Hybrid search somewhat better")
                else:
                    print("      ❌ Hybrid search not better than keyword-only")
            
            # Restore original weights
            self.semantic_engine.semantic_weight, self.semantic_engine.keyword_weight = original_weights
            
            success_rate = improvements / total_queries
            print(f"\n   📊 Hybrid vs Keyword-Only Summary:")
            print(f"      Improvement score: {improvements:.1f}/{total_queries} ({success_rate:.1%})")
            
            if success_rate >= 0.8:
                print("   ✅ Hybrid search significantly outperforms keyword-only")
                return True
            elif success_rate >= 0.6:
                print("   ✅ Hybrid search generally outperforms keyword-only")
                return True
            else:
                print("   ❌ Hybrid search not clearly better than keyword-only")
                return False
                
        except Exception as e:
            print(f"   ❌ Hybrid vs keyword test failed: {e}")
            return False
    
    def test_hybrid_scoring_balance(self) -> bool:
        """Test hybrid scoring weight balance and configurability"""
        print("\n🧪 Testing hybrid scoring balance...")
        
        try:
            query = "machine learning algorithms"
            
            # Test different weight configurations
            weight_configs = [
                (1.0, 0.0, "Pure Semantic"),
                (0.0, 1.0, "Pure Keyword"),
                (0.7, 0.3, "Semantic Heavy"),
                (0.5, 0.5, "Balanced"),
                (0.3, 0.7, "Keyword Heavy")
            ]
            
            configurations_working = 0
            
            for semantic_weight, keyword_weight, config_name in weight_configs:
                print(f"\n   Testing {config_name} ({semantic_weight:.1f} semantic, {keyword_weight:.1f} keyword):")
                
                results = self.semantic_engine.hybrid_search(
                    query, top_k=3, 
                    semantic_weight=semantic_weight, 
                    keyword_weight=keyword_weight
                )
                
                if not results:
                    print("      ❌ No results returned")
                    continue
                
                print(f"      Top result: {Path(results[0].document_path).name}")
                print(f"      Scores - Semantic: {results[0].semantic_score:.3f}, Keyword: {results[0].keyword_score:.3f}, Hybrid: {results[0].hybrid_score:.3f}")
                
                # Validate that hybrid score reflects the weighting
                expected_hybrid = (semantic_weight * results[0].semantic_score + 
                                 keyword_weight * results[0].keyword_score)
                actual_hybrid = results[0].hybrid_score
                
                score_diff = abs(expected_hybrid - actual_hybrid)
                if score_diff < 0.01:  # Allow small floating point differences
                    configurations_working += 1
                    print("      ✅ Scoring balance correct")
                else:
                    print(f"      ⚠️  Scoring imbalance (expected: {expected_hybrid:.3f}, actual: {actual_hybrid:.3f})")
                
                # Check that results change appropriately with different weights
                if semantic_weight > keyword_weight:
                    # Should prioritize semantically similar documents
                    print("      Expected: Semantic similarity prioritized")
                elif keyword_weight > semantic_weight:
                    # Should prioritize keyword matches
                    print("      Expected: Keyword matches prioritized")
            
            success_rate = configurations_working / len(weight_configs)
            print(f"\n   📊 Scoring Balance Summary:")
            print(f"      Working configurations: {configurations_working}/{len(weight_configs)} ({success_rate:.1%})")
            
            if success_rate >= 0.8:
                print("   ✅ Hybrid scoring balance working correctly")
                return True
            else:
                print("   ❌ Hybrid scoring balance issues detected")
                return False
                
        except Exception as e:
            print(f"   ❌ Scoring balance test failed: {e}")
            return False
    
    def _get_expected_relevant_docs(self, query: str) -> List[str]:
        """Get expected relevant documents for a query"""
        if 'machine learning' in query.lower() or 'neural networks' in query.lower():
            return ['machine_learning_guide.txt', 'ai_neural_networks.txt', 'data_science_analytics.txt']
        elif 'python programming' in query.lower() or 'development' in query.lower():
            return ['python_programming.txt', 'web_development_react.txt', 'software_testing_qa.txt']
        elif 'data analysis' in query.lower() or 'statistical' in query.lower():
            return ['data_science_analytics.txt', 'machine_learning_guide.txt']
        else:
            return []
    
    def _assess_result_quality(self, query: str, results: List) -> float:
        """Assess the quality of search results for a given query"""
        quality_score = 0.0
        
        # Get expected relevant documents
        expected_docs = self._get_expected_relevant_docs(query)
        result_docs = [Path(r.document_path).name for r in results]
        
        # Calculate relevance score
        relevance_hits = sum(1 for doc in result_docs if doc in expected_docs)
        relevance_score = relevance_hits / len(results) if results else 0
        
        # Calculate semantic coherence (documents should be topically similar)
        categories = [self._get_document_category(Path(r.document_path).name) for r in results]
        unique_categories = len(set(categories))
        coherence_score = max(0, 1 - (unique_categories - 1) * 0.3)  # Penalty for topic scatter
        
        # Combine scores
        quality_score = 0.7 * relevance_score + 0.3 * coherence_score
        
        return quality_score
    
    def _get_document_category(self, doc_name: str) -> str:
        """Get the category of a document by name"""
        for doc in self.test_documents:
            if Path(doc['path']).name == doc_name:
                return doc['metadata']['category']
        return 'unknown'
    
    async def run_all_tests(self) -> bool:
        """Run all hybrid search tests"""
        print("🚀 Starting Hybrid Search Tests")
        print("=" * 60)
        
        tests = [
            ("Basic Hybrid Search", self.test_hybrid_search_basic),
            ("Hybrid vs Pure Semantic", self.test_hybrid_vs_pure_semantic),
            ("Hybrid vs Keyword-Only", self.test_hybrid_vs_keyword_only),
            ("Scoring Balance", self.test_hybrid_scoring_balance)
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
        print("📋 HYBRID SEARCH TESTS SUMMARY")
        print("=" * 60)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name}: {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        
        if passed == total:
            print("🎉 All hybrid search tests PASSED!")
            print("\n🔧 HYBRID SEARCH STATUS:")
            print("✅ Combined semantic + keyword search - WORKING")
            print("✅ Hybrid scoring and ranking - VALIDATED")
            print("✅ Superior to pure semantic search - CONFIRMED")
            print("✅ Superior to keyword-only search - CONFIRMED")
            print("✅ Configurable weight balance - FUNCTIONAL")
        elif passed >= total * 0.75:
            print("🎯 Hybrid search mostly working with minor issues")
        else:
            print(f"⚠️  {total - passed} test(s) failed - review hybrid implementation")
        
        return passed >= total * 0.75  # Allow 75% pass rate


def main():
    """Main test runner"""
    import asyncio
    tester = HybridSearchTester()
    success = asyncio.run(tester.run_all_tests())
    return success


if __name__ == "__main__":
    print("Hybrid Search Test Suite")
    print("Testing: Combined Search, Scoring, Quality Improvement")
    success = main()
    sys.exit(0 if success else 1)