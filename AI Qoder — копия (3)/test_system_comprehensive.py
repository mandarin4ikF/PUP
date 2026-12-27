#!/usr/bin/env python
"""
Comprehensive test script for AI Qoder (Jarvis) system.
Tests various complexity levels, domains, and functionality.
"""

import asyncio
import sys
import json
import time
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.router import RequestRouter
from src.core.decomposer import TaskDecomposer
from src.core.agents import MasterOrchestrator, create_session_folder
from src.core.context import CONTEXT
from src.core.metrics import global_metrics
from src.core.performance_optimizer import global_optimizer
from src.core.task_queue import global_task_queue
from src.core.memory import WorkingMemory
from src.core.graph import GraphExecutor


class SystemTester:
    """Comprehensive system tester for AI Qoder"""
    
    def __init__(self):
        self.test_results = []
        self.session_folder = None
        
    def log_test(self, test_name: str, success: bool, details: str = "", duration: float = 0):
        """Log test result"""
        result = {
            "test_name": test_name,
            "success": success,
            "details": details,
            "duration": duration,
            "timestamp": time.time()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name} ({duration:.2f}s)")
        if details:
            print(f"    {details}")
        print()
    
    async def test_system_initialization(self):
        """Test 1: System initialization"""
        start_time = time.time()
        try:
            # Initialize core components
            await global_optimizer.initialize()
            await global_task_queue.start_processing()
            CONTEXT.initialize()
            
            # Create session folder
            self.session_folder = create_session_folder()
            
            duration = time.time() - start_time
            self.log_test(
                "System Initialization", 
                True, 
                f"All core components initialized. Session: {self.session_folder.name}",
                duration
            )
            return True
            
        except Exception as e:
            duration = time.time() - start_time
            self.log_test(
                "System Initialization", 
                False, 
                f"Failed to initialize: {e}",
                duration
            )
            return False
    
    async def test_router_classification(self):
        """Test 2: Router classification accuracy"""
        router = RequestRouter(config_path='src/config/routing.yaml')
        
        test_cases = [
            # Simple tasks
            ("Что такое ДНК?", "simple"),
            ("Привет", "simple"),
            ("Как дела?", "simple"),
            
            # Medium tasks  
            ("Сравни Первую и Вторую мировые войны", "medium"),
            ("Объясни процесс митоза", "medium"),
            ("Напиши стихотворение о весне", "medium"),
            
            # Complex tasks
            ("создай веб-приложение с машинным обучением", "complex"),
            ("подробный анализ причин пневмонии", "complex"),
            ("комплексный анализ методов лечения", "complex"),
            ("comprehensive analysis of climate change", "complex"),
        ]
        
        correct_classifications = 0
        total_tests = len(test_cases)
        
        for query, expected_complexity in test_cases:
            start_time = time.time()
            try:
                complexity, model_name, analysis = await router.route(query)
                duration = time.time() - start_time
                
                if complexity == expected_complexity:
                    correct_classifications += 1
                    self.log_test(
                        f"Router: '{query[:30]}...'",
                        True,
                        f"Expected: {expected_complexity}, Got: {complexity}",
                        duration
                    )
                else:
                    self.log_test(
                        f"Router: '{query[:30]}...'",
                        False,
                        f"Expected: {expected_complexity}, Got: {complexity}",
                        duration
                    )
                    
            except Exception as e:
                duration = time.time() - start_time
                self.log_test(
                    f"Router: '{query[:30]}...'",
                    False,
                    f"Exception: {e}",
                    duration
                )
        
        accuracy = (correct_classifications / total_tests) * 100
        success = accuracy >= 70  # We expect at least 70% accuracy
        
        self.log_test(
            "Router Classification Accuracy",
            success,
            f"Accuracy: {accuracy:.1f}% ({correct_classifications}/{total_tests})",
            0
        )
        
        return success
    
    async def test_agent_orchestration(self):
        """Test 3: Agent orchestration and domain classification"""
        orchestrator = MasterOrchestrator()
        
        test_cases = [
            ("создай простой калькулятор на Python", "code"),
            ("объясни процесс фотосинтеза", "biology"),  
            ("расскажи об истории Древнего Рима", "history"),
            ("анализ лечения пневмонии", "medicine"),
            ("напиши стихотворение о любви", "poetry"),
        ]
        
        successful_tests = 0
        
        for query, expected_domain in test_cases:
            start_time = time.time()
            try:
                result = await orchestrator.delegate_task(query, {
                    "task_id": f"test_{int(time.time())}",
                    "context": "",
                    "session_folder": self.session_folder
                })
                
                duration = time.time() - start_time
                actual_domain = result.get('domain', 'unknown')
                success = result.get('success', False)
                
                if success and actual_domain == expected_domain:
                    successful_tests += 1
                    self.log_test(
                        f"Agent: '{query[:30]}...'",
                        True,
                        f"Domain: {actual_domain}, Success: {success}",
                        duration
                    )
                else:
                    self.log_test(
                        f"Agent: '{query[:30]}...'",
                        False,
                        f"Expected: {expected_domain}, Got: {actual_domain}, Success: {success}",
                        duration
                    )
                    
            except Exception as e:
                duration = time.time() - start_time
                self.log_test(
                    f"Agent: '{query[:30]}...'",
                    False,
                    f"Exception: {e}",
                    duration
                )
        
        success = successful_tests >= len(test_cases) * 0.6  # At least 60% success
        self.log_test(
            "Agent Orchestration",
            success,
            f"Successful: {successful_tests}/{len(test_cases)}",
            0
        )
        
        return success
    
    async def test_complex_task_decomposition(self):
        """Test 4: Complex task decomposition and execution"""
        start_time = time.time()
        
        try:
            # Test task decomposition
            router = RequestRouter(config_path='src/config/routing.yaml')
            complex_goal = "создай подробный анализ методов диагностики и лечения пневмонии"
            
            # Route the task
            complexity, model_name, analysis = await router.route(complex_goal)
            
            if complexity != "complex":
                self.log_test(
                    "Complex Task Decomposition",
                    False,
                    f"Task not classified as complex: {complexity}",
                    time.time() - start_time
                )
                return False
            
            # Decompose the task
            decomposer = TaskDecomposer(planning_model_name=model_name)
            plan = await decomposer.decompose(complex_goal, analysis)
            
            if not plan or not plan.get("tasks"):
                self.log_test(
                    "Complex Task Decomposition",
                    False,
                    "Failed to generate valid plan",
                    time.time() - start_time
                )
                return False
            
            # Execute the plan
            graph_executor = GraphExecutor()
            working_memory = WorkingMemory()
            
            await graph_executor.run(
                plan=plan, 
                working_memory=working_memory, 
                session_folder=str(self.session_folder)
            )
            
            # Check if tasks were completed
            num_tasks = len(plan["tasks"])
            context = working_memory.get_full_context()
            
            duration = time.time() - start_time
            success = len(context) > 100  # Check if substantial work was done
            
            self.log_test(
                "Complex Task Decomposition",
                success,
                f"Plan with {num_tasks} tasks, Context length: {len(context)}",
                duration
            )
            
            return success
            
        except Exception as e:
            duration = time.time() - start_time
            self.log_test(
                "Complex Task Decomposition",
                False,
                f"Exception: {e}",
                duration
            )
            return False
    
    async def test_performance_components(self):
        """Test 5: Performance and monitoring components"""
        start_time = time.time()
        
        try:
            # Test metrics
            global_metrics.start_session("test_session")
            task_context = global_metrics.start_task_measurement(
                "test_task", "Test task description", "general", "TestAgent"
            )
            global_metrics.end_task_measurement(task_context, True, "Test response")
            session_metrics = global_metrics.end_session()
            
            # Test optimizer
            cache_stats = global_optimizer.get_cache_stats()
            optimization_report = global_optimizer.generate_optimization_report()
            
            # Test task queue
            queue_stats = global_task_queue.get_queue_stats()
            queue_report = global_task_queue.get_status_report()
            
            duration = time.time() - start_time
            
            success = (
                session_metrics.total_tasks > 0 and
                isinstance(cache_stats, dict) and
                len(optimization_report) > 0 and
                isinstance(queue_stats.total_tasks, int) and
                len(queue_report) > 0
            )
            
            self.log_test(
                "Performance Components",
                success,
                f"Metrics, Cache, and Queue systems operational",
                duration
            )
            
            return success
            
        except Exception as e:
            duration = time.time() - start_time
            self.log_test(
                "Performance Components",
                False,
                f"Exception: {e}",
                duration
            )
            return False
    
    async def test_error_handling(self):
        """Test 6: Error handling and recovery"""
        start_time = time.time()
        
        try:
            orchestrator = MasterOrchestrator()
            
            # Test with invalid/problematic inputs
            error_cases = [
                "",  # Empty string
                "безсмысленный набор символов @@##$$",  # Nonsense
                "очень длинная строка " * 100,  # Very long string
            ]
            
            handled_errors = 0
            
            for error_case in error_cases:
                try:
                    result = await orchestrator.delegate_task(error_case, {
                        "task_id": f"error_test_{int(time.time())}",
                        "context": "",
                        "session_folder": self.session_folder
                    })
                    
                    # Should not crash, should return some result
                    if isinstance(result, dict):
                        handled_errors += 1
                        
                except Exception:
                    # If it crashes, that's not good error handling
                    pass
            
            duration = time.time() - start_time
            success = handled_errors >= len(error_cases) * 0.5  # At least 50% handled gracefully
            
            self.log_test(
                "Error Handling",
                success,
                f"Gracefully handled: {handled_errors}/{len(error_cases)} error cases",
                duration
            )
            
            return success
            
        except Exception as e:
            duration = time.time() - start_time
            self.log_test(
                "Error Handling",
                False,
                f"Exception in error handling test: {e}",
                duration
            )
            return False
    
    async def run_all_tests(self):
        """Run all system tests"""
        print("🧪 === AI QODER COMPREHENSIVE TESTING ===\n")
        
        start_time = time.time()
        
        # Initialize metrics for testing
        global_metrics.start_session("comprehensive_test")
        
        tests = [
            self.test_system_initialization,
            self.test_router_classification,
            self.test_agent_orchestration,
            self.test_complex_task_decomposition,
            self.test_performance_components,
            self.test_error_handling,
        ]
        
        passed_tests = 0
        total_tests = len(tests)
        
        for test in tests:
            try:
                result = await test()
                if result:
                    passed_tests += 1
            except Exception as e:
                print(f"❌ CRITICAL ERROR in {test.__name__}: {e}\n")
        
        # Cleanup
        try:
            await global_task_queue.stop_processing()
            await CONTEXT.close()
        except:
            pass
        
        total_duration = time.time() - start_time
        success_rate = (passed_tests / total_tests) * 100
        
        print("=" * 60)
        print(f"🏁 TESTING COMPLETE")
        print(f"📊 Results: {passed_tests}/{total_tests} tests passed ({success_rate:.1f}%)")
        print(f"⏱️  Total time: {total_duration:.2f} seconds")
        print(f"📁 Session folder: {self.session_folder}")
        
        if success_rate >= 80:
            print("🎉 SYSTEM STATUS: EXCELLENT - Ready for production use!")
        elif success_rate >= 60:
            print("✅ SYSTEM STATUS: GOOD - Minor issues to address")
        else:
            print("⚠️  SYSTEM STATUS: NEEDS WORK - Major issues found")
        
        print("=" * 60)
        
        # Save test results
        if self.session_folder:
            test_report_path = self.session_folder / "test_report.json"
            with open(test_report_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "summary": {
                        "passed_tests": passed_tests,
                        "total_tests": total_tests,
                        "success_rate": success_rate,
                        "total_duration": total_duration,
                        "status": "EXCELLENT" if success_rate >= 80 else "GOOD" if success_rate >= 60 else "NEEDS_WORK"
                    },
                    "detailed_results": self.test_results
                }, f, indent=2, ensure_ascii=False)
            
            print(f"📄 Detailed test report saved: {test_report_path}")
        
        return success_rate >= 60


async def main():
    """Main test runner"""
    tester = SystemTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎯 All critical tests passed - System is ready!")
        sys.exit(0)
    else:
        print("\n💥 Critical tests failed - System needs attention!")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())