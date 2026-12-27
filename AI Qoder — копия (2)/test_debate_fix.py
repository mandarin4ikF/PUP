#!/usr/bin/env python3
"""
Test script to verify the debate system fix.
Tests that the debate system analyzes actual content, not hardcoded examples.
"""

import asyncio
import json
from pathlib import Path
from src.core.context import CONTEXT
from src.core.debate_system import DebateSystem

async def test_debate_fix():
    """Test that debate system analyzes actual content instead of hardcoded examples."""
    
    print("🧪 === TESTING DEBATE SYSTEM FIX ===")
    
    # Initialize system
    CONTEXT.initialize()
    print("✅ System initialized")
    
    # Create test content about a realistic task (NOT hardcoded examples)
    test_task_content = """
    Создание веб-приложения для управления задачами:
    
    1. Разработка frontend на React
    2. Создание API на Node.js 
    3. Настройка базы данных MongoDB
    4. Реализация системы аутентификации
    5. Добавление функций создания, редактирования и удаления задач
    
    Ожидаемый результат: полностью функциональное веб-приложение
    с современным интерфейсом и надежным бэкендом.
    """
    
    # Create debate system
    debate_system = DebateSystem()
    print("🤖 Debate system created")
    
    # Run debate on actual task content
    print("🎭 Starting debate on actual task content...")
    debate_result = await debate_system.conduct_debate(
        topic="Testing: Web Application Development Plan",
        solution=test_task_content,
        context="Test to verify debate system analyzes actual content"
    )
    
    if debate_result["success"]:
        print("✅ Debate completed successfully")
        
        # Check that result doesn't contain hardcoded examples
        fact_issues = debate_result.get('fact_check_issues', '').lower()
        logic_issues = debate_result.get('logic_check_issues', '').lower()
        improved_response = debate_result.get('improved_response', '').lower()
        
        # Keywords from old hardcoded examples that should NOT be present
        hardcoded_keywords = [
            'наполеон', 'napoleon', 'ватерлоо', 'waterloo',
            'питон', 'python', 'covid-19', '1991', '1995', '2019'
        ]
        
        found_hardcoded = []
        for keyword in hardcoded_keywords:
            if (keyword in fact_issues or 
                keyword in logic_issues or 
                keyword in improved_response):
                found_hardcoded.append(keyword)
        
        if found_hardcoded:
            print(f"❌ PROBLEM: Found hardcoded examples: {found_hardcoded}")
            print("The debate system is still analyzing hardcoded content!")
        else:
            print("✅ SUCCESS: No hardcoded examples found!")
            print("The debate system correctly analyzed only the provided content.")
        
        # Check that content is about the actual task
        task_keywords = ['react', 'node.js', 'mongodb', 'веб', 'приложение', 'задач']
        found_task_content = []
        for keyword in task_keywords:
            if (keyword in fact_issues or 
                keyword in logic_issues or 
                keyword in improved_response):
                found_task_content.append(keyword)
        
        if found_task_content:
            print(f"✅ GOOD: Found actual task content analysis: {found_task_content}")
        else:
            print("⚠️ WARNING: Debate system might not be analyzing the actual content properly")
        
        # Create session folder for saving results
        session_folder = Path("jarvis_workspace") / "test_debate_fix"
        session_folder.mkdir(exist_ok=True)
        
        # Save results
        result_file = debate_system.save_debate_results(debate_result, str(session_folder))
        if result_file:
            print(f"📁 Results saved to: {result_file}")
        
        print("\n📊 === SUMMARY ===")
        print(f"Original content: {len(test_task_content)} characters")
        print(f"Fact check: {len(fact_issues)} characters")  
        print(f"Logic check: {len(logic_issues)} characters")
        print(f"Final response: {len(improved_response)} characters")
        
    else:
        print(f"❌ Debate failed: {debate_result.get('error', 'Unknown error')}")

if __name__ == "__main__":
    asyncio.run(test_debate_fix())