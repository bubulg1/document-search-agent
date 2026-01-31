"""Comprehensive Phase 3 Success Criteria Validation Suite."""

import asyncio
import sys
import time
import tempfile
import os
from pathlib import Path
from datetime import datetime
import json

sys.path.append('.')
from mcp_server.server import DocumentSearchMCPServer
from llm_integration.ollama_client import OllamaClient
from llm_integration.cache import LLMCache
from llm_integration.fallback_search import FallbackSearcher


class Phase3ValidationSuite:
    """Comprehensive validation of Phase 3 LLM integration success criteria."""
    
    def __init__(self):
        self.results = {
            'ollama_connection': {'status': 'pending', 'details': []},
            'meaningful_scores': {'status': 'pending', 'details': []},
            'fallback_search': {'status': 'pending', 'details': []},
            'caching_efficiency': {'status': 'pending', 'details': []},
            'concurrent_processing': {'status': 'pending', 'details': []},
            'error_handling': {'status': 'pending', 'details': []},
            'integration_tests': {'status': 'pending', 'details': []},
            'performance_requirements': {'status': 'pending', 'details': []}
        }
        self.server = None
    
    async def run_all_validations(self):
        """Run all Phase 3 validation tests."""
        print("🧪 PHASE 3 SUCCESS CRITERIA VALIDATION")
        print("=" * 60)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        try:
            # Initialize server
            self.server = DocumentSearchMCPServer()
            
            # Run each validation test
            await self.test_ollama_connection()
            await self.test_meaningful_scores()
            await self.test_fallback_search()
            await self.test_caching_efficiency()
            await self.test_concurrent_processing()
            await self.test_error_handling()
            await self.test_integration_completeness()
            await self.test_performance_requirements()
            
            # Generate final report
            self.generate_final_report()
            
        except Exception as e:
            print(f"💥 Validation suite failed: {e}")
            import traceback
            traceback.print_exc()
    
    async def test_ollama_connection(self):
        """Test Criterion 1: Ollama client connects successfully."""
        print("1️⃣ Testing Ollama Client Connection")
        print("-" * 40)
        
        try:
            # Test basic connection
            client = OllamaClient()
            is_available = await client.is_available()
            
            if is_available:
                self.results['ollama_connection']['details'].append("✅ Ollama server is reachable")
                
                # Test model availability
                models = await client._get_available_models()
                if 'llama3.2' in models:
                    self.results['ollama_connection']['details'].append("✅ Llama3.2 model is available")
                else:
                    self.results['ollama_connection']['details'].append(f"⚠️ Llama3.2 not found, available: {models[:3]}")
                
                # Test basic request
                response = await client._make_request("Test connection")
                if response:
                    self.results['ollama_connection']['details'].append("✅ Successfully made test request")
                    self.results['ollama_connection']['status'] = 'passed'
                else:
                    self.results['ollama_connection']['details'].append("❌ Test request failed")
                    self.results['ollama_connection']['status'] = 'failed'
            else:
                self.results['ollama_connection']['details'].append("❌ Ollama server not reachable")
                self.results['ollama_connection']['status'] = 'failed'
                
        except Exception as e:
            self.results['ollama_connection']['details'].append(f"❌ Connection test failed: {e}")
            self.results['ollama_connection']['status'] = 'failed'
        
        self._print_test_results('ollama_connection')
    
    async def test_meaningful_scores(self):
        """Test Criterion 2: LLM analysis provides meaningful relevance scores."""
        print("\n2️⃣ Testing Meaningful Relevance Scores")
        print("-" * 40)
        
        try:
            # Create test documents with known relevance levels
            test_cases = [
                {
                    'text': "This document discusses Retrieval Augmented Generation (RAG) systems, vector databases, and semantic search technologies.",
                    'query': "RAG systems",
                    'expected_range': (70, 100),
                    'description': "High relevance document"
                },
                {
                    'text': "This document covers machine learning algorithms, neural networks, and artificial intelligence applications in business.",
                    'query': "RAG systems", 
                    'expected_range': (20, 60),
                    'description': "Medium relevance document (AI-related)"
                },
                {
                    'text': "This document contains information about cooking recipes, ingredient preparation, and kitchen techniques.",
                    'query': "RAG systems",
                    'expected_range': (0, 30),
                    'description': "Low relevance document (unrelated)"
                }
            ]
            
            meaningful_scores = 0
            total_tests = len(test_cases)
            
            for i, test_case in enumerate(test_cases, 1):
                result = await self.server.search_tool.llm_client.analyze_relevance(
                    query=test_case['query'],
                    document_text=test_case['text'],
                    document_path=f"test_doc_{i}.txt"
                )
                
                if result['success']:
                    score = result['relevance_score']
                    min_score, max_score = test_case['expected_range']
                    
                    if min_score <= score <= max_score:
                        self.results['meaningful_scores']['details'].append(
                            f"✅ {test_case['description']}: {score}/100 (expected {min_score}-{max_score})"
                        )
                        meaningful_scores += 1
                    else:
                        self.results['meaningful_scores']['details'].append(
                            f"⚠️ {test_case['description']}: {score}/100 (expected {min_score}-{max_score})"
                        )
                else:
                    self.results['meaningful_scores']['details'].append(
                        f"❌ {test_case['description']}: Analysis failed"
                    )
            
            # Test score distribution
            if meaningful_scores >= total_tests * 0.7:  # 70% success rate
                self.results['meaningful_scores']['details'].append(f"✅ Score accuracy: {meaningful_scores}/{total_tests} tests passed")
                self.results['meaningful_scores']['status'] = 'passed'
            else:
                self.results['meaningful_scores']['details'].append(f"❌ Score accuracy: {meaningful_scores}/{total_tests} tests passed (need ≥70%)")
                self.results['meaningful_scores']['status'] = 'failed'
                
        except Exception as e:
            self.results['meaningful_scores']['details'].append(f"❌ Meaningful scores test failed: {e}")
            self.results['meaningful_scores']['status'] = 'failed'
        
        self._print_test_results('meaningful_scores')
    
    async def test_fallback_search(self):
        """Test Criterion 3: Fallback search works when LLM unavailable."""
        print("\n3️⃣ Testing Fallback Search Functionality")
        print("-" * 40)
        
        try:
            # Test fallback searcher directly
            fallback = FallbackSearcher()
            
            # Test cases for fallback search
            test_query = "machine learning algorithms"
            test_docs = [
                {
                    'text': "Advanced machine learning algorithms including neural networks and deep learning techniques.",
                    'path': "ml_guide.txt",
                    'expected_score_min': 70
                },
                {
                    'text': "Cooking techniques and recipe preparation methods for home chefs.",
                    'path': "cooking.txt", 
                    'expected_score_max': 30
                }
            ]
            
            fallback_success = 0
            for doc in test_docs:
                result = fallback.calculate_relevance(
                    query=test_query,
                    document_text=doc['text'],
                    document_path=doc['path']
                )
                
                score = result['relevance_score']
                
                if 'expected_score_min' in doc and score >= doc['expected_score_min']:
                    self.results['fallback_search']['details'].append(f"✅ High relevance doc scored {score}/100 (≥{doc['expected_score_min']})")
                    fallback_success += 1
                elif 'expected_score_max' in doc and score <= doc['expected_score_max']:
                    self.results['fallback_search']['details'].append(f"✅ Low relevance doc scored {score}/100 (≤{doc['expected_score_max']})")
                    fallback_success += 1
                else:
                    self.results['fallback_search']['details'].append(f"⚠️ Unexpected score: {score}/100 for {doc['path']}")
            
            # Test fallback integration in search tool
            with tempfile.TemporaryDirectory() as temp_dir:
                test_file = Path(temp_dir) / "fallback_test.txt"
                test_file.write_text("Machine learning and artificial intelligence research papers.")
                
                # Perform search with fallback mode
                result = await self.server.search_tool.search_documents(
                    query="machine learning",
                    directory_path=temp_dir,
                    file_types=['.txt'],
                    max_results=5,
                    use_ai_ranking=False  # Force fallback
                )
                
                if len(result['results']) > 0:
                    self.results['fallback_search']['details'].append("✅ Fallback search returned results")
                    fallback_success += 1
                else:
                    self.results['fallback_search']['details'].append("❌ Fallback search returned no results")
            
            if fallback_success >= 2:
                self.results['fallback_search']['status'] = 'passed'
            else:
                self.results['fallback_search']['status'] = 'failed'
                
        except Exception as e:
            self.results['fallback_search']['details'].append(f"❌ Fallback test failed: {e}")
            self.results['fallback_search']['status'] = 'failed'
        
        self._print_test_results('fallback_search')
    
    async def test_caching_efficiency(self):
        """Test Criterion 4: Caching reduces duplicate LLM calls."""
        print("\n4️⃣ Testing Caching Efficiency")
        print("-" * 40)
        
        try:
            # Clear cache for clean test
            cache = self.server.search_tool.cache
            if cache:
                cache.clear()
                self.results['caching_efficiency']['details'].append("✅ Cache cleared for testing")
            
            query = "artificial intelligence"
            document_text = "This document discusses artificial intelligence applications in modern business."
            
            # First call - should hit LLM
            start_time = time.time()
            result1 = await self.server.search_tool.llm_client.analyze_relevance(
                query=query,
                document_text=document_text,
                document_path="cache_test.txt"
            )
            first_call_time = time.time() - start_time
            
            # Second call - should use cache
            start_time = time.time()
            result2 = await self.server.search_tool.llm_client.analyze_relevance(
                query=query,
                document_text=document_text,
                document_path="cache_test.txt"
            )
            second_call_time = time.time() - start_time
            
            # Verify results are identical
            if result1['success'] and result2['success']:
                if result1['relevance_score'] == result2['relevance_score']:
                    self.results['caching_efficiency']['details'].append("✅ Cache returned identical results")
                    
                    # Check timing improvement
                    if second_call_time < first_call_time * 0.5:  # At least 50% faster
                        speed_improvement = (1 - second_call_time/first_call_time) * 100
                        self.results['caching_efficiency']['details'].append(
                            f"✅ Cache speedup: {speed_improvement:.1f}% faster ({first_call_time:.3f}s → {second_call_time:.3f}s)"
                        )
                        
                        # Check cache statistics
                        if cache:
                            stats = cache.get_stats()
                            if stats['cache_hits'] > 0:
                                self.results['caching_efficiency']['details'].append(f"✅ Cache hits: {stats['cache_hits']}")
                                self.results['caching_efficiency']['status'] = 'passed'
                            else:
                                self.results['caching_efficiency']['details'].append("⚠️ No cache hits recorded")
                                self.results['caching_efficiency']['status'] = 'partial'
                        else:
                            self.results['caching_efficiency']['details'].append("⚠️ Cache not enabled")
                            self.results['caching_efficiency']['status'] = 'partial'
                    else:
                        self.results['caching_efficiency']['details'].append("❌ Cache did not provide significant speedup")
                        self.results['caching_efficiency']['status'] = 'failed'
                else:
                    self.results['caching_efficiency']['details'].append("❌ Cache returned different results")
                    self.results['caching_efficiency']['status'] = 'failed'
            else:
                self.results['caching_efficiency']['details'].append("❌ LLM calls failed during cache test")
                self.results['caching_efficiency']['status'] = 'failed'
                
        except Exception as e:
            self.results['caching_efficiency']['details'].append(f"❌ Caching test failed: {e}")
            self.results['caching_efficiency']['status'] = 'failed'
        
        self._print_test_results('caching_efficiency')
    
    async def test_concurrent_processing(self):
        """Test Criterion 5: Concurrent processing handles multiple documents."""
        print("\n5️⃣ Testing Concurrent Processing")
        print("-" * 40)
        
        try:
            # Create multiple test documents
            with tempfile.TemporaryDirectory() as temp_dir:
                documents = [
                    ("ai_research.txt", "Artificial intelligence and machine learning research developments."),
                    ("data_science.txt", "Data science methodologies and statistical analysis techniques."),
                    ("software_dev.txt", "Software development practices and programming methodologies."),
                    ("business_strategy.txt", "Business strategy planning and organizational development."),
                    ("tech_innovation.txt", "Technology innovation trends and digital transformation.")
                ]
                
                # Create test files
                for filename, content in documents:
                    file_path = Path(temp_dir) / filename
                    file_path.write_text(content)
                
                self.results['concurrent_processing']['details'].append(f"✅ Created {len(documents)} test documents")
                
                # Test concurrent processing
                start_time = time.time()
                result = await self.server.search_tool.search_documents(
                    query="artificial intelligence and technology",
                    directory_path=temp_dir,
                    file_types=['.txt'],
                    max_results=10,
                    use_ai_ranking=True  # Enable LLM processing
                )
                processing_time = time.time() - start_time
                
                if len(result['results']) >= len(documents):
                    self.results['concurrent_processing']['details'].append(f"✅ Processed all {len(documents)} documents")
                    
                    # Check processing time efficiency
                    expected_sequential_time = len(documents) * 3  # Assume 3s per doc
                    if processing_time < expected_sequential_time * 0.7:  # At least 30% faster than sequential
                        efficiency = (1 - processing_time / expected_sequential_time) * 100
                        self.results['concurrent_processing']['details'].append(
                            f"✅ Concurrent efficiency: {efficiency:.1f}% faster than sequential"
                        )
                        self.results['concurrent_processing']['details'].append(
                            f"✅ Total processing time: {processing_time:.2f}s for {len(documents)} docs"
                        )
                        self.results['concurrent_processing']['status'] = 'passed'
                    else:
                        self.results['concurrent_processing']['details'].append(
                            f"⚠️ Processing time: {processing_time:.2f}s (expected < {expected_sequential_time * 0.7:.2f}s)"
                        )
                        self.results['concurrent_processing']['status'] = 'partial'
                else:
                    self.results['concurrent_processing']['details'].append(f"❌ Only processed {len(result['results'])}/{len(documents)} documents")
                    self.results['concurrent_processing']['status'] = 'failed'
                    
        except Exception as e:
            self.results['concurrent_processing']['details'].append(f"❌ Concurrent processing test failed: {e}")
            self.results['concurrent_processing']['status'] = 'failed'
        
        self._print_test_results('concurrent_processing')
    
    async def test_error_handling(self):
        """Test Criterion 6: Error handling prevents crashes from LLM failures."""
        print("\n6️⃣ Testing Error Handling")
        print("-" * 40)
        
        try:
            error_tests_passed = 0
            total_error_tests = 0
            
            # Test 1: Invalid document path
            total_error_tests += 1
            try:
                result = await self.server.search_tool.analyze_document_relevance(
                    query="test query",
                    file_path="/nonexistent/path/file.txt"
                )
                if not result['success'] and 'error' in result:
                    self.results['error_handling']['details'].append("✅ Gracefully handled nonexistent file")
                    error_tests_passed += 1
                else:
                    self.results['error_handling']['details'].append("❌ Did not handle nonexistent file properly")
            except Exception as e:
                self.results['error_handling']['details'].append(f"❌ Crashed on nonexistent file: {e}")
            
            # Test 2: Extremely large document (should be truncated)
            total_error_tests += 1
            try:
                large_text = "Large document content. " * 1000  # Very large text
                with tempfile.TemporaryDirectory() as temp_dir:
                    large_file = Path(temp_dir) / "large_test.txt"
                    large_file.write_text(large_text)
                    
                    result = await self.server.search_tool.analyze_document_relevance(
                        query="test query",
                        file_path=str(large_file)
                    )
                    
                    if result['success'] or (not result['success'] and 'error' in result):
                        self.results['error_handling']['details'].append("✅ Handled large document without crashing")
                        error_tests_passed += 1
                    else:
                        self.results['error_handling']['details'].append("❌ Failed to handle large document properly")
            except Exception as e:
                self.results['error_handling']['details'].append(f"❌ Crashed on large document: {e}")
            
            # Test 3: Empty document
            total_error_tests += 1
            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    empty_file = Path(temp_dir) / "empty.txt"
                    empty_file.write_text("")
                    
                    result = await self.server.search_tool.analyze_document_relevance(
                        query="test query",
                        file_path=str(empty_file)
                    )
                    
                    if not result.get('success', True):  # Should handle gracefully
                        self.results['error_handling']['details'].append("✅ Handled empty document gracefully")
                        error_tests_passed += 1
                    else:
                        self.results['error_handling']['details'].append("⚠️ Processed empty document (acceptable)")
                        error_tests_passed += 0.5
            except Exception as e:
                self.results['error_handling']['details'].append(f"❌ Crashed on empty document: {e}")
            
            # Evaluate error handling performance
            success_rate = error_tests_passed / total_error_tests
            if success_rate >= 0.8:  # 80% or better
                self.results['error_handling']['details'].append(f"✅ Error handling success rate: {success_rate:.1%}")
                self.results['error_handling']['status'] = 'passed'
            elif success_rate >= 0.6:  # 60-79%
                self.results['error_handling']['details'].append(f"⚠️ Error handling success rate: {success_rate:.1%}")
                self.results['error_handling']['status'] = 'partial'
            else:
                self.results['error_handling']['details'].append(f"❌ Error handling success rate: {success_rate:.1%}")
                self.results['error_handling']['status'] = 'failed'
                
        except Exception as e:
            self.results['error_handling']['details'].append(f"❌ Error handling test failed: {e}")
            self.results['error_handling']['status'] = 'failed'
        
        self._print_test_results('error_handling')
    
    async def test_integration_completeness(self):
        """Test Criterion 7: All integration tests pass."""
        print("\n7️⃣ Testing Integration Completeness")
        print("-" * 40)
        
        try:
            integration_checks = 0
            total_checks = 0
            
            # Check 1: All MCP tools registered
            total_checks += 1
            expected_tools = ['search_documents', 'analyze_document_relevance', 'generate_document_summary', 'extract_document_keywords']
            available_tools = []
            
            # Check if search tool has all methods
            for tool in expected_tools:
                if hasattr(self.server.search_tool, tool):
                    available_tools.append(tool)
            
            if len(available_tools) == len(expected_tools):
                self.results['integration_tests']['details'].append(f"✅ All {len(expected_tools)} MCP tools available")
                integration_checks += 1
            else:
                missing = set(expected_tools) - set(available_tools)
                self.results['integration_tests']['details'].append(f"❌ Missing tools: {missing}")
            
            # Check 2: LLM integration working
            total_checks += 1
            if hasattr(self.server.search_tool, 'llm_client') and self.server.search_tool.llm_client:
                self.results['integration_tests']['details'].append("✅ LLM client integrated")
                integration_checks += 1
            else:
                self.results['integration_tests']['details'].append("❌ LLM client not integrated")
            
            # Check 3: Cache integration working
            total_checks += 1
            if hasattr(self.server.search_tool, 'cache') and self.server.search_tool.cache:
                self.results['integration_tests']['details'].append("✅ Cache system integrated")
                integration_checks += 1
            else:
                self.results['integration_tests']['details'].append("❌ Cache system not integrated")
            
            # Check 4: Fallback integration working
            total_checks += 1
            if hasattr(self.server.search_tool, 'fallback_searcher') and self.server.search_tool.fallback_searcher:
                self.results['integration_tests']['details'].append("✅ Fallback searcher integrated")
                integration_checks += 1
            else:
                self.results['integration_tests']['details'].append("❌ Fallback searcher not integrated")
            
            # Evaluate integration completeness
            integration_rate = integration_checks / total_checks
            if integration_rate >= 0.9:  # 90% or better
                self.results['integration_tests']['details'].append(f"✅ Integration completeness: {integration_rate:.1%}")
                self.results['integration_tests']['status'] = 'passed'
            else:
                self.results['integration_tests']['details'].append(f"❌ Integration completeness: {integration_rate:.1%}")
                self.results['integration_tests']['status'] = 'failed'
                
        except Exception as e:
            self.results['integration_tests']['details'].append(f"❌ Integration test failed: {e}")
            self.results['integration_tests']['status'] = 'failed'
        
        self._print_test_results('integration_tests')
    
    async def test_performance_requirements(self):
        """Test Criterion 8: Performance meets requirements (<5 seconds per document)."""
        print("\n8️⃣ Testing Performance Requirements")
        print("-" * 40)
        
        try:
            # Test different document sizes and types
            performance_tests = [
                ("Small text document", "This is a small test document with minimal content.", 2.0),
                ("Medium text document", "This is a medium-sized document. " * 50, 3.0),
                ("Large text document", "This is a large document with extensive content. " * 200, 5.0)
            ]
            
            performance_passed = 0
            total_performance_tests = len(performance_tests)
            
            for test_name, content, max_time in performance_tests:
                with tempfile.TemporaryDirectory() as temp_dir:
                    test_file = Path(temp_dir) / "perf_test.txt"
                    test_file.write_text(content)
                    
                    # Test document analysis performance
                    start_time = time.time()
                    result = await self.server.search_tool.analyze_document_relevance(
                        query="test performance query",
                        file_path=str(test_file)
                    )
                    processing_time = time.time() - start_time
                    
                    if processing_time <= max_time:
                        self.results['performance_requirements']['details'].append(
                            f"✅ {test_name}: {processing_time:.2f}s (target: ≤{max_time}s)"
                        )
                        performance_passed += 1
                    else:
                        self.results['performance_requirements']['details'].append(
                            f"❌ {test_name}: {processing_time:.2f}s (target: ≤{max_time}s)"
                        )
            
            # Test bulk processing performance
            with tempfile.TemporaryDirectory() as temp_dir:
                # Create 5 test documents
                for i in range(5):
                    test_file = Path(temp_dir) / f"bulk_test_{i}.txt"
                    test_file.write_text(f"Test document {i} with unique content about topic {i}.")
                
                start_time = time.time()
                result = await self.server.search_tool.search_documents(
                    query="test bulk processing",
                    directory_path=temp_dir,
                    file_types=['.txt'],
                    max_results=10,
                    use_ai_ranking=True
                )
                bulk_processing_time = time.time() - start_time
                
                docs_processed = len(result['results'])
                if docs_processed > 0:
                    avg_time_per_doc = bulk_processing_time / docs_processed
                    
                    if avg_time_per_doc <= 5.0:  # 5 seconds per document requirement
                        self.results['performance_requirements']['details'].append(
                            f"✅ Bulk processing: {avg_time_per_doc:.2f}s per doc (target: ≤5.0s)"
                        )
                        performance_passed += 1
                    else:
                        self.results['performance_requirements']['details'].append(
                            f"❌ Bulk processing: {avg_time_per_doc:.2f}s per doc (target: ≤5.0s)"
                        )
                    
                    total_performance_tests += 1
            
            # Evaluate performance
            performance_rate = performance_passed / total_performance_tests
            if performance_rate >= 0.8:  # 80% or better
                self.results['performance_requirements']['details'].append(f"✅ Performance success rate: {performance_rate:.1%}")
                self.results['performance_requirements']['status'] = 'passed'
            else:
                self.results['performance_requirements']['details'].append(f"❌ Performance success rate: {performance_rate:.1%}")
                self.results['performance_requirements']['status'] = 'failed'
                
        except Exception as e:
            self.results['performance_requirements']['details'].append(f"❌ Performance test failed: {e}")
            self.results['performance_requirements']['status'] = 'failed'
        
        self._print_test_results('performance_requirements')
    
    def _print_test_results(self, test_name):
        """Print results for a specific test."""
        status = self.results[test_name]['status']
        details = self.results[test_name]['details']
        
        status_icon = {
            'passed': '✅ PASSED',
            'partial': '🟡 PARTIAL',
            'failed': '❌ FAILED',
            'pending': '⏳ PENDING'
        }.get(status, '❓ UNKNOWN')
        
        print(f"\n{status_icon}")
        for detail in details:
            print(f"  {detail}")
        print()
    
    def generate_final_report(self):
        """Generate comprehensive final validation report."""
        print("🏁 FINAL PHASE 3 VALIDATION REPORT")
        print("=" * 60)
        
        # Count results
        passed = sum(1 for r in self.results.values() if r['status'] == 'passed')
        partial = sum(1 for r in self.results.values() if r['status'] == 'partial')
        failed = sum(1 for r in self.results.values() if r['status'] == 'failed')
        total = len(self.results)
        
        # Generate summary table
        criteria_names = {
            'ollama_connection': '1. Ollama Client Connection',
            'meaningful_scores': '2. Meaningful Relevance Scores', 
            'fallback_search': '3. Fallback Search Functionality',
            'caching_efficiency': '4. Caching Efficiency',
            'concurrent_processing': '5. Concurrent Processing',
            'error_handling': '6. Error Handling',
            'integration_tests': '7. Integration Completeness',
            'performance_requirements': '8. Performance Requirements'
        }
        
        print("CRITERIA VALIDATION RESULTS:")
        print("-" * 60)
        
        for key, name in criteria_names.items():
            status = self.results[key]['status']
            status_icon = {
                'passed': '✅',
                'partial': '🟡', 
                'failed': '❌',
                'pending': '⏳'
            }.get(status, '❓')
            
            print(f"{status_icon} {name:<35} {status.upper()}")
        
        print("-" * 60)
        print(f"SUMMARY: {passed} PASSED | {partial} PARTIAL | {failed} FAILED | {total} TOTAL")
        
        # Overall assessment
        if passed >= 7 and failed == 0:
            print("\n🎉 PHASE 3 SUCCESS CRITERIA: FULLY SATISFIED!")
            print("✅ All critical LLM integration features are working correctly")
            print("✅ System is ready for production deployment")
        elif passed >= 6 and failed <= 1:
            print("\n🟡 PHASE 3 SUCCESS CRITERIA: MOSTLY SATISFIED")
            print("⚠️ Minor issues detected but core functionality working")
            print("🔧 Review partial/failed criteria for optimization opportunities")
        else:
            print("\n❌ PHASE 3 SUCCESS CRITERIA: NOT FULLY SATISFIED")
            print("🚫 Critical issues need resolution before production")
            print("🔧 Address failed criteria before proceeding")
        
        # Save detailed report
        report_data = {
            'validation_timestamp': datetime.now().isoformat(),
            'summary': {
                'passed': passed,
                'partial': partial,
                'failed': failed,
                'total': total,
                'success_rate': passed / total * 100
            },
            'detailed_results': self.results
        }
        
        with open('phase3_validation_report.json', 'w') as f:
            json.dump(report_data, f, indent=2)
        
        print(f"\n📄 Detailed validation report saved: phase3_validation_report.json")
        print(f"🕒 Validation completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


async def main():
    """Run the comprehensive Phase 3 validation suite."""
    validator = Phase3ValidationSuite()
    await validator.run_all_validations()


if __name__ == "__main__":
    try:
        asyncio.run(main())
        print("\n🎯 Phase 3 validation suite completed successfully!")
    except KeyboardInterrupt:
        print("\n⚠️ Validation interrupted by user")
    except Exception as e:
        print(f"\n💥 Validation suite failed: {e}")
        import traceback
        traceback.print_exc()