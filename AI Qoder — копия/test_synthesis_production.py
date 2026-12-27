#!/usr/bin/env python3
"""
Test script to validate automatic synthesis generation in production scenario
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.decomposer import TaskDecomposer
from src.core.graph import GraphExecutor
from src.core.memory import WorkingMemory
from src.core.agents import create_session_folder

async def test_production_synthesis():
    """Test automatic synthesis with realistic medical query"""
    print("🏥 Testing Production Synthesis Generation")
    print("=" * 60)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Create realistic medical query
    user_query = "анализ методов лечения гипертонии и их эффективности"
    
    print(f"🎯 User Query: {user_query}")
    
    # Create session folder
    session_folder = create_session_folder()
    print(f"📁 Session: {session_folder}")
    
    # Decompose the query into tasks
    decomposer = TaskDecomposer("llama3.2:3b")
    plan = await decomposer.decompose(user_query)
    
    print(f"📋 Plan created with {len(plan.get('tasks', []))} tasks:")
    for task in plan.get('tasks', []):
        print(f"   {task['id']}: {task['description']}")
    
    # Execute the plan
    graph_executor = GraphExecutor()
    working_memory = WorkingMemory()
    
    print("\n🚀 Executing plan...")
    final_state = await graph_executor.run(
        plan=plan,
        working_memory=working_memory,
        session_folder=str(session_folder)
    )
    
    # Check if synthesis was created
    synthesis_file = session_folder / "FINAL_COMPREHENSIVE_SYNTHESIS.md"
    
    if synthesis_file.exists():
        print("\n✅ SUCCESS: Automatic synthesis generated!")
        print(f"📄 File: {synthesis_file}")
        
        content = synthesis_file.read_text(encoding='utf-8')
        print(f"📊 Size: {len(content)} characters")
        
        # Show key sections
        lines = content.split('\n')
        print("\n📝 Content structure:")
        for i, line in enumerate(lines[:20]):  # First 20 lines
            if line.strip() and (line.startswith('#') or line.startswith('*') or line.startswith('-')):
                print(f"   {line}")
        
        print("\n🎯 PRODUCTION TEST: PASSED!")
        
    else:
        print("\n❌ FAILED: No synthesis file created")
        
        # Debug: list what was created
        print("📋 Created files:")
        for file_path in session_folder.glob("*"):
            if file_path.is_file():
                size_kb = file_path.stat().st_size / 1024
                print(f"   {file_path.name} ({size_kb:.1f} KB)")

if __name__ == "__main__":
    asyncio.run(test_production_synthesis())