#!/usr/bin/env python3
"""
Script to check the status of all tasks in the summary file
"""

import json
from pathlib import Path

def check_task_status():
    """Check the status of all tasks"""
    session_folder = Path("jarvis_workspace/session_20250901_192259")
    summary_file = session_folder / "completed_tasks_summary.json"
    
    with open(summary_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print("Task Responses:")
    for result in data['results']:
        task_id = result["task_id"]
        response_length = len(result["result"]["response"])
        status = "Generated" if result["result"].get("generated_content") else "Original"
        print(f'Task {task_id}: {response_length} characters ({status})')
    
    print(f'\nTotal Tasks: {data["total_tasks"]}, Completed: {data["completed_tasks"]}, Failed: {data["failed_tasks"]}')
    
    # Check for any empty responses
    empty_tasks = [r for r in data['results'] if len(r["result"]["response"]) < 10]
    if empty_tasks:
        print(f"\nWarning: {len(empty_tasks)} tasks still have empty or very short responses:")
        for task in empty_tasks:
            print(f"  Task {task['task_id']}: {len(task['result']['response'])} characters")

if __name__ == "__main__":
    check_task_status()