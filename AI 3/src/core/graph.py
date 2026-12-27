import logging
from typing import TypedDict, List, Dict, Any, Annotated
from langgraph.graph import StateGraph, END
from src.core.agents import AGENT_MAPPING
from src.core.memory import WorkingMemory # <-- Новый импорт
import asyncio
import json

logger = logging.getLogger(__name__)


class GraphState(TypedDict):
   """
   Определяет состояние графа. Теперь включает рабочую память и папку сессии.
   """
   plan: Dict[str, Any]
   working_memory: WorkingMemory # <-- НОВОЕ ПОЛЕ
   session_folder: str # <-- НОВОЕ ПОЛЕ для папки сессии
   completed_tasks: Annotated[List[int], lambda x, y: x + y]
   results: Annotated[Dict[int, str], lambda x, y: {**x, **y}]
   next_tasks: List[Dict[str, Any]]


class GraphExecutor:
   """Определяет и выполняет граф задач с помощью LangGraph."""
   def __init__(self):
       self.workflow = StateGraph(GraphState)
       self._define_graph()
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

        # Объединяем старые и новые результаты
        completed = state.get("completed_tasks", []) + [r["task_id"] for r in results]
        results_dict = {**state.get("results", {}), **{r["task_id"]: r["result"] for r in results}}

        print(f"Updated completed tasks: {completed}")
        return {
            "completed_tasks": completed,
            "results": results_dict,
            "working_memory": working_memory
        }


   def router_node(self, state: GraphState) -> str:
       tasks_len = len(state.get("plan", {}).get("tasks", []))
       completed_tasks_len = len(state.get("completed_tasks", []))
       print(f"Router check: {completed_tasks_len}/{tasks_len} tasks completed")
       return "end" if completed_tasks_len >= tasks_len else "continue"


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
       final_state = None
       states = []
       async for s in self.app.astream(initial_state):
           states.append(s)
           final_state = s
      
       print("\n--- Финальный результат выполнения графа ---")
       # Безопасный доступ к результатам
       if final_state and isinstance(final_state, dict):
           results = final_state.get("results", {})
           print(f"Final results: {len(results)} tasks completed")
           for task_id, result in results.items():
               print(f"  Task {task_id}: {type(result)}")
           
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
