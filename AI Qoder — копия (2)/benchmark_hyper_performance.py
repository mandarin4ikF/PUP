#!/usr/bin/env python3
"""
Comprehensive Performance Benchmark for Classification Systems

Tests all three tiers:
1. Hyper-Speed Classifier (<100μs target)
2. Ultra-Fast Classifier (<10ms target) 
3. Enhanced Classifier (fallback)

Measures:
- Response times (microseconds/milliseconds)
- Accuracy metrics
- Cache hit rates
- Memory usage
- Throughput (requests/second)
"""

import asyncio
import sys
import time
import statistics
import psutil
import gc
from pathlib import Path
from typing import List, Dict, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.hyper_speed_classifier import hyper_speed_classifier
from src.core.ultra_fast_classifier import ultra_fast_classifier
from src.core.enhanced_classifier import EnhancedClassifier
from src.core.router import RequestRouter

# Test dataset with expected results
BENCHMARK_DATASET = [
    # Simple queries (should be <100μs with hyper-speed)
    ("что такое днк", "simple", "biology"),
    ("привет", "simple", "general"),
    ("когда была битва при ватерлоо", "simple", "history"),
    ("hello", "simple", "general"),
    ("как дела", "simple", "general"),
    
    # Medium complexity (should be <1ms)
    ("объясни процесс фотосинтеза", "medium", "biology"),
    ("напиши стихотворение о весне", "medium", "poetry"),
    ("сравни римскую и греческую империи", "medium", "history"),
    ("создай простой калькулятор", "medium", "code"),
    ("расскажи о квантовой механике", "medium", "physics"),
    
    # Complex queries (should maintain accuracy)
    ("комплексный анализ методов лечения целиакии", "complex", "medicine"),
    ("создай веб-приложение с машинным обучением", "complex", "code"),
    ("подробный анализ микробиома кишечника", "complex", "biology"),
    ("разработай систему искусственного интеллекта", "complex", "code"),
    ("исследование влияния климата на цивилизации", "complex", "history"),
    
    # Edge cases for accuracy testing
    ("микробиом при целиакии", "medium", "medicine"),
    ("робототехника в медицине", "medium", "robotics"),
    ("химические реакции в организме", "medium", "chemistry"),
    ("программирование нейронных сетей", "complex", "code"),
    ("экосистема тропических лесов", "medium", "nature"),
]

class PerformanceBenchmark:
    """Comprehensive performance benchmark suite"""
    
    def __init__(self):
        self.results = {
            'hyper_speed': [],
            'ultra_fast': [],
            'enhanced': [],
            'router': []
        }
        self.accuracy_results = {
            'hyper_speed': {'correct_complexity': 0, 'correct_domain': 0, 'total': 0},
            'ultra_fast': {'correct_complexity': 0, 'correct_domain': 0, 'total': 0},
            'enhanced': {'correct_complexity': 0, 'correct_domain': 0, 'total': 0},
            'router': {'correct_complexity': 0, 'correct_domain': 0, 'total': 0}
        }
        
    async def benchmark_hyper_speed(self, test_cases: List[tuple]) -> Dict[str, Any]:
        """Benchmark hyper-speed classifier"""
        print("🚀 Benchmarking Hyper-Speed Classifier...")
        print("=" * 60)
        
        times = []
        correct_complexity = 0
        correct_domain = 0
        
        for query, expected_complexity, expected_domain in test_cases:
            # Warm-up call
            await hyper_speed_classifier.classify_hyper_speed(query)
            
            # Measured call
            start_time = time.perf_counter()
            result = await hyper_speed_classifier.classify_hyper_speed(query)
            end_time = time.perf_counter()
            
            response_time_us = (end_time - start_time) * 1_000_000
            times.append(response_time_us)
            
            # Check accuracy
            if result.complexity == expected_complexity:
                correct_complexity += 1
            if result.domain == expected_domain:
                correct_domain += 1
            
            print(f"  📝 '{query[:40]}...'")
            print(f"     Result: {result.complexity}/{result.domain} (expected: {expected_complexity}/{expected_domain})")
            print(f"     Time: {response_time_us:.0f}μs, Confidence: {result.confidence:.2f}, Cache: {result.cache_hit}")
        
        stats = hyper_speed_classifier.get_performance_stats()
        
        return {
            'avg_time_us': statistics.mean(times),
            'min_time_us': min(times),
            'max_time_us': max(times),
            'median_time_us': statistics.median(times),
            'accuracy_complexity': (correct_complexity / len(test_cases)) * 100,
            'accuracy_domain': (correct_domain / len(test_cases)) * 100,
            'cache_hit_rate': stats['cache_hit_rate_percent'],
            'total_requests': stats['total_requests'],
            'bloom_saves': stats['bloom_filter_saves']
        }
    
    async def benchmark_ultra_fast(self, test_cases: List[tuple]) -> Dict[str, Any]:
        """Benchmark ultra-fast classifier"""
        print("\n⚡ Benchmarking Ultra-Fast Classifier...")
        print("=" * 60)
        
        times = []
        correct_complexity = 0
        correct_domain = 0
        
        for query, expected_complexity, expected_domain in test_cases:
            # Warm-up call
            await ultra_fast_classifier.classify_ultra_fast(query)
            
            # Measured call
            start_time = time.perf_counter()
            result = await ultra_fast_classifier.classify_ultra_fast(query)
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            times.append(response_time_ms)
            
            # Check accuracy
            if result.complexity == expected_complexity:
                correct_complexity += 1
            if result.domain == expected_domain:
                correct_domain += 1
            
            print(f"  📝 '{query[:40]}...'")
            print(f"     Result: {result.complexity}/{result.domain} (expected: {expected_complexity}/{expected_domain})")
            print(f"     Time: {response_time_ms:.1f}ms, Confidence: {result.confidence:.2f}")
        
        stats = ultra_fast_classifier.get_cache_stats()
        
        return {
            'avg_time_ms': statistics.mean(times),
            'min_time_ms': min(times),
            'max_time_ms': max(times),
            'median_time_ms': statistics.median(times),
            'accuracy_complexity': (correct_complexity / len(test_cases)) * 100,
            'accuracy_domain': (correct_domain / len(test_cases)) * 100,
            'cache_size': stats['cache_size']
        }
    
    async def benchmark_enhanced(self, test_cases: List[tuple]) -> Dict[str, Any]:
        """Benchmark enhanced classifier"""
        print("\n🧠 Benchmarking Enhanced Classifier...")
        print("=" * 60)
        
        enhanced_classifier = EnhancedClassifier()
        times = []
        correct_complexity = 0
        correct_domain = 0
        
        for query, expected_complexity, expected_domain in test_cases:
            start_time = time.perf_counter()
            result = await enhanced_classifier.classify(query)
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            times.append(response_time_ms)
            
            # Check accuracy
            if result.complexity == expected_complexity:
                correct_complexity += 1
            if result.domain == expected_domain:
                correct_domain += 1
            
            print(f"  📝 '{query[:40]}...'")
            print(f"     Result: {result.complexity}/{result.domain} (expected: {expected_complexity}/{expected_domain})")
            print(f"     Time: {response_time_ms:.1f}ms, Confidence: {result.confidence:.2f}, Method: {result.method_used}")
        
        return {
            'avg_time_ms': statistics.mean(times),
            'min_time_ms': min(times),
            'max_time_ms': max(times),
            'median_time_ms': statistics.median(times),
            'accuracy_complexity': (correct_complexity / len(test_cases)) * 100,
            'accuracy_domain': (correct_domain / len(test_cases)) * 100
        }
    
    async def benchmark_router(self, test_cases: List[tuple]) -> Dict[str, Any]:
        """Benchmark complete router with multi-tier classification"""
        print("\n🎯 Benchmarking Multi-Tier Router...")
        print("=" * 60)
        
        router = RequestRouter()
        times = []
        correct_complexity = 0
        
        for query, expected_complexity, expected_domain in test_cases:
            start_time = time.perf_counter()
            complexity, model_name, analysis = await router.route(query)
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            times.append(response_time_ms)
            
            # Check accuracy
            if complexity == expected_complexity:
                correct_complexity += 1
            
            print(f"  📝 '{query[:40]}...'")
            print(f"     Result: {complexity} (expected: {expected_complexity})")
            print(f"     Time: {response_time_ms:.1f}ms, Model: {model_name}")
            print(f"     Reasoning: {analysis.get('reasoning', 'N/A')[:100]}...")
        
        return {
            'avg_time_ms': statistics.mean(times),
            'min_time_ms': min(times),
            'max_time_ms': max(times),
            'median_time_ms': statistics.median(times),
            'accuracy_complexity': (correct_complexity / len(test_cases)) * 100
        }
    
    async def stress_test(self, iterations: int = 1000) -> Dict[str, Any]:
        """Stress test with high load"""
        print(f"\n💪 Stress Testing ({iterations} iterations)...")
        print("=" * 60)
        
        test_query = "комплексный анализ методов лечения целиакии"
        
        # Test hyper-speed under load
        print("🚀 Hyper-Speed Stress Test...")
        start_time = time.perf_counter()
        
        tasks = []
        for _ in range(iterations):
            task = hyper_speed_classifier.classify_hyper_speed(test_query)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        end_time = time.perf_counter()
        
        total_time = end_time - start_time
        requests_per_second = iterations / total_time
        avg_time_us = statistics.mean([r.processing_time_us for r in results])
        
        print(f"   ✅ Completed {iterations} requests in {total_time:.2f}s")
        print(f"   📊 Throughput: {requests_per_second:.0f} requests/second")
        print(f"   ⏱️  Average time: {avg_time_us:.0f}μs")
        
        return {
            'throughput_rps': requests_per_second,
            'total_time_s': total_time,
            'avg_response_time_us': avg_time_us,
            'cache_hit_rate': hyper_speed_classifier.get_performance_stats()['cache_hit_rate_percent']
        }
    
    def get_memory_usage(self) -> Dict[str, float]:
        """Get current memory usage"""
        process = psutil.Process()
        memory_info = process.memory_info()
        
        return {
            'rss_mb': memory_info.rss / (1024 * 1024),
            'vms_mb': memory_info.vms / (1024 * 1024),
            'percent': process.memory_percent()
        }
    
    async def run_comprehensive_benchmark(self):
        """Run complete benchmark suite"""
        print("🏁 Starting Comprehensive Classification Performance Benchmark")
        print("=" * 80)
        
        # Initialize context
        if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
            CONTEXT.initialize()
        
        # Measure initial memory
        initial_memory = self.get_memory_usage()
        print(f"📊 Initial Memory: {initial_memory['rss_mb']:.1f} MB")
        
        # Run benchmarks
        hyper_results = await self.benchmark_hyper_speed(BENCHMARK_DATASET)
        ultra_results = await self.benchmark_ultra_fast(BENCHMARK_DATASET)
        enhanced_results = await self.benchmark_enhanced(BENCHMARK_DATASET)
        router_results = await self.benchmark_router(BENCHMARK_DATASET)
        
        # Stress test
        stress_results = await self.stress_test(1000)
        
        # Final memory measurement
        final_memory = self.get_memory_usage()
        
        # Generate comprehensive report
        print("\n🎉 COMPREHENSIVE PERFORMANCE REPORT")
        print("=" * 80)
        
        print(f"\n🚀 HYPER-SPEED CLASSIFIER:")
        print(f"   Average Response Time: {hyper_results['avg_time_us']:.0f}μs")
        print(f"   Min/Max Time: {hyper_results['min_time_us']:.0f}μs / {hyper_results['max_time_us']:.0f}μs")
        print(f"   Complexity Accuracy: {hyper_results['accuracy_complexity']:.1f}%")
        print(f"   Domain Accuracy: {hyper_results['accuracy_domain']:.1f}%")
        print(f"   Cache Hit Rate: {hyper_results['cache_hit_rate']:.1f}%")
        print(f"   Bloom Filter Saves: {hyper_results['bloom_saves']}")
        
        print(f"\n⚡ ULTRA-FAST CLASSIFIER:")
        print(f"   Average Response Time: {ultra_results['avg_time_ms']:.1f}ms")
        print(f"   Min/Max Time: {ultra_results['min_time_ms']:.1f}ms / {ultra_results['max_time_ms']:.1f}ms")
        print(f"   Complexity Accuracy: {ultra_results['accuracy_complexity']:.1f}%")
        print(f"   Domain Accuracy: {ultra_results['accuracy_domain']:.1f}%")
        
        print(f"\n🧠 ENHANCED CLASSIFIER:")
        print(f"   Average Response Time: {enhanced_results['avg_time_ms']:.1f}ms")
        print(f"   Complexity Accuracy: {enhanced_results['accuracy_complexity']:.1f}%")
        print(f"   Domain Accuracy: {enhanced_results['accuracy_domain']:.1f}%")
        
        print(f"\n🎯 MULTI-TIER ROUTER:")
        print(f"   Average Response Time: {router_results['avg_time_ms']:.1f}ms")
        print(f"   Complexity Accuracy: {router_results['accuracy_complexity']:.1f}%")
        
        print(f"\n💪 STRESS TEST RESULTS:")
        print(f"   Throughput: {stress_results['throughput_rps']:.0f} requests/second")
        print(f"   Average Response: {stress_results['avg_response_time_us']:.0f}μs")
        print(f"   Cache Hit Rate: {stress_results['cache_hit_rate']:.1f}%")
        
        print(f"\n📊 MEMORY USAGE:")
        print(f"   Initial: {initial_memory['rss_mb']:.1f} MB")
        print(f"   Final: {final_memory['rss_mb']:.1f} MB")
        print(f"   Increase: {final_memory['rss_mb'] - initial_memory['rss_mb']:.1f} MB")
        
        # Performance comparison
        print(f"\n⚡ SPEED COMPARISON:")
        hyper_speed_factor = enhanced_results['avg_time_ms'] * 1000 / hyper_results['avg_time_us']
        ultra_speed_factor = enhanced_results['avg_time_ms'] / ultra_results['avg_time_ms']
        
        print(f"   Hyper-Speed vs Enhanced: {hyper_speed_factor:.0f}x faster")
        print(f"   Ultra-Fast vs Enhanced: {ultra_speed_factor:.1f}x faster")
        
        # Target achievement
        print(f"\n🎯 TARGET ACHIEVEMENT:")
        hyper_target_achieved = hyper_results['avg_time_us'] < 100
        ultra_target_achieved = ultra_results['avg_time_ms'] < 10
        accuracy_target_achieved = hyper_results['accuracy_complexity'] > 95
        
        print(f"   Hyper-Speed <100μs: {'✅' if hyper_target_achieved else '❌'} ({hyper_results['avg_time_us']:.0f}μs)")
        print(f"   Ultra-Fast <10ms: {'✅' if ultra_target_achieved else '❌'} ({ultra_results['avg_time_ms']:.1f}ms)")
        print(f"   Accuracy >95%: {'✅' if accuracy_target_achieved else '❌'} ({hyper_results['accuracy_complexity']:.1f}%)")
        
        # Overall assessment
        targets_met = sum([hyper_target_achieved, ultra_target_achieved, accuracy_target_achieved])
        
        if targets_met == 3:
            print(f"\n🏆 OUTSTANDING: All performance targets exceeded!")
        elif targets_met == 2:
            print(f"\n🎯 EXCELLENT: Most performance targets achieved!")
        elif targets_met == 1:
            print(f"\n👍 GOOD: Some performance targets achieved!")
        else:
            print(f"\n⚠️ NEEDS IMPROVEMENT: Performance targets not met!")

if __name__ == "__main__":
    benchmark = PerformanceBenchmark()
    asyncio.run(benchmark.run_comprehensive_benchmark())