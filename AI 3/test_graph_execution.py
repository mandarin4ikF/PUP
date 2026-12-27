#!/usr/bin/env python3
"""
Test script to see full GraphExecutor execution flow
"""

import asyncio
import json
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.graph import GraphExecutor
from src.core.memory import WorkingMemory

async def test_graph_execution():
    """Test full GraphExecutor execution flow"""
    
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
        
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse final recommendation JSON: {e}")
        print("JSON content:")
        print(final_recommendation_json)
        return
    
    # Now let's run the full GraphExecutor
    print("\n" + "="*60)
    print("FULL GRAPH EXECUTOR TEST")
    print("="*60)
    
    try:
        graph_executor = GraphExecutor()
        working_memory = WorkingMemory()
        
        print("🚀 Starting GraphExecutor...")
        final_state = await graph_executor.run(
            plan=final_plan,
            working_memory=working_memory,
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
    asyncio.run(test_graph_execution())