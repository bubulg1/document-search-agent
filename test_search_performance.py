#!/usr/bin/env python3
"""
Test Search Performance - Semantic Search Integration

This test validates search speed with semantic processing, memory usage
with embedding storage, and scalability with large document collections.
"""

import sys
import time
import psutil
import os
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Tuple

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_integration.semantic_search import get_semantic_search_engine


class SearchPerformanceTester:
    """Test semantic search performance and scalability"""
    
    def __init__(self):
        self.semantic_engine = get_semantic_search_engine()
        self.process = psutil.Process()
        self.test_documents = []
        self.temp_dir = None
        
    def _create_synthetic_documents(self, count: int) -> List[Dict]:
        """Create synthetic documents for performance testing"""
        document_templates = [
            # AI/ML templates
            "Artificial intelligence and machine learning are transforming technology across industries. Deep learning neural networks process complex patterns in data to recognize images, understand natural language, and make intelligent decisions. Modern AI systems use supervised learning, unsupervised learning, and reinforcement learning algorithms to solve challenging problems in computer vision, natural language processing, and robotics applications.",
            
            # Software Development templates  
            "Software development involves designing, coding, testing, and maintaining applications using programming languages like Python, Java, JavaScript, and C++. Modern development practices include agile methodology, continuous integration, version control with Git, and automated testing frameworks. Web development creates responsive user interfaces while backend systems handle data processing and API integration for scalable applications.",
            
            # Business templates
            "Business strategy and market analysis help companies identify growth opportunities and competitive advantages. Strategic planning involves market research, customer segmentation, financial forecasting, and risk assessment. Successful organizations use data analytics, key performance indicators, and business intelligence tools to make informed decisions and optimize operational efficiency.",
            
            # Science templates
            "Scientific research and data analysis advance our understanding of natural phenomena through hypothesis testing, experimental design, and statistical analysis. Researchers use advanced computational methods, data visualization, and peer review processes to validate findings and contribute to scientific knowledge in fields like biology, chemistry, physics, and environmental science.",
            
            # Technology templates
            "Technology innovation drives digital transformation through cloud computing, mobile applications, internet of things devices, and cybersecurity solutions. Modern infrastructure uses virtualization, containerization, and microservices architecture to deliver scalable and reliable systems. Emerging technologies like blockchain, quantum computing, and edge computing create new possibilities for innovation."
        ]
        
        documents = []
        for i in range(count):
            template_idx = i % len(document_templates)
            doc_id = str(i + 1).zfill(4)
            
            # Add variations to make documents unique
            variations = [
                f"Document {doc_id}: ",
                f"Advanced concepts in {['artificial intelligence', 'software engineering', 'business analytics', 'data science', 'cloud technology'][template_idx]} include ",
                f"Key applications and use cases for {['machine learning', 'web development', 'strategic planning', 'research methodology', 'digital systems'][template_idx]} encompass ",
                f"Industry best practices for {['AI development', 'software architecture', 'market analysis', 'scientific computing', 'technology implementation'][template_idx]} emphasize "
            ]
            
            variation = variations[i % len(variations)]
            content = variation + document_templates[template_idx]
            
            documents.append({
                'path': f'synthetic_doc_{doc_id}.txt',
                'content': content,
                'metadata': {
                    'doc_id': doc_id,
                    'template': template_idx,
                    'category': ['ai_ml', 'software', 'business', 'science', 'technology'][template_idx],
                    'size': len(content)
                }
            })
        
        return documents
    
    def test_indexing_performance(self) -> bool:
        """Test document indexing performance and speed"""
        print("🧪 Testing indexing performance...")
        
        try:
            # Test with different document collection sizes
            test_sizes = [10, 50, 100, 250]  # Start with reasonable sizes
            indexing_results = []
            
            for size in test_sizes:
                print(f"\n   Testing with {size} documents...")
                
                # Create synthetic documents
                docs = self._create_synthetic_documents(size)
                
                # Clear previous index to get clean measurements
                self.semantic_engine.clear_cache()
                
                # Measure memory before indexing
                memory_before = self.process.memory_info().rss / (1024 * 1024)  # MB
                
                # Time the indexing process
                start_time = time.time()
                success = self.semantic_engine.index_documents(docs)
                indexing_time = time.time() - start_time
                
                # Measure memory after indexing
                memory_after = self.process.memory_info().rss / (1024 * 1024)  # MB
                memory_used = memory_after - memory_before
                
                if not success:
                    print(f"   ❌ Failed to index {size} documents")
                    continue
                
                # Calculate performance metrics
                docs_per_second = size / indexing_time if indexing_time > 0 else 0
                time_per_doc = indexing_time / size if size > 0 else 0
                memory_per_doc = memory_used / size if size > 0 else 0
                
                print(f"      Indexing time: {indexing_time:.2f}s")
                print(f"      Documents/second: {docs_per_second:.1f}")
                print(f"      Time per document: {time_per_doc:.3f}s")
                print(f"      Memory used: {memory_used:.1f} MB")
                print(f"      Memory per document: {memory_per_doc:.2f} MB")
                
                indexing_results.append({
                    'size': size,
                    'time': indexing_time,
                    'docs_per_second': docs_per_second,
                    'memory_used': memory_used,
                    'memory_per_doc': memory_per_doc
                })
            
            # Analyze scaling characteristics
            if len(indexing_results) >= 2:
                print(f"\n   📊 Indexing Scaling Analysis:")
                
                # Check if performance degrades acceptably with size
                small_result = indexing_results[0]
                large_result = indexing_results[-1]
                
                time_scaling = large_result['time'] / small_result['time']
                size_scaling = large_result['size'] / small_result['size']
                efficiency_ratio = time_scaling / size_scaling
                
                print(f"      Size increased {size_scaling:.1f}x, time increased {time_scaling:.1f}x")
                print(f"      Efficiency ratio: {efficiency_ratio:.2f} (closer to 1.0 is better)")
                
                # Performance thresholds
                acceptable_docs_per_sec = 5.0  # At least 5 documents per second
                acceptable_memory_per_doc = 10.0  # At most 10 MB per document
                acceptable_efficiency = 2.0  # Time shouldn't scale more than 2x the size increase
                
                performance_score = 0
                latest_result = indexing_results[-1]
                
                if latest_result['docs_per_second'] >= acceptable_docs_per_sec:
                    performance_score += 1
                    print(f"      ✅ Good indexing speed ({latest_result['docs_per_second']:.1f} docs/sec)")
                else:
                    print(f"      ⚠️  Slow indexing speed ({latest_result['docs_per_second']:.1f} docs/sec)")
                
                if latest_result['memory_per_doc'] <= acceptable_memory_per_doc:
                    performance_score += 1
                    print(f"      ✅ Reasonable memory usage ({latest_result['memory_per_doc']:.1f} MB/doc)")
                else:
                    print(f"      ⚠️  High memory usage ({latest_result['memory_per_doc']:.1f} MB/doc)")
                
                if efficiency_ratio <= acceptable_efficiency:
                    performance_score += 1
                    print(f"      ✅ Good scaling efficiency ({efficiency_ratio:.2f})")
                else:
                    print(f"      ⚠️  Poor scaling efficiency ({efficiency_ratio:.2f})")
                
                return performance_score >= 2  # At least 2/3 criteria met
            
            return len(indexing_results) > 0
            
        except Exception as e:
            print(f"   ❌ Indexing performance test failed: {e}")
            return False
    
    def test_search_performance(self) -> bool:
        """Test search query performance and response time"""
        print("\n🧪 Testing search performance...")
        
        try:
            # Create a moderately sized test collection
            doc_count = 100
            print(f"   Creating {doc_count} test documents...")
            
            docs = self._create_synthetic_documents(doc_count)
            
            # Index documents
            print("   Indexing documents...")
            start_index = time.time()
            success = self.semantic_engine.index_documents(docs)
            index_time = time.time() - start_index
            
            if not success:
                print("   ❌ Failed to index documents for search test")
                return False
            
            print(f"   ✅ Indexed {doc_count} documents in {index_time:.2f}s")
            
            # Test queries with different types
            test_queries = [
                "machine learning neural networks",      # AI/ML query
                "web development programming languages",  # Software query  
                "business strategy market analysis",     # Business query
                "data science research methods",         # Science query
                "cloud computing technology solutions"   # Technology query
            ]
            
            search_times = {
                'semantic': [],
                'hybrid': []
            }
            
            print(f"\n   Testing {len(test_queries)} queries...")
            
            for i, query in enumerate(test_queries):
                print(f"      Query {i+1}: '{query}'")
                
                # Test semantic search performance
                start_time = time.time()
                semantic_results = self.semantic_engine.semantic_search(query, top_k=10)
                semantic_time = time.time() - start_time
                
                # Test hybrid search performance
                start_time = time.time()
                hybrid_results = self.semantic_engine.hybrid_search(query, top_k=10)
                hybrid_time = time.time() - start_time
                
                search_times['semantic'].append(semantic_time)
                search_times['hybrid'].append(hybrid_time)
                
                print(f"         Semantic: {semantic_time:.3f}s ({len(semantic_results)} results)")
                print(f"         Hybrid: {hybrid_time:.3f}s ({len(hybrid_results)} results)")
            
            # Analyze search performance
            avg_semantic_time = sum(search_times['semantic']) / len(search_times['semantic'])
            avg_hybrid_time = sum(search_times['hybrid']) / len(search_times['hybrid'])
            
            print(f"\n   📊 Search Performance Summary:")
            print(f"      Average semantic search time: {avg_semantic_time:.3f}s")
            print(f"      Average hybrid search time: {avg_hybrid_time:.3f}s")
            
            # Performance thresholds
            acceptable_search_time = 2.0  # 2 seconds max for search
            good_search_time = 0.5       # 0.5 seconds for good performance
            
            performance_score = 0
            
            if avg_semantic_time <= good_search_time:
                performance_score += 2
                print("      ✅ Excellent semantic search speed")
            elif avg_semantic_time <= acceptable_search_time:
                performance_score += 1
                print("      ✅ Good semantic search speed")
            else:
                print("      ⚠️  Slow semantic search")
            
            if avg_hybrid_time <= good_search_time:
                performance_score += 2
                print("      ✅ Excellent hybrid search speed")
            elif avg_hybrid_time <= acceptable_search_time:
                performance_score += 1
                print("      ✅ Good hybrid search speed")
            else:
                print("      ⚠️  Slow hybrid search")
            
            return performance_score >= 2  # Need at least good performance on one type
            
        except Exception as e:
            print(f"   ❌ Search performance test failed: {e}")
            return False
    
    def test_memory_usage_scaling(self) -> bool:
        """Test memory usage with increasing document collections"""
        print("\n🧪 Testing memory usage scaling...")
        
        try:
            # Test memory usage at different scales
            test_sizes = [25, 75, 150]  # Progressive sizes
            memory_measurements = []
            
            for size in test_sizes:
                print(f"\n   Testing memory with {size} documents...")
                
                # Clear cache and force garbage collection
                self.semantic_engine.clear_cache()
                import gc
                gc.collect()
                
                # Measure baseline memory
                baseline_memory = self.process.memory_info().rss / (1024 * 1024)  # MB
                
                # Create and index documents
                docs = self._create_synthetic_documents(size)
                success = self.semantic_engine.index_documents(docs)
                
                if not success:
                    print(f"   ❌ Failed to index {size} documents for memory test")
                    continue
                
                # Measure memory after indexing
                after_index_memory = self.process.memory_info().rss / (1024 * 1024)  # MB
                index_memory_used = after_index_memory - baseline_memory
                
                # Perform several searches to measure search memory impact
                search_queries = [
                    "machine learning algorithms",
                    "software development practices", 
                    "business analysis methods"
                ]
                
                max_search_memory = after_index_memory
                for query in search_queries:
                    # Perform search
                    results = self.semantic_engine.hybrid_search(query, top_k=10)
                    
                    # Measure memory during search
                    search_memory = self.process.memory_info().rss / (1024 * 1024)  # MB
                    max_search_memory = max(max_search_memory, search_memory)
                
                search_memory_overhead = max_search_memory - after_index_memory
                
                memory_per_doc = index_memory_used / size if size > 0 else 0
                
                print(f"      Baseline memory: {baseline_memory:.1f} MB")
                print(f"      After indexing: {after_index_memory:.1f} MB")
                print(f"      Memory for index: {index_memory_used:.1f} MB")
                print(f"      Memory per document: {memory_per_doc:.2f} MB")
                print(f"      Search overhead: {search_memory_overhead:.1f} MB")
                
                memory_measurements.append({
                    'size': size,
                    'index_memory': index_memory_used,
                    'memory_per_doc': memory_per_doc,
                    'search_overhead': search_memory_overhead,
                    'total_memory': max_search_memory
                })
            
            # Analyze memory scaling
            if len(memory_measurements) >= 2:
                print(f"\n   📊 Memory Scaling Analysis:")
                
                first = memory_measurements[0]
                last = memory_measurements[-1]
                
                size_ratio = last['size'] / first['size']
                memory_ratio = last['index_memory'] / first['index_memory']
                efficiency = memory_ratio / size_ratio
                
                print(f"      Size increased {size_ratio:.1f}x, memory increased {memory_ratio:.1f}x")
                print(f"      Memory scaling efficiency: {efficiency:.2f}")
                
                # Memory usage thresholds
                acceptable_memory_per_doc = 5.0  # 5 MB per document
                acceptable_search_overhead = 50.0  # 50 MB search overhead
                acceptable_scaling = 1.5  # Memory shouldn't scale more than 1.5x size increase
                
                performance_score = 0
                
                if last['memory_per_doc'] <= acceptable_memory_per_doc:
                    performance_score += 1
                    print(f"      ✅ Reasonable memory per document ({last['memory_per_doc']:.2f} MB)")
                else:
                    print(f"      ⚠️  High memory per document ({last['memory_per_doc']:.2f} MB)")
                
                if last['search_overhead'] <= acceptable_search_overhead:
                    performance_score += 1
                    print(f"      ✅ Acceptable search overhead ({last['search_overhead']:.1f} MB)")
                else:
                    print(f"      ⚠️  High search overhead ({last['search_overhead']:.1f} MB)")
                
                if efficiency <= acceptable_scaling:
                    performance_score += 1
                    print(f"      ✅ Good memory scaling ({efficiency:.2f})")
                else:
                    print(f"      ⚠️  Poor memory scaling ({efficiency:.2f})")
                
                return performance_score >= 2  # At least 2/3 criteria
            
            return len(memory_measurements) > 0
            
        except Exception as e:
            print(f"   ❌ Memory scaling test failed: {e}")
            return False
    
    def test_cache_efficiency(self) -> bool:
        """Test caching efficiency and persistence"""
        print("\n🧪 Testing cache efficiency...")
        
        try:
            # Create test documents
            doc_count = 50
            docs = self._create_synthetic_documents(doc_count)
            
            print(f"   Testing with {doc_count} documents...")
            
            # First indexing (cold start)
            print("   First indexing (cold start)...")
            start_time = time.time()
            success1 = self.semantic_engine.index_documents(docs, force_reindex=True)
            cold_time = time.time() - start_time
            
            if not success1:
                print("   ❌ First indexing failed")
                return False
            
            print(f"      Cold indexing time: {cold_time:.2f}s")
            
            # Second indexing (should use cache)
            print("   Second indexing (should use cache)...")
            start_time = time.time()
            success2 = self.semantic_engine.index_documents(docs, force_reindex=False)
            warm_time = time.time() - start_time
            
            if not success2:
                print("   ❌ Second indexing failed")
                return False
            
            print(f"      Warm indexing time: {warm_time:.2f}s")
            
            # Cache efficiency calculation
            cache_speedup = cold_time / warm_time if warm_time > 0 else 1
            cache_efficiency = 1 - (warm_time / cold_time) if cold_time > 0 else 0
            
            print(f"      Cache speedup: {cache_speedup:.1f}x")
            print(f"      Cache efficiency: {cache_efficiency:.1%}")
            
            # Test search performance consistency
            query = "machine learning data analysis"
            
            search_times = []
            for i in range(3):
                start_time = time.time()
                results = self.semantic_engine.hybrid_search(query, top_k=10)
                search_time = time.time() - start_time
                search_times.append(search_time)
                print(f"      Search {i+1} time: {search_time:.3f}s")
            
            # Check search time consistency (should be stable after first search)
            search_stability = max(search_times) / min(search_times) if min(search_times) > 0 else 1
            
            print(f"      Search time stability ratio: {search_stability:.2f}")
            
            # Performance criteria
            acceptable_cache_speedup = 2.0  # At least 2x speedup
            acceptable_search_stability = 2.0  # Search times within 2x of each other
            
            performance_score = 0
            
            if cache_speedup >= acceptable_cache_speedup:
                performance_score += 2
                print("      ✅ Excellent cache performance")
            elif cache_efficiency > 0.3:  # At least 30% improvement
                performance_score += 1
                print("      ✅ Good cache performance")
            else:
                print("      ⚠️  Poor cache performance")
            
            if search_stability <= acceptable_search_stability:
                performance_score += 1
                print("      ✅ Stable search performance")
            else:
                print("      ⚠️  Unstable search performance")
            
            return performance_score >= 2
            
        except Exception as e:
            print(f"   ❌ Cache efficiency test failed: {e}")
            return False
    
    def cleanup(self):
        """Clean up test resources"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        
        # Clear semantic engine cache
        try:
            self.semantic_engine.clear_cache()
        except:
            pass
    
    async def run_all_tests(self) -> bool:
        """Run all performance tests"""
        print("🚀 Starting Search Performance Tests")
        print("=" * 60)
        
        try:
            tests = [
                ("Indexing Performance", self.test_indexing_performance),
                ("Search Performance", self.test_search_performance),
                ("Memory Usage Scaling", self.test_memory_usage_scaling),
                ("Cache Efficiency", self.test_cache_efficiency)
            ]
            
            results = {}
            passed = 0
            total = len(tests)
            
            for test_name, test_func in tests:
                try:
                    print(f"\n{'='*20} {test_name} {'='*20}")
                    result = test_func()
                    results[test_name] = result
                    if result:
                        passed += 1
                    print(f"{'='*60}")
                except Exception as e:
                    print(f"❌ {test_name}: ERROR - {e}")
                    results[test_name] = False
            
            # Print summary
            print("\n" + "=" * 60)
            print("📋 SEARCH PERFORMANCE TESTS SUMMARY")
            print("=" * 60)
            
            for test_name, result in results.items():
                status = "✅ PASS" if result else "❌ FAIL"
                print(f"{test_name}: {status}")
            
            print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
            
            if passed == total:
                print("🎉 All performance tests PASSED!")
                print("\n🔧 PERFORMANCE STATUS:")
                print("✅ Indexing performance - ACCEPTABLE")
                print("✅ Search speed - FAST")
                print("✅ Memory usage - EFFICIENT")
                print("✅ Cache system - WORKING")
                print("\n⚡ System ready for production workloads!")
            elif passed >= total * 0.75:
                print("🎯 Performance generally good with some optimization opportunities")
            else:
                print(f"⚠️  {total - passed} performance issue(s) detected - optimization needed")
            
            return passed >= total * 0.75  # 75% pass rate acceptable
            
        finally:
            # Always cleanup
            self.cleanup()


def main():
    """Main test runner"""
    import asyncio
    tester = SearchPerformanceTester()
    try:
        success = asyncio.run(tester.run_all_tests())
        return success
    except KeyboardInterrupt:
        print("\nTests interrupted by user")
        tester.cleanup()
        return False
    except Exception as e:
        print(f"Test suite error: {e}")
        tester.cleanup()
        return False


if __name__ == "__main__":
    print("Search Performance Test Suite")
    print("Testing: Speed, Memory, Scalability, Caching")
    success = main()
    sys.exit(0 if success else 1)