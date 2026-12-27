#!/usr/bin/env python3
"""
Debug script to manually execute tasks and see what's happening
"""

import asyncio
import json
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.agents import MasterOrchestrator
from src.core.graph import GraphExecutor, GraphState
from src.core.memory import WorkingMemory

async def debug_task_execution():
    """Debug task execution to see what's happening"""
    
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
        print(f"Plan has {len(final_plan.get('tasks', []))} tasks")
        
        # Print task details
        for task in final_plan.get('tasks', []):
            print(f"  Task {task['id']}: {task['description'][:100]}...")
            
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse final recommendation JSON: {e}")
        print("JSON content:")
        print(final_recommendation_json)
        return
    
    # Now let's manually execute each task to see what happens
    print("\n" + "="*60)
    print("MANUAL TASK EXECUTION")
    print("="*60)
    
    master = MasterOrchestrator()
    working_memory = WorkingMemory()
    
    # Execute tasks one by one
    for task in final_plan.get('tasks', []):
        print(f"\n🚀 Executing Task {task['id']}: {task['description'][:100]}...")
        
        try:
            result = await master.delegate_task(task['description'], {
                "task_id": task['id'],
                "context": working_memory.get_full_context(),
                "session_folder": session_folder
            })
            
            print(f"✅ Task {task['id']} completed")
            print(f"  Domain: {result.get('domain', 'unknown')}")
            print(f"  Success: {result.get('success', False)}")
            
            if result.get('file_saved'):
                print(f"  File saved: {result['file_saved']}")
            
            # Add result to working memory
            working_memory.add_entry(
                source=f"Task-{task['id']}-{result.get('domain', 'unknown')}",
                content=result.get('response', ''),
                data_type="task_result"
            )
                
        except Exception as e:
            print(f"❌ Error executing Task {task['id']}: {e}")
            import traceback
            traceback.print_exc()
    
    # Now let's try the GraphExecutor to see what happens
    print("\n" + "="*60)
    print("GRAPH EXECUTOR TEST")
    print("="*60)
    
    try:
        print("🚀 Running GraphExecutor...")
        graph_executor = GraphExecutor()
        working_memory_graph = WorkingMemory()
        
        # Run the graph executor
        final_state = await graph_executor.run(
            plan=final_plan, 
            working_memory=working_memory_graph, 
            session_folder=str(session_folder)
        )
        
        print("✅ GraphExecutor completed")
        if final_state and isinstance(final_state, dict):
            results = final_state.get("results", {})
            print(f"Final results: {len(results)} tasks completed")
            for task_id, result in results.items():
                print(f"  Task {task_id}: {type(result)}")
        
    except Exception as e:
        print(f"❌ Error in GraphExecutor: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_task_execution())