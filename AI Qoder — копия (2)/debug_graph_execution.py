#!/usr/bin/env python3
"""
Debug script to understand GraphExecutor execution flow
"""

import asyncio
import json
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.graph import GraphExecutor, GraphState
from src.core.memory import WorkingMemory

async def debug_graph_execution():
    """Debug GraphExecutor execution flow"""
    
    # Initialize context
    CONTEXT.initialize()
    
    # Create session folder
    session_folder = Path("jarvis_workspace/session_20250901_195625")
    
    # Load the plan from debate results
    debate_file = session_folder / "debate_results_195831.md"
    if not debate_file.exists():
        print(f"Debate file not found: {debate_file}")
        return
    
    # Read the debate results to get the final plan
    debate_content = debate_file.read_text(encoding='utf-8')
    
    # Extract the final recommendation (it's in JSON format in the markdown)
    # Look for the final recommendation section
    lines = debate_content.split('\n')
    final_recommendation_lines = []
    in_final_recommendation = False
    
    for line in lines:
        if "## 🎤 Финальная рекомендация:" in line:
            in_final_recommendation = True
            continue
        elif in_final_recommendation:
            if line.strip() == "---" or line.startswith("## "):
                break
            final_recommendation_lines.append(line)
    
    if not final_recommendation_lines:
        print("Could not find final recommendation in debate results")
        return
    
    # Join the lines and parse JSON
    final_recommendation_json = '\n'.join(final_recommendation_lines).strip()
    
    # Clean up the JSON (remove any markdown formatting)
    final_recommendation_json = final_recommendation_json.replace('```json', '').replace('```', '').strip()
    
    try:
        final_plan = json.loads(final_recommendation_json)
        print("✅ Successfully parsed final plan")
        print(f"Plan title: {final_plan.get('title', 'No title')}")
        print(f"Plan has {len(final_plan.get('tasks', []))} tasks")
        
        # Print task details
        for task in final_plan.get('tasks', []):
            print(f"  Task {task['id']}: {task['description'][:100]}...")
            print(f"    Agent: {task.get('agent', 'No agent')}")
            print(f"    Dependencies: {task.get('dependencies', [])}")
            
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse final recommendation JSON: {e}")
        print("JSON content:")
        print(final_recommendation_json)
        return
    
    # Now let's manually test the planner_node logic
    print("\n" + "="*60)
    print("MANUAL PLANNER NODE TEST")
    print("="*60)
    
    # Test initial state
    initial_state = {
        "plan": final_plan,
        "working_memory": WorkingMemory(),
        "session_folder": str(session_folder),
        "completed_tasks": [],
        "results": {},
        "next_tasks": []
    }
    
    # Simulate planner_node
    completed = set(initial_state.get("completed_tasks", []))
    tasks_list = initial_state["plan"].get("tasks", [])
    ready_tasks = [
        t for t in tasks_list
        if t["id"] not in completed and set(t.get("dependencies", [])).issubset(completed)
    ]
    
    print(f"Completed tasks: {completed}")
    print(f"Total tasks in plan: {len(tasks_list)}")
    print(f"Ready tasks: {len(ready_tasks)}")
    
    for task in ready_tasks:
        print(f"  Ready Task {task['id']}: {task['description'][:50]}...")
        print(f"    Dependencies: {task.get('dependencies', [])}")
    
    # Now let's run one iteration of the graph
    print("\n" + "="*60)
    print("SINGLE GRAPH ITERATION TEST")
    print("="*60)
    
    # Create graph executor
    graph_executor = GraphExecutor()
    
    # Get the app
    app = graph_executor.app
    
    # Run one step
    async for state in app.astream(initial_state):
        print(f"State keys: {list(state.keys())}")
        if "next_tasks" in state:
            print(f"Next tasks: {len(state['next_tasks'])}")
            for task in state["next_tasks"]:
                print(f"  Task {task['id']}: {task['description'][:50]}...")
        if "completed_tasks" in state:
            print(f"Completed tasks: {state['completed_tasks']}")
        if "results" in state:
            print(f"Results: {len(state['results'])} items")
        break  # Only run one iteration

if __name__ == "__main__":
    asyncio.run(debug_graph_execution())