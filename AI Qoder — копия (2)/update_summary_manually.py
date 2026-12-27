#!/usr/bin/env python3
"""
Script to manually update the summary with content from individual task files
"""

import json
from pathlib import Path

def update_summary_manually():
    """Manually update the summary with content from individual files"""
    session_folder = Path("jarvis_workspace/session_20250901_192259")
    
    # Load the existing summary
    summary_file = session_folder / "completed_tasks_summary.json"
    with open(summary_file, 'r', encoding='utf-8') as f:
        summary_data = json.load(f)
    
    # Read content from individual files
    # Task 1: Literature review
    lit_review_file = session_folder / "general_Conduct_literature_review_on_existing_research_pap.txt"
    if lit_review_file.exists():
        lit_content = lit_review_file.read_text(encoding='utf-8')
        # Extract the JSON part and parse it
        lines = lit_content.split('\n')
        if len(lines) >= 3:
            json_content = '\n'.join(lines[2:]).strip()
            try:
                data = json.loads(json_content)
                if 'data' in data and len(data['data']) > 0:
                    summary_data["results"][0]["result"]["response"] = data['data'][0]['answer']
                    print("Updated Task 1 with literature review content")
            except json.JSONDecodeError:
                # If JSON parsing fails, use the raw content
                summary_data["results"][0]["result"]["response"] = json_content
                print("Updated Task 1 with raw content")
    
    # Task 2: Antibiotic therapy
    antibiotic_file = session_folder / "biology_Analyze_the_effectiveness_of_antibiotic_therapy_in.txt"
    if antibiotic_file.exists():
        antibiotic_content = antibiotic_file.read_text(encoding='utf-8')
        lines = antibiotic_content.split('\n')
        if len(lines) >= 3:
            content = '\n'.join(lines[2:]).strip()
            summary_data["results"][1]["result"]["response"] = content
            print("Updated Task 2 with antibiotic therapy content")
    
    # Task 3: Corticosteroid administration
    corticosteroid_file = session_folder / "medicine_Evaluate_the_role_of_corticosteroid_administration.md"
    if corticosteroid_file.exists():
        corticosteroid_content = corticosteroid_file.read_text(encoding='utf-8')
        lines = corticosteroid_content.split('\n')
        if len(lines) >= 3:
            content = '\n'.join(lines[2:]).strip()
            summary_data["results"][2]["result"]["response"] = content
            print("Updated Task 3 with corticosteroid content")
    
    # Task 4: Oxygen supplementation
    # This file doesn't seem to exist, so we'll leave it as is
    
    # Save updated summary
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)
    
    print("\nFinal results after manual update:")
    for i, task_result in enumerate(summary_data["results"]):
        task_id = task_result['task_id']
        response = task_result["result"]["response"]
        print(f"\nTask {task_id}: {len(response)} characters")
        if len(response) > 200:
            print(f"Preview: {response[:200]}...")
        else:
            print(f"Content: {response}")

if __name__ == "__main__":
    update_summary_manually()