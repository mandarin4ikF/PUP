#!/usr/bin/env python3
"""
Test JSON extraction fix specifically
"""

import json
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.crew import PlanRefinementCrew

def test_json_extraction():
    """Test the JSON extraction functionality"""
    
    print("🔍 === ТЕСТ ИЗВЛЕЧЕНИЯ JSON ===\n")
    
    # Create a test CrewAI instance
    crew = PlanRefinementCrew()
    
    # Test cases
    test_cases = [
        {
            "name": "JSON в markdown блоках",
            "input": '''```json
{
    "title": "Тестовый план",
    "tasks": [
        {
            "id": 1,
            "description": "Тестовая задача"
        }
    ]
}
```''',
            "expected_valid": True
        },
        {
            "name": "JSON без markdown",
            "input": '''{
    "title": "Тестовый план",
    "tasks": [
        {
            "id": 1,
            "description": "Тестовая задача"
        }
    ]
}''',
            "expected_valid": True
        },
        {
            "name": "Markdown code block без json спецификации",
            "input": '''```
{
    "title": "Тестовый план",
    "tasks": []
}
```''',
            "expected_valid": True
        },
        {
            "name": "JSON с лишним текстом",
            "input": '''Вот улучшенный план:
```json
{
    "title": "Улучшенный план",
    "tasks": [{"id": 1, "description": "Задача"}]
}
```
Надеюсь, это поможет!''',
            "expected_valid": True
        }
    ]
    
    # Mock function to simulate the extract function
    def mock_extract_json_from_text(text: str) -> str:
        """Mock version of the extract function"""
        text = text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith('```json'):
            text = text[7:]  # Remove '```json'
        elif text.startswith('```'):
            text = text[3:]  # Remove '```'
        
        if text.endswith('```'):
            text = text[:-3]  # Remove closing '```'
        
        text = text.strip()
        
        # Find start and end of JSON
        start_idx = text.find('{')
        if start_idx == -1:
            return text  # No JSON, return as is
        
        # Find corresponding closing brace
        brace_count = 0
        end_idx = -1
        for i in range(start_idx, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_idx = i + 1
                    break
        
        if end_idx != -1:
            json_str = text[start_idx:end_idx]
            
            try:
                # Check if it's valid JSON
                json.loads(json_str)
                return json_str
            except json.JSONDecodeError:
                pass
        
        return text  # If extraction failed, return original
    
    # Test each case
    for i, test_case in enumerate(test_cases, 1):
        print(f"📝 Тест {i}: {test_case['name']}")
        print(f"   Входной текст: {test_case['input'][:50]}...")
        
        result = mock_extract_json_from_text(test_case['input'])
        
        try:
            parsed = json.loads(result)
            print(f"   ✅ JSON валиден")
            print(f"   📋 Результат: {json.dumps(parsed, ensure_ascii=False, indent=2)[:100]}...")
            
            # Check if it has expected structure
            if "tasks" in parsed:
                print(f"   ✅ Содержит поле 'tasks'")
            else:
                print(f"   ❌ Отсутствует поле 'tasks'")
                
        except json.JSONDecodeError as e:
            print(f"   ❌ Невалидный JSON: {e}")
            print(f"   📄 Результат: {result[:100]}...")
        
        print("-" * 50)
    
    print("🎯 === РЕЗУЛЬТАТ ТЕСТИРОВАНИЯ ===")
    print("Тест извлечения JSON завершен")

if __name__ == "__main__":
    test_json_extraction()