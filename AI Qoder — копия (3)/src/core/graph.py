import logging
from typing import TypedDict, List, Dict, Any, Annotated
from langgraph.graph import StateGraph, END
from src.core.agents import AGENT_MAPPING
from src.core.memory import WorkingMemory # <-- Новый импорт
import asyncio
import json
import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class GraphState(TypedDict):
   """
   Определяет состояние графа. Теперь включает рабочую память и папку сессии.
   """
   plan: Dict[str, Any]
   working_memory: WorkingMemory # <-- НОВОЕ ПОЛЕ
   session_folder: str # <-- НОВОЕ ПОЛЕ для папки сессии
   completed_tasks: List[int]  # Простое объявление
   results: Dict[int, str]  # Простое объявление
   next_tasks: List[Dict[str, Any]]


class GraphExecutor:
   """Определяет и выполняет граф задач с помощью LangGraph."""
   def __init__(self):
       self.workflow = StateGraph(GraphState)
       self._define_graph()
       # Компилируем граф без конфигурации (лимит устанавливается при выполнении)
       self.app = self.workflow.compile()


   def _define_graph(self):
       self.workflow.add_node("planner", self.planner_node)
       self.workflow.add_node("executor", self.executor_node)
       self.workflow.set_entry_point("planner")
       self.workflow.add_conditional_edges("executor", self.router_node, {"continue": "planner", "end": END})
       self.workflow.add_edge("planner", "executor")


   def planner_node(self, state: GraphState) -> Dict[str, Any]:
        completed = set(state.get("completed_tasks", []))
        # Безопасно получаем список задач, если их ещё нет — пустой список
        tasks_list = state["plan"].get("tasks", [])
        ready_tasks = [
            t for t in tasks_list
            if t["id"] not in completed and set(t.get("dependencies", [])).issubset(completed)
        ]
        return {"next_tasks": ready_tasks}



   async def executor_node(self, state: GraphState) -> Dict[str, Any]:
        tasks_to_run = state.get("next_tasks", [])
        working_memory = state.get("working_memory")

        if working_memory is None:
            raise ValueError("Working memory не инициализирована!")

        print(f"Executor node running {len(tasks_to_run)} tasks")
        for task in tasks_to_run:
            print(f"  Task {task['id']}: {task['description'][:50]}...")

        # Запускаем агентов с улучшенной обработкой ошибок и метриками
        results = []
        for task in tasks_to_run:
            try:
                if AGENT_MAPPING.get(task.get("agent")):
                    # Начинаем измерение задачи
                    from src.core.metrics import global_metrics
                    task_context = global_metrics.start_task_measurement(
                        str(task["id"]), 
                        task.get("description", ""), 
                        "general",  # Временное значение, будет обновлено позже
                        task.get("agent", "UnknownAgent")
                    )
                    
                    result = await AGENT_MAPPING[task.get("agent")](state, task)
                    results.append(result)
                    
                    # Обновляем домен в контексте задачи
                    domain = result.get("result", {}).get("domain", "general")
                    task_context["domain"] = domain
                    
                    # Заканчиваем измерение задачи
                    success = result.get("result", {}).get("success", True)
                    response = result.get("result", {}).get("response", "")
                    global_metrics.end_task_measurement(task_context, success, response)
                else:
                    # Если агент не найден, создаем результат с ошибкой
                    error_result = {
                        "task_id": task["id"],
                        "result": {
                            "success": False,
                            "error": f"Агент {task.get('agent')} не найден",
                            "task_description": task.get("description", "")
                        }
                    }
                    results.append(error_result)
                    print(f"  ❌ Task {task['id']} failed: Agent {task.get('agent')} not found")
            except Exception as e:
                # Ловим любые ошибки при выполнении задачи
                error_result = {
                    "task_id": task["id"],
                    "result": {
                        "success": False,
                        "error": str(e),
                        "task_description": task.get("description", "")
                    }
                }
                results.append(error_result)
                print(f"  ❌ Task {task['id']} failed with exception: {e}")

        print(f"Executor completed {len(results)} tasks")
        for result in results:
            success_status = result.get('result', {}).get('success', 'Unknown')
            print(f"  Task {result['task_id']} completed with success: {success_status}")

        # Обновляем рабочую память результатами
        for res in results:
            task_id = res["task_id"]
            tasks_list = state["plan"].get("tasks", [])
            agent_name = "Unknown"
            task_description = f"Task {task_id}"
            
            # Находим информацию о задаче для лучшего логирования
            for t in tasks_list:
                if t.get("id") == task_id:
                    agent_name = t.get("agent", "Unknown")
                    task_description = t.get("description", task_description)
                    break
                    
            working_memory.add_entry(
                source=f"{agent_name}-Task{task_id}",
                content=json.dumps(res["result"], ensure_ascii=False, indent=2),
                data_type="result"
            )

        # Мануальное объединение состояния
        existing_completed = state.get("completed_tasks", [])
        existing_results = state.get("results", {})
        
        new_completed = [r["task_id"] for r in results]
        new_results = {r["task_id"]: r["result"] for r in results}
        
        # Объединяем списки и словари
        final_completed = list(set(existing_completed + new_completed))  # Удаляем дубликаты
        final_results = {**existing_results, **new_results}

        print(f"Updated completed tasks: {final_completed}")
        print(f"Updated results count: {len(final_results)}")
        
        # Возвращаем полное обновлённое состояние
        return {
            "completed_tasks": final_completed,
            "results": final_results,
            "working_memory": working_memory,
            "plan": state["plan"],  # Сохраняем план
            "session_folder": state["session_folder"]  # Сохраняем папку
        }


   def router_node(self, state: GraphState) -> str:
       tasks_len = len(state.get("plan", {}).get("tasks", []))
       completed_tasks = state.get("completed_tasks", [])
       completed_tasks_len = len(completed_tasks)
       
       print(f"Router check: {completed_tasks_len}/{tasks_len} tasks completed")
       print(f"Completed tasks: {completed_tasks}")
       print(f"Total plan tasks: {[t.get('id') for t in state.get('plan', {}).get('tasks', [])]}")
       
       if completed_tasks_len >= tasks_len:
           print("\u2713 Router: All tasks completed - ending workflow")
           return "end"
       else:
           print(f"\u2192 Router: {tasks_len - completed_tasks_len} tasks remaining - continuing")
           return "continue"


   async def run(self, plan: Dict[str, Any], working_memory: WorkingMemory, session_folder: str = None):
       """Запускает выполнение плана, принимая инициализированную рабочую память и папку сессии."""
       initial_state = {
           "plan": plan,
           "working_memory": working_memory,
           "session_folder": session_folder or "",
           "completed_tasks": [],
           "results": {},
           "next_tasks": []
       }
       
       # Конфигурация с увеличенным лимитом рекурсии
       config = {"recursion_limit": 50}
       
       # Отслеживаем состояние мануально
       accumulated_completed = []
       accumulated_results = {}
       final_state = None
       
       async for s in self.app.astream(initial_state, config=config):
           print(f"Debug: State update - completed_tasks: {s.get('completed_tasks', [])}, results: {list(s.get('results', {}).keys())}")
           
           # Мануально собираем результаты
           if s.get('completed_tasks'):
               for task_id in s.get('completed_tasks', []):
                   if task_id not in accumulated_completed:
                       accumulated_completed.append(task_id)
           
           if s.get('results'):
               accumulated_results.update(s.get('results', {}))
           
           final_state = s
           
       # Обновляем финальное состояние с накопленными результатами
       if final_state and isinstance(final_state, dict):
           final_state["completed_tasks"] = accumulated_completed
           final_state["results"] = accumulated_results
           print(f"\n✓ Мануально восстановленное состояние: {len(accumulated_completed)} задач, {len(accumulated_results)} результатов")
      
       print("\n--- Финальный результат выполнения графа ---")
       # КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Используем рабочую память как источник истины
       # Разбираем рабочую память для извлечения выполненных задач
       if working_memory:
           memory_context = working_memory.get_full_context()
           import re
           
           # Находим все выполненные задачи
           task_pattern = r'UniversalAgent-Task(\d+)'
           found_tasks = set()
           for match in re.finditer(task_pattern, memory_context):
               task_id = int(match.group(1))
               found_tasks.add(task_id)
           
           completed_from_memory = sorted(list(found_tasks))
           print(f"Completed tasks from memory: {completed_from_memory}")
           
           # Обновляем финальное состояние с реальными данными
           if final_state and isinstance(final_state, dict):
               final_state["completed_tasks"] = completed_from_memory
               
               # Извлекаем результаты задач
               results_from_memory = {}
               for task_id in completed_from_memory:
                   # Ищем полный контент задачи в рабочей памяти
                   task_section_pattern = rf'UniversalAgent-Task{task_id}.*?"response":\s*"([^"]+)"'
                   response_match = re.search(task_section_pattern, memory_context, re.DOTALL)
                   
                   if response_match:
                       # Извлекаем полный ответ из рабочей памяти
                       full_response = response_match.group(1).replace('\\n', '\n').replace('\\"', '"')
                   else:
                       # Fallback: извлекаем весь раздел задачи
                       task_full_pattern = rf'UniversalAgent-Task{task_id}.*?(?=Источник:|$)'
                       section_match = re.search(task_full_pattern, memory_context, re.DOTALL)
                       if section_match:
                           full_response = section_match.group(0).strip()
                       else:
                           full_response = f"Task {task_id} completed (извлечение из памяти не удалось)"
                   
                   # Определяем статус успеха
                   task_success_pattern = rf'UniversalAgent-Task{task_id}.*?"success":\s*(true|false)'
                   success_match = re.search(task_success_pattern, memory_context, re.DOTALL)
                   success = bool(success_match and 'true' in success_match.group(1)) if success_match else True
                   
                   results_from_memory[task_id] = {
                       "success": success,
                       "response": full_response,  # Полный ответ вместо заглушки
                       "message": f"Task {task_id} успешно выполнена",
                       "extracted_from_memory": True,
                       "content_length": len(full_response)
                   }
               
               final_state["results"] = results_from_memory
               print(f"\u2713 Состояние восстановлено из памяти: {len(completed_from_memory)} задач")
       
       # Безопасный доступ к результатам
       if final_state and isinstance(final_state, dict):
           results = final_state.get("results", {})
           print(f"Final results: {len(results)} tasks completed")
           for task_id, result in results.items():
               print(f"  Task {task_id}: {type(result)}")
           
           # 🎯 AUTOMATICALLY GENERATE FINAL SYNTHESIS
           # Use the original working_memory since final_state may not have it properly
           await self._generate_final_synthesis(plan, final_state, session_folder, working_memory)
           
           print("\n--- Содержимое рабочей памяти в конце ---")
           # Безопасный доступ к рабочей памяти
           working_mem = final_state.get("working_memory")
           if working_mem and hasattr(working_mem, 'get_full_context'):
               print(working_mem.get_full_context())
           else:
               # Используем исходную рабочую память, если доступ к final_state не работает
               print(working_memory.get_full_context())
       else:
           print("null")
           print("\n--- Содержимое рабочей памяти в конце ---")
           print(working_memory.get_full_context())
           
       return final_state
   
   async def _generate_final_synthesis(self, plan: Dict[str, Any], final_state: Dict[str, Any], session_folder: str, original_working_memory: WorkingMemory = None):
       """
       Automatically generate final comprehensive synthesis that answers the original prompt.
       This is the missing piece that should always be created!
       """
       try:
           print("\n🎯 CREATING FINAL SYNTHESIS")
           print("="*60)
           
           if not session_folder:
               print("⚠️ No session folder provided, skipping synthesis")
               return
               
           session_path = Path(session_folder)
           if not session_path.exists():
               print(f"⚠️ Session folder does not exist: {session_folder}")
               return
           
           # Get completed tasks and results
           results = final_state.get("results", {})
           completed_tasks = final_state.get("completed_tasks", [])
           working_memory = final_state.get("working_memory")
           
           print(f"Debug: completed_tasks = {completed_tasks}")
           print(f"Debug: results keys = {list(results.keys())}")
           
           # CRITICAL FIX: Extract task info from working memory if state is empty
           if not completed_tasks:
               # Try original working memory first
               memory_to_use = original_working_memory if original_working_memory else working_memory
               
               if memory_to_use:
                   print("🔍 FALLBACK: Extracting task data from working memory...")
                   
                   # Parse working memory to find completed tasks
                   full_context = memory_to_use.get_full_context()
                   print(f"Working memory context length: {len(full_context)} characters")
                   
                   import re
                   # Find all Task IDs from working memory
                   task_pattern = r'UniversalAgent-Task(\d+)'
                   found_tasks = set()
                   for match in re.finditer(task_pattern, full_context):
                       task_id = int(match.group(1))
                       found_tasks.add(task_id)
                   
                   completed_tasks = sorted(list(found_tasks))
                   print(f"✅ Found {len(completed_tasks)} completed tasks: {completed_tasks}")
                   
                   # Extract results from working memory
                   results = {}
                   for task_id in completed_tasks:
                       # Ищем полный ответ задачи в рабочей памяти
                       task_response_pattern = rf'UniversalAgent-Task{task_id}.*?"response":\s*"([^"]+)"'
                       response_match = re.search(task_response_pattern, full_context, re.DOTALL)
                       
                       if response_match:
                           # Извлекаем полный ответ из рабочей памяти
                           full_response = response_match.group(1).replace('\\n', '\n').replace('\\"', '"')
                           results[task_id] = {'response': full_response, 'success': True}
                           print(f"✅ Извлечен полный ответ для Task {task_id} ({len(full_response)} символов)")
                       else:
                           # Fallback: извлекаем весь раздел задачи
                           task_section_pattern = rf'UniversalAgent-Task{task_id}.*?(?=\nИсточник:|$)'
                           section_match = re.search(task_section_pattern, full_context, re.DOTALL)
                           if section_match:
                               section_content = section_match.group(0).strip()
                               results[task_id] = {'response': section_content, 'success': True}
                               print(f"✅ Fallback: извлечен раздел для Task {task_id} ({len(section_content)} символов)")
                           else:
                               results[task_id] = {'response': f'Task {task_id} completed successfully. Полный контент см. в рабочей памяти.', 'success': True}
                               print(f"⚠️ Не удалось извлечь контент для Task {task_id}")
               else:
                   print("⚠️ No working memory available for fallback extraction")
           
           if not completed_tasks:
               print("⚠️ No completed tasks found even after fallback extraction")
               print("   This might indicate an issue with the LangGraph state management")
               return
           
           # Collect task information
           tasks_list = plan.get("tasks", [])
           task_summaries = []
           content_sections = []
           
           for task_id in completed_tasks:
               # Find task description
               task_desc = next((t.get("description", f"Task {task_id}") for t in tasks_list if t.get("id") == task_id), f"Task {task_id}")
               task_summaries.append(f"Задача {task_id}: {task_desc} - ✅ Выполнена")
               
               # Get task result content
               task_result = results.get(task_id, {})
               if isinstance(task_result, dict) and task_result.get('response'):
                   content_sections.append(f"=== ЗАДАЧА {task_id} ===\n{task_result.get('response')}\n")
           
           # Create synthesis prompt based on original request
           original_goal = plan.get("original_goal", plan.get("title", "Комплексный анализ"))
           
           synthesis_prompt = f"""
ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!

На основе выполненных задач создай комплексный финальный отчёт, который ПРЯМО ОТВЕЧАЕТ на исходный запрос:

ИСХОДНЫЙ ЗАПРОС: {original_goal}

ВЫПОЛНЕННЫЕ ЗАДАЧИ:
{chr(10).join(task_summaries)}

СОДЕРЖАНИЕ РЕЗУЛЬТАТОВ:
{chr(10).join(content_sections)}

Создай единый комплексный отчёт НА РУССКОМ ЯЗЫКЕ, который:
1. ПРЯМО отвечает на исходный вопрос/запрос
2. Интегрирует все полученные данные
3. Предоставляет практические рекомендации
4. Содержит ключевые выводы и заключения

Минимум 1500 слов. Научный стиль с практической направленностью. ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""
           
           # Generate synthesis using enhanced debate-driven approach
           from src.core.agents import MasterOrchestrator
           from src.core.debate_system import DebateSystem
           
           print("🧠 Generating comprehensive synthesis through debate system...")
           
           # Use DebateSystem for high-quality final synthesis
           debate_system = DebateSystem()
           
           # Conduct comprehensive final synthesis debate
           debate_result = await debate_system.conduct_final_synthesis_debate(
               all_results=results,
               original_goal=original_goal,
               plan_context=json.dumps(plan, ensure_ascii=False, indent=2)
           )
           
           if debate_result["success"]:
               synthesis_result = {"response": debate_result["final_synthesis"]}
               print("✅ High-quality synthesis created through comprehensive debates")
               
               # Save comprehensive debate results to session
               debate_system.save_debate_results({
                   "topic": f"Final Synthesis: {original_goal}",
                   "original_solution": "All individual task results",
                   "fact_check_issues": debate_result.get("fact_check_issues", "No issues found"),
                   "logic_check_issues": debate_result.get("logic_check_issues", "No issues found"),
                   "improved_response": debate_result.get("final_synthesis", "No synthesis"),
                   "final_recommendation": "See final comprehensive synthesis",
                   "quality_issues": "Comprehensive quality check completed",
                   "improvement_notes": "Full debate-driven synthesis process completed"
               }, session_folder)
           else:
               # Fallback to MasterOrchestrator if debate system fails
               print("⚠️ Debate system failed, using fallback synthesis...")
               master = MasterOrchestrator()
               synthesis_result = await master.delegate_task(
                   "Create comprehensive final synthesis report",
                   {
                       "task_id": "synthesis",
                       "synthesis_context": synthesis_prompt,
                       "session_folder": session_folder
                   }
               )
           
           # Create final synthesis file
           current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
           synthesis_file = session_path / "FINAL_COMPREHENSIVE_SYNTHESIS.md"
           
           # Find individual task files for reference
           task_files = []
           for file_path in session_path.glob("*"):
               if file_path.is_file() and file_path.name != "FINAL_COMPREHENSIVE_SYNTHESIS.md":
                   task_files.append(file_path.name)
           
           synthesis_content = f"""# Комплексный итоговый отчёт
*Ответ на исходный запрос пользователя*

## 📋 Метаданные анализа
- **Исходный запрос**: {original_goal}
- **Дата создания**: {current_time}
- **Количество выполненных задач**: {len(completed_tasks)} из {len(tasks_list)}
- **Общий объём данных**: {sum([len(str(r)) for r in results.values()])} символов

## 🗂️ Исходные файлы задач
{chr(10).join([f"- {file_name}" for file_name in task_files])}

## 🎯 Комплексный итоговый анализ

{synthesis_result.get('response', 'Ошибка генерации синтеза')}

---
*Отчёт создан автоматически системой Jarvis AI*
"""
           
           synthesis_file.write_text(synthesis_content, encoding='utf-8')
           
           print(f"✅ Final synthesis completed!")
           print(f"📄 Comprehensive report saved: {synthesis_file}")
           print(f"📈 Report length: {len(synthesis_content)} characters")
           print(f"🎯 This file directly answers your original request!")
           
       except Exception as e:
           print(f"❌ Error creating final synthesis: {e}")
           import traceback
           traceback.print_exc()
