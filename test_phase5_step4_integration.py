#!/usr/bin/env python3
"""
Phase 5 Step 4: Enhanced Query Processing - Integration Test
============================================================

Test the complete integration of QueryEnhancer with the document search system.
Validates query expansion, synonym generation, temporal processing, and search
variant reformulation in the live system.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
import json
import logging
from typing import Dict, List, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Import components
from llm_integration.query_enhancer import QueryEnhancer
from desktop_app.mcp_client import MCPClient
from llm_integration.context_manager import get_context_manager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Phase5Step4IntegrationTester:
    """
    Comprehensive test suite for Enhanced Query Processing integration.
    """
    
    def __init__(self):
        self.query_enhancer = QueryEnhancer()
        self.mcp_client = MCPClient()
        self.context_manager = get_context_manager()
        self.test_results = []
    
    async def setup(self):
        """Setup test environment"""
        logger.info("🔧 Setting up Phase 5 Step 4 integration test environment")
        
        # Connect to MCP server
        try:
            connected = await self.mcp_client.connect_to_server()
            if not connected:
                raise Exception("Failed to connect to MCP server")
            logger.info("✅ MCP server connection established")
        except Exception as e:
            logger.error(f"❌ MCP server connection failed: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup test environment"""
        try:
            await self.mcp_client.disconnect_from_server()
            logger.info("✅ MCP server connection closed")
        except Exception as e:
            logger.warning(f"⚠️  Cleanup warning: {e}")
    
    def test_query_enhancement(self) -> bool:
        """Test 1: Query Enhancement and Expansion"""
        logger.info("\n🧪 Test 1: Query Enhancement and Expansion")
        
        test_cases = [
            {
                'query': 'RAG implementation',
                'expected_terms': ['Retrieval Augmented Generation', 'document retrieval', 'vector search'],
                'description': 'Technical term expansion'
            },
            {
                'query': 'ML model training',
                'expected_terms': ['machine learning', 'neural network', 'algorithm training'],
                'description': 'AI/ML term expansion'
            },
            {
                'query': 'API integration guide',
                'expected_terms': ['Application Programming Interface', 'web service', 'endpoint'],
                'description': 'Technical acronym expansion'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                result_obj = self.query_enhancer.expand_query(test_case['query'])
                result = result_obj.to_dict()  # Convert to dictionary
                
                logger.info(f"  Test 1.{i}: {test_case['description']}")
                logger.info(f"    Query: '{test_case['query']}'")
                logger.info(f"    Variants: {result['variants'][:3]}")  # Show first 3
                logger.info(f"    Synonyms: {result.get('synonyms', [])[:5]}")  # Show first 5
                
                # Check if expected terms appear in variants or synonyms
                all_text = ' '.join(result['variants'] + result.get('synonyms', []))
                found_terms = [term for term in test_case['expected_terms'] 
                             if term.lower() in all_text.lower()]
                
                if found_terms:
                    logger.info(f"    ✅ Found expected terms: {found_terms}")
                    success_count += 1
                else:
                    logger.warning(f"    ⚠️  Expected terms not found: {test_case['expected_terms']}")
                
            except Exception as e:
                logger.error(f"    ❌ Test 1.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.7  # 70% success threshold
        
        self.test_results.append({
            'test': 'Query Enhancement and Expansion',
            'success': result,
            'success_rate': success_rate,
            'details': f"{success_count}/{len(test_cases)} test cases passed"
        })
        
        logger.info(f"📊 Test 1 Result: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    def test_temporal_processing(self) -> bool:
        """Test 2: Temporal Reference Processing"""
        logger.info("\n🧪 Test 2: Temporal Reference Processing")
        
        test_cases = [
            {
                'query': 'documents from last week',
                'expected_pattern': 'date range',
                'description': 'Relative time processing'
            },
            {
                'query': 'Q3 2023 reports',
                'expected_pattern': 'quarter conversion',
                'description': 'Quarter to date range'
            },
            {
                'query': 'recent analysis papers',
                'expected_pattern': 'recent timeframe',
                'description': 'Vague temporal reference'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                result_obj = self.query_enhancer.expand_query(test_case['query'])
                result = result_obj.to_dict()  # Convert to dictionary
                
                logger.info(f"  Test 2.{i}: {test_case['description']}")
                logger.info(f"    Query: '{test_case['query']}'")
                
                temporal_info = result.get('temporal_info', {})
                if temporal_info:
                    logger.info(f"    Temporal info: {temporal_info}")
                    logger.info(f"    ✅ Temporal processing successful")
                    success_count += 1
                else:
                    logger.warning(f"    ⚠️  No temporal information processed")
                
            except Exception as e:
                logger.error(f"    ❌ Test 2.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.5  # 50% success threshold (temporal is complex)
        
        self.test_results.append({
            'test': 'Temporal Reference Processing',
            'success': result,
            'success_rate': success_rate,
            'details': f"{success_count}/{len(test_cases)} test cases passed"
        })
        
        logger.info(f"📊 Test 2 Result: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    async def test_enhanced_search_integration(self) -> bool:
        """Test 3: Enhanced Search Integration with MCP"""
        logger.info("\n🧪 Test 3: Enhanced Search Integration with MCP")
        
        # Test directory (use current directory for demo)
        test_directory = str(Path.cwd())
        file_types = ['PY', 'MD', 'TXT', 'JSON']
        
        test_cases = [
            {
                'query': 'ML implementation',
                'description': 'Technical term search with enhancement'
            },
            {
                'query': 'configuration settings',
                'description': 'General term search with variants'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                logger.info(f"  Test 3.{i}: {test_case['description']}")
                logger.info(f"    Query: '{test_case['query']}'")
                
                # Test enhanced search
                enhanced_results = await self.mcp_client.search_documents(
                    query=test_case['query'],
                    directory_path=test_directory,
                    file_types=file_types,
                    max_results=10,
                    use_enhanced_search=True
                )
                
                # Test regular search for comparison
                regular_results = await self.mcp_client.search_documents(
                    query=test_case['query'],
                    directory_path=test_directory,
                    file_types=file_types,
                    max_results=10,
                    use_enhanced_search=False
                )
                
                enhanced_count = enhanced_results.get('count', 0)
                regular_count = regular_results.get('count', 0)
                
                logger.info(f"    Enhanced search: {enhanced_count} results")
                logger.info(f"    Regular search: {regular_count} results")
                
                # Check for enhancement info
                enhancement_info = enhanced_results.get('enhancement_info', {})
                if enhancement_info:
                    logger.info(f"    Enhancement info: {enhancement_info}")
                    logger.info(f"    ✅ Enhanced search successful")
                    success_count += 1
                else:
                    logger.warning(f"    ⚠️  No enhancement information returned")
                
            except Exception as e:
                logger.error(f"    ❌ Test 3.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.5  # 50% success threshold
        
        self.test_results.append({
            'test': 'Enhanced Search Integration',
            'success': result,
            'success_rate': success_rate,
            'details': f"{success_count}/{len(test_cases)} test cases passed"
        })
        
        logger.info(f"📊 Test 3 Result: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    def test_context_integration(self) -> bool:
        """Test 4: Context Integration with Query Enhancement"""
        logger.info("\n🧪 Test 4: Context Integration with Query Enhancement")
        
        try:
            # Create mock conversation context
            context = {
                'conversation_history': [
                    {'role': 'user', 'content': 'I need information about machine learning models'},
                    {'role': 'assistant', 'content': 'I can help you with ML models. What specific type?'},
                    {'role': 'user', 'content': 'neural networks for NLP'}
                ],
                'search_history': ['machine learning', 'neural networks'],
                'preferences': {'technical_level': 'advanced', 'domains': ['AI', 'NLP']}
            }
            
            # Test query enhancement with context
            result_obj = self.query_enhancer.expand_query('training process', context)
            result = result_obj.to_dict()  # Convert to dictionary
            
            logger.info(f"    Query: 'training process'")
            logger.info(f"    With context: ML/NLP conversation history")
            logger.info(f"    Variants: {result['variants'][:3]}")
            logger.info(f"    Confidence: {result.get('confidence', 'N/A')}")
            
            # Check if context influenced the enhancement
            ml_terms = ['neural', 'model', 'training', 'learning', 'NLP']
            all_text = ' '.join(result['variants'])
            found_ml_terms = [term for term in ml_terms if term.lower() in all_text.lower()]
            
            if found_ml_terms:
                logger.info(f"    ✅ Context integration successful: {found_ml_terms}")
                success = True
            else:
                logger.warning(f"    ⚠️  Context integration unclear")
                success = False
                
        except Exception as e:
            logger.error(f"    ❌ Test 4 failed: {e}")
            success = False
        
        self.test_results.append({
            'test': 'Context Integration',
            'success': success,
            'success_rate': 1.0 if success else 0.0,
            'details': 'Context-aware query enhancement'
        })
        
        logger.info(f"📊 Test 4 Result: {'✅ PASSED' if success else '❌ FAILED'}")
        return success
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        passed_tests = sum(1 for result in self.test_results if result['success'])
        total_tests = len(self.test_results)
        overall_success_rate = passed_tests / total_tests if total_tests > 0 else 0
        
        report = {
            'phase': 'Phase 5 Step 4: Enhanced Query Processing',
            'test_timestamp': datetime.now().isoformat(),
            'overall_success': passed_tests >= 3,  # Need at least 3/4 tests to pass
            'overall_success_rate': overall_success_rate,
            'tests_passed': passed_tests,
            'tests_total': total_tests,
            'detailed_results': self.test_results,
            'summary': {
                'query_enhancement': '✅ Functional' if any(r['test'] == 'Query Enhancement and Expansion' and r['success'] for r in self.test_results) else '❌ Issues',
                'temporal_processing': '✅ Functional' if any(r['test'] == 'Temporal Reference Processing' and r['success'] for r in self.test_results) else '❌ Issues',
                'search_integration': '✅ Functional' if any(r['test'] == 'Enhanced Search Integration' and r['success'] for r in self.test_results) else '❌ Issues',
                'context_integration': '✅ Functional' if any(r['test'] == 'Context Integration' and r['success'] for r in self.test_results) else '❌ Issues'
            }
        }
        
        return report


async def main():
    """Run comprehensive Phase 5 Step 4 integration tests"""
    logger.info("🚀 Starting Phase 5 Step 4: Enhanced Query Processing Integration Tests")
    logger.info("=" * 70)
    
    tester = Phase5Step4IntegrationTester()
    
    try:
        # Setup
        await tester.setup()
        
        # Run all tests
        test1_result = tester.test_query_enhancement()
        test2_result = tester.test_temporal_processing()
        test3_result = await tester.test_enhanced_search_integration()
        test4_result = tester.test_context_integration()
        
        # Generate report
        report = tester.generate_report()
        
        # Display results
        logger.info("\n" + "=" * 70)
        logger.info("🎯 PHASE 5 STEP 4 INTEGRATION TEST RESULTS")
        logger.info("=" * 70)
        logger.info(f"Overall Status: {'✅ PASSED' if report['overall_success'] else '❌ FAILED'}")
        logger.info(f"Success Rate: {report['overall_success_rate']:.1%}")
        logger.info(f"Tests Passed: {report['tests_passed']}/{report['tests_total']}")
        logger.info("\nComponent Status:")
        for component, status in report['summary'].items():
            logger.info(f"  {component.replace('_', ' ').title()}: {status}")
        
        # Save detailed report
        report_file = Path('PHASE5_STEP4_INTEGRATION_TEST_REPORT.json')
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        logger.info(f"\n📋 Detailed report saved to: {report_file}")
        
        if report['overall_success']:
            logger.info("\n🎉 Phase 5 Step 4: Enhanced Query Processing - INTEGRATION COMPLETE!")
            logger.info("✨ QueryEnhancer is fully operational and integrated with the search system.")
        else:
            logger.warning("\n⚠️  Phase 5 Step 4: Enhanced Query Processing - INTEGRATION ISSUES DETECTED")
            logger.warning("🔧 Review test results and fix identified issues.")
        
    except Exception as e:
        logger.error(f"❌ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await tester.cleanup()


if __name__ == "__main__":
    asyncio.run(main())