#!/usr/bin/env python3
"""
Script to execute all tasks from the final recommendation manually
"""

import asyncio
import json
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.agents import MasterOrchestrator

async def execute_task(description: str, task_id: int) -> dict:
    """Execute a single task"""
    try:
        print(f"🚀 Executing Task {task_id}: {description}")
        
        # Initialize context if not already done
        if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
            CONTEXT.initialize()
        
        # Create master orchestrator
        master = MasterOrchestrator()
        
        # Execute the task
        result = await master.delegate_task(description, {
            "task_id": task_id,
            "context": "",
            "session_folder": f"jarvis_workspace/session_20250901_192259/task_{task_id}"
        })
        
        print(f"✅ Task {task_id} completed successfully")
        return {
            "task_id": task_id,
            "description": description,
            "result": result,
            "success": True
        }
        
    except Exception as e:
        print(f"❌ Error executing Task {task_id}: {e}")
        return {
            "task_id": task_id,
            "description": description,
            "error": str(e),
            "success": False
        }

async def main():
    """Execute all tasks from the final recommendation"""
    
    # Final recommendation from debate_results_192530.md
    tasks = [
        {
            "id": 1,
            "description": "Conduct a comprehensive review of existing research papers on pneumonia treatment methods to identify knowledge gaps and areas for further exploration"
        },
        {
            "id": 2,
            "description": "Analyze the effectiveness of antibiotic therapy in treating community-acquired pneumonia (CAP) and severe pneumonia, considering factors such as patient age, underlying health conditions, and antimicrobial resistance"
        },
        {
            "id": 3,
            "description": "Evaluate the role of corticosteroid administration in reducing inflammation and improving lung function in patients with severe pneumonia, taking into account individual patient characteristics and potential interactions with antibiotic therapy"
        },
        {
            "id": 4,
            "description": "Investigate the impact of oxygen supplementation on patient outcomes, including mortality rates, length of hospital stay, and quality of life, considering factors such as patient age, underlying health conditions, and severity of pneumonia"
        },
        {
            "id": 5,
            "description": "Synthesize findings from previous tasks to develop a comprehensive treatment plan for patients with pneumonia, incorporating individualized approaches based on patient characteristics, disease severity, and response to therapy"
        },
        {
            "id": 6,
            "description": "Develop a framework for monitoring and adjusting treatment plans based on patient outcomes and emerging research findings, ensuring that treatment strategies remain evidence-based and effective over time"
        }
    ]
    
    print("🎯 Starting execution of all tasks from final recommendation")
    print("=" * 60)
    
    # Execute all tasks
    results = []
    for task in tasks:
        result = await execute_task(task["description"], task["id"])
        results.append(result)
        
        # Add a small delay between tasks
        await asyncio.sleep(1)
    
    # Save results to a file
    output_file = Path("jarvis_workspace/session_20250901_192259/completed_tasks_summary.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    summary = {
        "total_tasks": len(tasks),
        "completed_tasks": len([r for r in results if r["success"]]),
        "failed_tasks": len([r for r in results if not r["success"]]),
        "results": results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    print("=" * 60)
    print("📊 EXECUTION SUMMARY")
    print("=" * 60)
    print(f"Total tasks: {summary['total_tasks']}")
    print(f"Completed: {summary['completed_tasks']}")
    print(f"Failed: {summary['failed_tasks']}")
    
    if summary['failed_tasks'] > 0:
        print("\n❌ Some tasks failed. Check the detailed results above.")
    else:
        print("\n✅ All tasks completed successfully!")
        print(f"\n📝 Summary saved to: {output_file}")
    
    # Generate final synthesis
    print("\n" + "=" * 60)
    print("🏆 FINAL SYNTHESIS")
    print("=" * 60)
    
    successful_results = [r for r in results if r["success"]]
    if successful_results:
        print("Based on the completed tasks, here is the synthesized information:")
        
        for result in successful_results:
            print(f"\n--- Task {result['task_id']}: {result['description']} ---")
            if 'result' in result and result['result']:
                response = result['result'].get('response', '')
                if response:
                    print(response[:500] + ("..." if len(response) > 500 else ""))
                else:
                    print("Task completed but no detailed response available.")
            else:
                print("Task completed but no detailed response available.")
    else:
        print("No tasks were completed successfully. Unable to generate final synthesis.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Execution interrupted by user")
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        import traceback
        traceback.print_exc()