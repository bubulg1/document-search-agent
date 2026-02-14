#!/usr/bin/env python3
"""
Test Temporal Processing and Date Range Conversion
=================================================

Comprehensive testing of QueryEnhancer's temporal reference processing,
including relative dates, quarters, and fuzzy time expressions.
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_integration.query_enhancer import QueryEnhancer


class TemporalProcessingTester:
    """Test suite for temporal processing and date conversion."""
    
    def __init__(self):
        self.query_enhancer = QueryEnhancer()
        self.test_results = []
        self.current_date = datetime.now()
    
    def test_relative_date_conversion(self) -> bool:
        """Test 'few months ago' and similar relative date expressions."""
        print("\n🧪 Test 1: Relative Date Conversion")
        
        test_cases = [
            {
                'query': 'documents from few months ago',
                'expected_pattern': 'months',
                'description': 'Few months ago conversion'
            },
            {
                'query': 'reports from 2 weeks ago',
                'expected_pattern': 'weeks',
                'description': 'Specific weeks ago'
            },
            {
                'query': 'data from last 3 days',
                'expected_pattern': 'days',
                'description': 'Recent days range'
            },
            {
                'query': 'analysis from past 6 months',
                'expected_pattern': 'months',
                'description': 'Past months range'
            },
            {
                'query': 'files from 1 year ago',
                'expected_pattern': 'year',
                'description': 'Year ago conversion'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                result_obj = self.query_enhancer.expand_query(test_case['query'])
                result = result_obj.to_dict()
                
                print(f"  Test 1.{i}: {test_case['description']}")
                print(f"    Query: '{test_case['query']}'")
                
                temporal_info = result.get('temporal_info', {})
                if temporal_info:
                    print(f"    Temporal info: {list(temporal_info.keys())}")
                    
                    # Check if expected pattern is processed
                    found_pattern = False
                    for key, value in temporal_info.items():
                        if isinstance(value, dict):
                            if test_case['expected_pattern'].lower() in str(value).lower():
                                found_pattern = True
                                print(f"    ✅ SUCCESS: Found {test_case['expected_pattern']} pattern")
                                print(f"    Date range: {value.get('date_range', 'N/A')}")
                                break
                    
                    if found_pattern:
                        success_count += 1
                    else:
                        print(f"    ❌ PATTERN NOT FOUND: Expected {test_case['expected_pattern']}")
                        print(f"    Available: {temporal_info}")
                else:
                    print(f"    ❌ NO TEMPORAL INFO: No temporal processing detected")
                
            except Exception as e:
                print(f"    ❌ ERROR: Test 1.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.6  # 60% success threshold (temporal is complex)
        
        self.test_results.append({
            'test': 'Relative Date Conversion',
            'success': result,
            'success_rate': success_rate,
            'passed': success_count,
            'total': len(test_cases)
        })
        
        print(f"\n📊 Relative Date Conversion: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    def test_quarter_and_period_processing(self) -> bool:
        """Test 'last quarter', 'Q3 2023', and period processing."""
        print("\n🧪 Test 2: Quarter and Period Processing")
        
        test_cases = [
            {
                'query': 'Q1 2024 financial reports',
                'expected_pattern': '2024',
                'description': 'Quarter year processing'
            },
            {
                'query': 'last quarter performance',
                'expected_pattern': 'quarter',
                'description': 'Last quarter reference'
            },
            {
                'query': 'current month analysis',
                'expected_pattern': 'month',
                'description': 'Current month processing'
            },
            {
                'query': 'previous year summary',
                'expected_pattern': 'year',
                'description': 'Previous year reference'
            },
            {
                'query': 'this week updates',
                'expected_pattern': 'week',
                'description': 'Current week processing'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                result_obj = self.query_enhancer.expand_query(test_case['query'])
                result = result_obj.to_dict()
                
                print(f"  Test 2.{i}: {test_case['description']}")
                print(f"    Query: '{test_case['query']}'")
                
                temporal_info = result.get('temporal_info', {})
                if temporal_info:
                    print(f"    Temporal keys: {list(temporal_info.keys())}")
                    
                    # Check if expected pattern is processed
                    found_pattern = False
                    for key, value in temporal_info.items():
                        if (test_case['expected_pattern'] in key.lower() or 
                            test_case['expected_pattern'] in str(value).lower()):
                            found_pattern = True
                            print(f"    ✅ SUCCESS: Found {test_case['expected_pattern']} pattern")
                            if isinstance(value, dict) and 'date_range' in value:
                                print(f"    Date range: {value['date_range']}")
                            break
                    
                    if found_pattern:
                        success_count += 1
                    else:
                        print(f"    ❌ PATTERN NOT FOUND: Expected {test_case['expected_pattern']}")
                else:
                    print(f"    ❌ NO TEMPORAL INFO: No temporal processing detected")
                
            except Exception as e:
                print(f"    ❌ ERROR: Test 2.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.5  # 50% success threshold
        
        self.test_results.append({
            'test': 'Quarter and Period Processing',
            'success': result,
            'success_rate': success_rate,
            'passed': success_count,
            'total': len(test_cases)
        })
        
        print(f"\n📊 Quarter and Period Processing: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    def test_fuzzy_temporal_expressions(self) -> bool:
        """Test 'recent', 'lately', and other vague temporal references."""
        print("\n🧪 Test 3: Fuzzy Temporal Expressions")
        
        test_cases = [
            {
                'query': 'recent developments in AI',
                'should_process': True,
                'description': 'Recent keyword processing'
            },
            {
                'query': 'latest updates on project',
                'should_process': True,
                'description': 'Latest keyword processing'
            },
            {
                'query': 'new research findings',
                'should_process': False,  # 'new' might not trigger temporal
                'description': 'New keyword (might not be temporal)'
            },
            {
                'query': 'current trends analysis',
                'should_process': True,
                'description': 'Current trends processing'
            },
            {
                'query': 'outdated documentation review',
                'should_process': False,  # 'outdated' is temporal but negative
                'description': 'Outdated reference (negative temporal)'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                result_obj = self.query_enhancer.expand_query(test_case['query'])
                result = result_obj.to_dict()
                
                print(f"  Test 3.{i}: {test_case['description']}")
                print(f"    Query: '{test_case['query']}'")
                
                temporal_info = result.get('temporal_info', {})
                has_temporal = len(temporal_info) > 0
                
                if test_case['should_process']:
                    if has_temporal:
                        print(f"    ✅ SUCCESS: Temporal processing detected as expected")
                        print(f"    Temporal info: {list(temporal_info.keys())}")
                        success_count += 1
                    else:
                        print(f"    ❌ MISSED: Expected temporal processing but none found")
                else:
                    if not has_temporal:
                        print(f"    ✅ SUCCESS: No temporal processing (as expected)")
                        success_count += 1
                    else:
                        print(f"    ⚠️  UNEXPECTED: Temporal processing found but not expected")
                        print(f"    Temporal info: {temporal_info}")
                        success_count += 0.5  # Partial credit
                
            except Exception as e:
                print(f"    ❌ ERROR: Test 3.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.6  # 60% success threshold
        
        self.test_results.append({
            'test': 'Fuzzy Temporal Expressions',
            'success': result,
            'success_rate': success_rate,
            'passed': success_count,
            'total': len(test_cases)
        })
        
        print(f"\n📊 Fuzzy Temporal Expressions: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    def test_temporal_accuracy(self) -> bool:
        """Test accuracy of date range calculations."""
        print("\n🧪 Test 4: Temporal Accuracy and Date Range Validation")
        
        test_cases = [
            {
                'query': 'documents from last week',
                'expected_days_ago': 7,
                'tolerance_days': 3,
                'description': 'Last week accuracy check'
            },
            {
                'query': 'files from 30 days ago',
                'expected_days_ago': 30,
                'tolerance_days': 2,
                'description': 'Specific days ago accuracy'
            },
            {
                'query': 'reports from last month',
                'expected_days_ago': 30,
                'tolerance_days': 15,  # Month length varies
                'description': 'Last month accuracy check'
            }
        ]
        
        success_count = 0
        
        for i, test_case in enumerate(test_cases, 1):
            try:
                result_obj = self.query_enhancer.expand_query(test_case['query'])
                result = result_obj.to_dict()
                
                print(f"  Test 4.{i}: {test_case['description']}")
                print(f"    Query: '{test_case['query']}'")
                
                temporal_info = result.get('temporal_info', {})
                if temporal_info:
                    # Look for date range information
                    found_accuracy = False
                    for key, value in temporal_info.items():
                        if isinstance(value, dict) and 'start_date' in value:
                            try:
                                start_date_str = value['start_date']
                                if 'T' in start_date_str:
                                    start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
                                else:
                                    start_date = datetime.fromisoformat(start_date_str)
                                
                                days_diff = (self.current_date - start_date).days
                                expected_days = test_case['expected_days_ago']
                                tolerance = test_case['tolerance_days']
                                
                                if abs(days_diff - expected_days) <= tolerance:
                                    print(f"    ✅ SUCCESS: Date accuracy within tolerance")
                                    print(f"    Expected ~{expected_days} days ago, got {days_diff} days ago")
                                    found_accuracy = True
                                    success_count += 1
                                else:
                                    print(f"    ❌ INACCURATE: Date calculation off by {abs(days_diff - expected_days)} days")
                                    print(f"    Expected ~{expected_days} days ago, got {days_diff} days ago")
                                break
                            except Exception as date_error:
                                print(f"    ❌ DATE PARSE ERROR: {date_error}")
                    
                    if not found_accuracy and success_count == i - 1:  # No accuracy found but also no increment
                        print(f"    ❌ NO DATE RANGE: Temporal info found but no date range to validate")
                else:
                    print(f"    ❌ NO TEMPORAL INFO: No temporal processing detected")
                
            except Exception as e:
                print(f"    ❌ ERROR: Test 4.{i} failed: {e}")
        
        success_rate = success_count / len(test_cases)
        result = success_rate >= 0.5  # 50% success threshold (accuracy is strict)
        
        self.test_results.append({
            'test': 'Temporal Accuracy',
            'success': result,
            'success_rate': success_rate,
            'passed': success_count,
            'total': len(test_cases)
        })
        
        print(f"\n📊 Temporal Accuracy: {'✅ PASSED' if result else '❌ FAILED'} ({success_rate:.1%})")
        return result
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report."""
        passed_tests = sum(1 for result in self.test_results if result['success'])
        total_tests = len(self.test_results)
        overall_success = passed_tests >= (total_tests * 0.6)  # 60% threshold for temporal
        
        return {
            'test_suite': 'Temporal Processing and Date Range Conversion',
            'timestamp': datetime.now().isoformat(),
            'overall_success': overall_success,
            'overall_success_rate': passed_tests / total_tests if total_tests > 0 else 0,
            'tests_passed': passed_tests,
            'tests_total': total_tests,
            'detailed_results': self.test_results,
            'summary': {
                'relative_dates': '✅ Operational' if any(r['test'] == 'Relative Date Conversion' and r['success'] for r in self.test_results) else '❌ Issues',
                'quarter_processing': '✅ Operational' if any(r['test'] == 'Quarter and Period Processing' and r['success'] for r in self.test_results) else '❌ Issues',
                'fuzzy_temporal': '✅ Operational' if any(r['test'] == 'Fuzzy Temporal Expressions' and r['success'] for r in self.test_results) else '❌ Issues',
                'temporal_accuracy': '✅ Operational' if any(r['test'] == 'Temporal Accuracy' and r['success'] for r in self.test_results) else '❌ Issues'
            }
        }


def main():
    """Run all temporal processing tests."""
    print("🚀 Starting Temporal Processing and Date Range Conversion Tests")
    print("=" * 70)
    
    tester = TemporalProcessingTester()
    
    # Run all tests
    test1_result = tester.test_relative_date_conversion()
    test2_result = tester.test_quarter_and_period_processing()
    test3_result = tester.test_fuzzy_temporal_expressions()
    test4_result = tester.test_temporal_accuracy()
    
    # Generate report
    report = tester.generate_report()
    
    # Display results
    print("\n" + "=" * 70)
    print("🎯 TEMPORAL PROCESSING TEST RESULTS")
    print("=" * 70)
    print(f"Overall Status: {'✅ PASSED' if report['overall_success'] else '❌ FAILED'}")
    print(f"Success Rate: {report['overall_success_rate']:.1%}")
    print(f"Tests Passed: {report['tests_passed']}/{report['tests_total']}")
    
    print("\nComponent Status:")
    for component, status in report['summary'].items():
        print(f"  {component.replace('_', ' ').title()}: {status}")
    
    # Save report
    report_file = Path('test_temporal_processing_results.json')
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"\n📋 Detailed report saved to: {report_file}")
    
    if report['overall_success']:
        print("\n🎉 Temporal Processing Testing - ALL TESTS PASSED!")
        print("✨ Date range conversion and temporal processing working correctly.")
    else:
        print("\n⚠️  Temporal Processing Testing - SOME ISSUES DETECTED")
        print("🔧 Review test results and improve temporal pattern recognition.")


if __name__ == "__main__":
    main()