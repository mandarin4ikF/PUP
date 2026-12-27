#!/usr/bin/env python3
"""
Test Enhanced Classification System
Verifies improvements in complexity and domain classification accuracy
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.router import RequestRouter
from src.core.agents import MasterOrchestrator
from src.core.enhanced_classifier import EnhancedClassifier

async def test_enhanced_classification():
    """Test the enhanced classification system"""
    print("🚀 Testing Enhanced Multi-Layer Classification System")
    print("="*80)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Test cases that previously failed
    test_cases = [
        # Router complexity classification issues
        ("Напиши стихотворение о весне", "medium", "poetry"),
        ("комплексный анализ методов лечения", "complex", "medicine"),
        ("объясни процесс фотосинтеза", "medium", "biology"),
        ("расскажи об истории Древнего Рима", "medium", "history"),
        
        # Additional challenging cases
        ("подробная диагностика пневмонии", "complex", "medicine"),
        ("исследование роли микробиома", "complex", "biology"),
        ("создай веб-приложение с ИИ", "complex", "code"),
        ("анализ битвы при Ватерлоо", "complex", "history"),
        ("что такое митоз", "simple", "biology"),
        ("привет как дела", "simple", "general")
    ]
    
    print("\n🔍 Testing Enhanced Router Classification:")
    print("-" * 60)
    
    router = RequestRouter()
    router_correct = 0
    
    for query, expected_complexity, expected_domain in test_cases:
        try:
            complexity, model_name, analysis = await router.route(query)
            domain_hints = analysis.get('domain_hints', ['general'])
            predicted_domain = domain_hints[0] if domain_hints else 'general'
            
            complexity_correct = complexity == expected_complexity
            domain_correct = predicted_domain == expected_domain
            
            status_complexity = "✅" if complexity_correct else "❌"
            status_domain = "✅" if domain_correct else "❌"
            
            if complexity_correct:
                router_correct += 1
                
            print(f"{status_complexity} '{query[:40]}...'")
            print(f"    Complexity: {complexity} (expected: {expected_complexity})")
            print(f"    Domain: {predicted_domain} (expected: {expected_domain}) {status_domain}")
            print(f"    Reasoning: {analysis.get('reasoning', 'N/A')[:100]}...")
            print()
            
        except Exception as e:
            print(f"❌ Error testing '{query}': {e}")
    
    router_accuracy = (router_correct / len(test_cases)) * 100
    print(f"📊 Enhanced Router Accuracy: {router_accuracy:.1f}% ({router_correct}/{len(test_cases)})")
    
    print("\n🎭 Testing Agent Domain Classification:")
    print("-" * 60)
    
    master = MasterOrchestrator()
    agent_correct = 0
    
    agent_test_cases = [
        ("объясни процесс фотосинтеза", "biology"),
        ("расскажи об истории Древнего Рима", "history"),
        ("создай калькулятор на Python", "code"),
        ("анализ лечения пневмонии", "medicine"),
        ("напиши стихотворение о любви", "poetry"),
        ("экосистема тропических лесов", "nature"),
        ("принципы работы двигателя", "engineering"),
        ("промышленные роботы", "robotics"),
    ]
    
    for query, expected_domain in agent_test_cases:
        try:
            classified_domain = await master.classify_request(query)
            is_correct = classified_domain == expected_domain
            
            status = "✅" if is_correct else "❌"
            if is_correct:
                agent_correct += 1
                
            print(f"{status} '{query}' -> {classified_domain} (expected: {expected_domain})")
            
        except Exception as e:
            print(f"❌ Error testing '{query}': {e}")
    
    agent_accuracy = (agent_correct / len(agent_test_cases)) * 100
    print(f"\n📊 Enhanced Agent Accuracy: {agent_accuracy:.1f}% ({agent_correct}/{len(agent_test_cases)})")
    
    print("\n🧪 Testing Direct Enhanced Classifier:")
    print("-" * 60)
    
    enhanced_classifier = EnhancedClassifier()
    classifier_correct = 0
    
    for query, expected_complexity, expected_domain in test_cases[:5]:  # Test subset
        try:
            result = await enhanced_classifier.classify(query)
            
            complexity_correct = result.complexity == expected_complexity
            domain_correct = result.domain == expected_domain
            
            if complexity_correct and domain_correct:
                classifier_correct += 1
            
            status = "✅" if (complexity_correct and domain_correct) else "❌"
            print(f"{status} '{query[:40]}...'")
            print(f"    Result: {result.complexity}/{result.domain} (expected: {expected_complexity}/{expected_domain})")
            print(f"    Confidence: {result.confidence:.2f}, Method: {result.method_used}")
            print()
            
        except Exception as e:
            print(f"❌ Error testing '{query}': {e}")
    
    classifier_accuracy = (classifier_correct / 5) * 100
    print(f"📊 Enhanced Classifier Accuracy: {classifier_accuracy:.1f}% ({classifier_correct}/5)")
    
    print("\n🎯 SUMMARY OF IMPROVEMENTS:")
    print("="*80)
    print(f"Enhanced Router Complexity Classification: {router_accuracy:.1f}%")
    print(f"Enhanced Agent Domain Classification: {agent_accuracy:.1f}%") 
    print(f"Direct Enhanced Classifier: {classifier_accuracy:.1f}%")
    
    overall_improvement = (router_accuracy + agent_accuracy + classifier_accuracy) / 3
    print(f"\n🚀 Overall Enhanced System Accuracy: {overall_improvement:.1f}%")
    
    if overall_improvement > 85:
        print("🎉 EXCELLENT: System accuracy significantly improved!")
    elif overall_improvement > 75:
        print("✅ GOOD: System accuracy improved!")
    else:
        print("⚠️ NEEDS WORK: Further improvements needed")

if __name__ == "__main__":
    asyncio.run(test_enhanced_classification())