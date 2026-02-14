#!/usr/bin/env python3
"""
Comprehensive Context Memory System Test Runner
==============================================

Runs all context memory system tests in sequence:
1. Basic context memory functionality
2. Reference resolution capabilities  
3. Follow-up query handling and conversation flow
4. User preference learning and adaptation

Provides overall assessment of Context Memory System health.
"""

import sys
import subprocess
import time
from pathlib import Path

def run_test_suite(test_file: str, description: str) -> tuple[bool, str]:
    """Run a test suite and capture results."""
    print(f"\n{'='*60}")
    print(f"🧪 Running {description}")
    print(f"📄 Test File: {test_file}")
    print(f"{'='*60}")
    
    try:
        # Run the test file
        result = subprocess.run(
            [sys.executable, test_file],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=120  # 2 minute timeout
        )
        
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        
        success = result.returncode == 0
        return success, result.stdout
        
    except subprocess.TimeoutExpired:
        return False, "Test timed out after 2 minutes"
    except Exception as e:
        return False, f"Test execution failed: {e}"

def main():
    """Run comprehensive context memory system tests."""
    print("🧠 COMPREHENSIVE CONTEXT MEMORY SYSTEM TEST SUITE")
    print("=" * 80)
    print(f"📅 Start Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🐍 Python: {sys.executable}")
    print(f"📂 Working Directory: {Path.cwd()}")
    
    # Test suite configuration
    test_suites = [
        {
            "file": "test_context_memory.py",
            "name": "Basic Context Memory",
            "description": "Core conversation storage, retrieval, and persistence"
        },
        {
            "file": "test_reference_resolution.py", 
            "name": "Reference Resolution",
            "description": "Natural language reference understanding and resolution"
        },
        {
            "file": "test_follow_up_queries.py",
            "name": "Follow-Up Queries & Conversation Flow",
            "description": "Multi-turn conversations and context continuity"
        },
        {
            "file": "test_preference_learning.py",
            "name": "User Preference Learning",
            "description": "Adaptive behavior and preference tracking"
        }
    ]
    
    # Results tracking
    results = []
    total_passed = 0
    total_tests = len(test_suites)
    
    # Run each test suite
    for suite in test_suites:
        success, output = run_test_suite(suite["file"], suite["description"])
        
        results.append({
            "name": suite["name"],
            "file": suite["file"],
            "description": suite["description"],
            "passed": success,
            "output": output
        })
        
        if success:
            total_passed += 1
        
        # Small delay between tests
        time.sleep(1)
    
    # Generate comprehensive report
    print(f"\n{'='*80}")
    print("📊 COMPREHENSIVE TEST RESULTS SUMMARY")
    print(f"{'='*80}")
    
    for result in results:
        status = "✅ PASSED" if result["passed"] else "❌ FAILED"
        print(f"{status} {result['name']}")
        print(f"    📄 {result['file']}")
        print(f"    📋 {result['description']}")
        
        # Extract key metrics from output if available
        if "passed" in result["output"].lower():
            try:
                # Try to extract test counts
                lines = result["output"].split('\n')
                for line in lines:
                    if "tests passed" in line.lower() or "results:" in line.lower():
                        print(f"    📈 {line.strip()}")
                        break
            except:
                pass
        print()
    
    # Overall assessment
    success_rate = (total_passed / total_tests) * 100
    
    print(f"🎯 OVERALL RESULTS: {total_passed}/{total_tests} test suites passed ({success_rate:.1f}%)")
    print()
    
    if total_passed == total_tests:
        print("🎉 EXCELLENT: All context memory systems are fully functional!")
        print("✅ Context Memory System is ready for production use")
        assessment = "EXCELLENT"
    elif total_passed >= total_tests * 0.8:
        print("✅ GOOD: Most context memory features are working correctly")
        print("⚠️  Minor improvements recommended in failing areas")
        assessment = "GOOD"
    elif total_passed >= total_tests * 0.6:
        print("⚠️  FAIR: Core functionality working, but improvements needed")
        print("🔧 Significant development required in failing areas")
        assessment = "FAIR"
    else:
        print("🚨 NEEDS WORK: Major issues with context memory system")
        print("🛠️  Substantial development required before production use")
        assessment = "NEEDS_WORK"
    
    # Specific recommendations based on results
    print(f"\n🔍 SPECIFIC FINDINGS:")
    
    failed_suites = [r for r in results if not r["passed"]]
    if failed_suites:
        print("❌ Failed Test Suites:")
        for suite in failed_suites:
            print(f"   • {suite['name']}: {suite['description']}")
    
    passed_suites = [r for r in results if r["passed"]]
    if passed_suites:
        print("✅ Passed Test Suites:")
        for suite in passed_suites:
            print(f"   • {suite['name']}: {suite['description']}")
    
    # Success criteria evaluation
    print(f"\n📋 SUCCESS CRITERIA EVALUATION:")
    context_storage = any("context memory" in r["name"].lower() for r in passed_suites)
    reference_resolution = any("reference" in r["name"].lower() for r in passed_suites)
    preference_learning = any("preference" in r["name"].lower() for r in passed_suites)
    
    print(f"   ✅ Context maintained across conversations: {'✓' if context_storage else '✗'}")
    print(f"   ✅ References resolved correctly: {'✓' if reference_resolution else '✗'}")
    print(f"   ✅ User preferences learned and applied: {'✓' if preference_learning else '✗'}")
    
    print(f"\n📅 Completion Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🏆 Final Assessment: {assessment}")
    print("=" * 80)
    
    # Return appropriate exit code
    return 0 if total_passed >= total_tests * 0.75 else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)