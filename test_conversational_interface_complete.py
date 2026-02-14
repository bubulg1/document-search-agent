#!/usr/bin/env python3
"""
Comprehensive Conversational Interface Test Suite
=================================================

Master test runner for all conversational interface components.
Tests UI display, message rendering, results integration, and history management.
"""

import sys
import unittest
from pathlib import Path
import time

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Import all test modules
from test_conversation_ui import run_conversation_ui_tests
from test_message_rendering import run_message_rendering_tests
from test_results_integration import run_results_integration_tests
from test_conversation_history import run_conversation_history_tests

from PyQt6.QtWidgets import QApplication


class ConversationalInterfaceTestSuite:
    """Master test suite for conversational interface."""
    
    def __init__(self):
        """Initialize the test suite."""
        self.app = None
        self.setup_qt_application()
        
        self.test_modules = [
            ("Conversation UI", run_conversation_ui_tests),
            ("Message Rendering", run_message_rendering_tests),
            ("Results Integration", run_results_integration_tests),
            ("Conversation History", run_conversation_history_tests)
        ]
        
        self.results = []
    
    def setup_qt_application(self):
        """Set up QApplication for all tests."""
        if not QApplication.instance():
            self.app = QApplication(sys.argv)
        else:
            self.app = QApplication.instance()
    
    def run_all_tests(self):
        """Run all conversational interface tests."""
        print("🎯 CONVERSATIONAL INTERFACE TEST SUITE")
        print("=" * 60)
        print(f"🗓️  Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🖥️  Testing Phase 5 Step 2 Implementation")
        print("=" * 60)
        
        overall_success = True
        
        for test_name, test_function in self.test_modules:
            print(f"\n🚀 Running {test_name} Tests...")
            print("-" * 40)
            
            try:
                start_time = time.time()
                success = test_function()
                end_time = time.time()
                
                duration = end_time - start_time
                
                self.results.append({
                    "name": test_name,
                    "success": success,
                    "duration": duration
                })
                
                if not success:
                    overall_success = False
                    
                print(f"⏱️  Duration: {duration:.2f} seconds")
                print(f"📊 Result: {'✅ PASSED' if success else '❌ FAILED'}")
                
            except Exception as e:
                print(f"🚨 ERROR in {test_name}: {str(e)}")
                self.results.append({
                    "name": test_name,
                    "success": False,
                    "duration": 0,
                    "error": str(e)
                })
                overall_success = False
        
        self.print_final_summary(overall_success)
        return overall_success
    
    def print_final_summary(self, overall_success):
        """Print comprehensive test results summary."""
        print("\n" + "=" * 60)
        print("📋 FINAL TEST RESULTS SUMMARY")
        print("=" * 60)
        
        total_duration = sum(r.get("duration", 0) for r in self.results)
        passed_count = sum(1 for r in self.results if r["success"])
        failed_count = len(self.results) - passed_count
        
        print(f"📊 Overall Statistics:")
        print(f"   • Test Modules: {len(self.results)}")
        print(f"   • Passed: {passed_count}")
        print(f"   • Failed: {failed_count}")
        print(f"   • Total Duration: {total_duration:.2f} seconds")
        print(f"   • Success Rate: {(passed_count/len(self.results)*100):.1f}%")
        
        print(f"\n🎯 Detailed Results:")
        for result in self.results:
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            duration = result.get("duration", 0)
            print(f"   • {result['name']:<25} {status} ({duration:.2f}s)")
            
            if "error" in result:
                print(f"     Error: {result['error']}")
        
        print(f"\n🏆 OVERALL RESULT: {'✅ ALL TESTS PASSED' if overall_success else '❌ SOME TESTS FAILED'}")
        
        if overall_success:
            print("\n🎉 Conversational Interface Implementation Verified!")
            print("   • Chat panel displays correctly")
            print("   • Message bubbles render properly")
            print("   • User/AI message styling works")
            print("   • Search results integrate smoothly")
            print("   • Conversation history functions")
            print("   • Professional chat experience confirmed")
        else:
            print("\n⚠️  Some tests failed. Please review the detailed results above.")
    
    def run_quick_smoke_test(self):
        """Run a quick smoke test of core functionality."""
        print("🔥 QUICK SMOKE TEST - Conversational Interface")
        print("=" * 50)
        
        try:
            # Test basic imports
            from desktop_app.ui.conversation_panel import ConversationPanel
            from desktop_app.ui.conversation_panel import MessageBubble
            from desktop_app.ui.conversation_panel import SearchResultsBubble
            from desktop_app.ui.conversation_panel import TypingIndicator
            
            print("✅ All imports successful")
            
            # Test basic instantiation
            panel = ConversationPanel()
            print("✅ ConversationPanel instantiation successful")
            
            # Test adding messages
            panel.add_user_message("Smoke test message")
            panel.add_ai_response("Smoke test response", typing_delay=False)
            print("✅ Message addition successful")
            
            # Test clearing
            panel.clear_conversation()
            print("✅ Conversation clearing successful")
            
            panel.close()
            print("✅ Panel cleanup successful")
            
            print("\n🎉 SMOKE TEST PASSED - Core functionality verified!")
            return True
            
        except Exception as e:
            print(f"❌ SMOKE TEST FAILED: {str(e)}")
            return False


def main():
    """Main test execution function."""
    if len(sys.argv) > 1 and sys.argv[1] == "--smoke":
        # Run quick smoke test
        suite = ConversationalInterfaceTestSuite()
        success = suite.run_quick_smoke_test()
    else:
        # Run full test suite
        suite = ConversationalInterfaceTestSuite()
        success = suite.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()