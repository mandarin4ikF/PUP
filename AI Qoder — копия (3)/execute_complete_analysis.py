#!/usr/bin/env python3
"""
Complete Task Execution Script - Execute All 5 Tasks and Create Final Synthesis
"""

import asyncio
import sys
import json
from pathlib import Path
import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.agents import MasterOrchestrator, create_session_folder
from src.core.memory import WorkingMemory

# The complete improved plan from debate results
IMPROVED_PLAN = {
    "title": "Celiac Disease Treatment Analysis: Improved Comprehensive Plan",
    "tasks": [
        {
            "id": 1,
            "description": "Familiarize with current diagnostic methods for celiac disease",
            "agent": "UniversalAgent",
            "dependencies": []
        },
        {
            "id": 2,
            "description": "Analyze the role of gut microbiome in celiac disease pathophysiology",
            "agent": "UniversalAgent",
            "dependencies": [1]
        },
        {
            "id": 3,
            "description": "Investigate the efficacy and safety of different treatment options (gluten-free diet, medications, lifestyle changes) for patients with celiac disease",
            "agent": "UniversalAgent",
            "dependencies": [2]
        },
        {
            "id": 4,
            "description": "Evaluate the impact of celiac disease on quality of life and mental health, considering the effectiveness of treatment options from task 3",
            "agent": "UniversalAgent",
            "dependencies": [3]
        },
        {
            "id": 5,
            "description": "Develop a comprehensive treatment plan for patients with celiac disease, incorporating findings from previous tasks and considering the impact on quality of life and mental health from task 4",
            "agent": "UniversalAgent",
            "dependencies": [3, 4]
        }
    ]
}

async def execute_complete_plan():
    """Execute all 5 tasks and create final synthesis"""
    print("🚀 Starting Complete Celiac Disease Analysis")
    print("="*80)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Create session folder
    session_folder = create_session_folder()
    print(f"📁 Session folder: {session_folder}")
    
    # Initialize master orchestrator and working memory
    master = MasterOrchestrator()
    working_memory = WorkingMemory()
    
    # Store all task results
    task_results = {}
    task_files = {}
    
    print("\n🔥 EXECUTING ALL TASKS")
    print("="*80)
    
    # Execute tasks in dependency order
    for task in IMPROVED_PLAN["tasks"]:
        task_id = task["id"]
        description = task["description"]
        
        print(f"\n🚀 Task {task_id}: {description}")
        print("-" * 60)
        
        try:
            # Get current context from working memory
            current_context = working_memory.get_full_context()
            
            # Execute task
            result = await master.delegate_task(description, {
                "task_id": task_id,
                "context": current_context,
                "session_folder": session_folder
            })
            
            # Store result
            task_results[task_id] = result
            
            # Display result summary
            print(f"✅ Task {task_id} completed")
            print(f"   Domain: {result.get('domain', 'unknown')}")
            print(f"   Success: {result.get('success', False)}")
            print(f"   Response length: {len(result.get('response', ''))}")
            
            if result.get('file_saved'):
                task_files[task_id] = result['file_saved']
                print(f"   File saved: {result['file_saved']}")
            
            # Add to working memory for next tasks
            working_memory.add_entry(
                source=f"Task-{task_id}-{result.get('domain', 'unknown')}",
                content=result.get('response', ''),
                data_type="task_result"
            )
            
            # Show preview of content
            if result.get('response'):
                preview = result['response'][:300] + ("..." if len(result['response']) > 300 else "")
                print(f"   Content preview: {preview}")
            
        except Exception as e:
            print(f"❌ Error executing Task {task_id}: {e}")
            import traceback
            traceback.print_exc()
            task_results[task_id] = {"error": str(e), "success": False}
    
    print("\n🎯 CREATING FINAL SYNTHESIS")
    print("="*80)
    
    # Prepare synthesis data
    completed_tasks = [tid for tid, result in task_results.items() if result.get('success', False)]
    task_summaries = []
    for tid in completed_tasks:
        task_desc = next((t["description"] for t in IMPROVED_PLAN["tasks"] if t["id"] == tid), f"Task {tid}")
        task_summaries.append(f"Задача {tid}: {task_desc} - ✅ Выполнена")
    
    content_sections = []
    for tid, result in task_results.items():
        if result.get('response'):
            content_sections.append(f"=== ЗАДАЧА {tid} ===\n{result.get('response')}\n")
    
    # Create synthesis prompt  
    synthesis_prompt = f"""
На основе выполненных задач создай комплексный финальный отчёт по целиакии:

ЗАДАЧИ И РЕЗУЛЬТАТЫ:
{chr(10).join(task_summaries)}

СОДЕРЖАНИЕ ОТЧЁТА:
{chr(10).join(content_sections)}

Создай единый комплексный отчёт, который:
1. Интегрирует все полученные данные
2. Показывает связи между диагностикой, микробиомом, лечением и качеством жизни
3. Предоставляет практические рекомендации
4. Содержит выводы и заключения

Структура отчёта:
- Введение и обзор проблемы
- Современные методы диагностики
- Роль микробиома в патофизиологии
- Эффективность различных методов лечения
- Влияние на качество жизни и психическое здоровье
- Комплексный план лечения
- Выводы и рекомендации

Минимум 2000 слов. Научный стиль с практической направленностью.
"""
    
    try:
        print("🧠 Generating comprehensive synthesis...")
        
        synthesis_result = await master.delegate_task(
            "Create comprehensive final report on celiac disease analysis", 
            {
                "task_id": "synthesis",
                "context": synthesis_prompt,
                "session_folder": session_folder
            }
        )
        
        # Save synthesis to special file
        synthesis_file = session_folder / "FINAL_COMPREHENSIVE_REPORT.md"
        
        # Create synthesis content
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        synthesis_content = f"""# Комплексный отчёт: Анализ целиакии

## Метаданные
- Дата создания: {current_time}
- Количество выполненных задач: {len(completed_tasks)} из {len(IMPROVED_PLAN['tasks'])}
- Общий объём данных: {sum([len(r.get('response', '')) for r in task_results.values()])} символов

## Исходные файлы задач
{chr(10).join([f"- Задача {tid}: {path}" for tid, path in task_files.items()])}

## Финальный синтезированный отчёт

{synthesis_result.get('response', 'Ошибка генерации синтеза')}

---
*Отчёт создан автоматически системой Jarvis AI*
"""
        
        synthesis_file.write_text(synthesis_content, encoding='utf-8')
        
        print(f"✅ Final synthesis completed!")
        print(f"📄 Comprehensive report saved: {synthesis_file}")
        print(f"📊 Report length: {len(synthesis_content)} characters")
        
        # Show final summary
        print("\n🎉 EXECUTION SUMMARY")
        print("="*80)
        failed_tasks = [tid for tid, result in task_results.items() if not result.get('success', False)]
        
        print(f"✅ Successfully completed tasks: {completed_tasks}")
        if failed_tasks:
            print(f"❌ Failed tasks: {failed_tasks}")
        print(f"📁 Session folder: {session_folder}")
        print(f"📄 Files created: {len(task_files)} + 1 synthesis report")
        print(f"🎯 Final comprehensive report: {synthesis_file}")
        
        # List all created files
        print("\n📋 All created files:")
        for file_path in session_folder.glob("*"):
            if file_path.is_file():
                size_kb = file_path.stat().st_size / 1024
                print(f"   {file_path.name} ({size_kb:.1f} KB)")
        
    except Exception as e:
        print(f"❌ Error creating synthesis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(execute_complete_plan())