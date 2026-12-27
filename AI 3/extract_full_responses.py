#!/usr/bin/env python3
"""
Script to extract full responses from individual task files and create a proper consolidated summary
"""

import json
import re
from pathlib import Path

def extract_content_from_file(file_path):
    """Extract the actual content from a task file"""
    try:
        content = file_path.read_text(encoding='utf-8')
        lines = content.split('\n')
        
        if len(lines) < 3:
            return ""
            
        # Get everything after the first two lines
        response_content = '\n'.join(lines[2:]).strip()
        
        # If it looks like JSON, try to parse it
        if response_content.startswith('{') and response_content.endswith('}'):
            try:
                data = json.loads(response_content)
                # If it's the data format with question/answer, extract the answer
                if 'data' in data and isinstance(data['data'], list) and len(data['data']) > 0:
                    item = data['data'][0]
                    if 'answer' in item:
                        return item['answer']
                # If it's the corticosteroid format, return as is
                elif 'The use of corticosteroids' in response_content:
                    return response_content
                # Otherwise return the raw content
                else:
                    return response_content
            except json.JSONDecodeError:
                # If JSON parsing fails, return as is
                return response_content
        else:
            # Regular text content
            return response_content
            
    except Exception as e:
        print(f"Error extracting content from {file_path}: {e}")
        return ""

def update_summary_with_full_responses():
    """Update the summary with full responses from individual files"""
    session_folder = Path("jarvis_workspace/session_20250901_192259")
    
    # Load the existing summary
    summary_file = session_folder / "completed_tasks_summary.json"
    with open(summary_file, 'r', encoding='utf-8') as f:
        summary_data = json.load(f)
    
    # Get all task files
    task_files = list(session_folder.glob("*_*"))
    
    # Process each task file
    file_contents = {}
    for task_file in task_files:
        if task_file.name.endswith(".json") or "debate_results" in task_file.name or "final_synthesis" in task_file.name:
            continue  # Skip special files
            
        content = extract_content_from_file(task_file)
        if content:
            file_contents[task_file.name] = content
            print(f"Extracted {len(content)} characters from {task_file.name}")
    
    # Update the summary
    updated_count = 0
    for task_result in summary_data["results"]:
        task_id = task_result["task_id"]
        current_response = task_result["result"]["response"]
        
        # Look for matching file
        matching_file = None
        for filename in file_contents:
            # Check if filename contains task ID or description elements
            if f"task_{task_id}" in filename or str(task_id) in filename:
                matching_file = filename
                break
        
        # If no direct match, try to match by content
        if not matching_file:
            for filename, content in file_contents.items():
                # Skip already matched files
                if any(filename in task.get("matched_file", "") for task in summary_data["results"]):
                    continue
                    
                # Check if this might be the right file
                desc = task_result["description"].lower()
                if ("literature review" in desc and "general_" in filename) or \
                   ("antibiotic therapy" in desc and "biology_" in filename and "antibiotic" in filename) or \
                   ("corticosteroid" in desc and "medicine_" in filename) or \
                   ("oxygen supplementation" in desc and "biology_" in filename and "oxygen" in filename):
                    matching_file = filename
                    break
        
        if matching_file and matching_file in file_contents:
            new_content = file_contents[matching_file]
            # Only update if new content is significantly longer or current is empty
            if len(new_content) > len(current_response) or current_response in ["{ }", "{}", "{  }", ""]:
                task_result["result"]["response"] = new_content
                task_result["matched_file"] = matching_file  # For debugging
                updated_count += 1
                print(f"Updated task {task_id} with content from {matching_file}")
    
    # Save updated summary
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)
    
    print(f"\nSuccessfully updated {updated_count} tasks with full responses")
    
    # Show results
    print("\nFinal results:")
    for task_result in summary_data["results"]:
        task_id = task_result['task_id']
        response = task_result["result"]["response"]
        print(f"\nTask {task_id}: {len(response)} characters")
        if len(response) > 200:
            print(f"Preview: {response[:200]}...")
        else:
            print(f"Content: {response}")

if __name__ == "__main__":
    update_summary_with_full_responses()