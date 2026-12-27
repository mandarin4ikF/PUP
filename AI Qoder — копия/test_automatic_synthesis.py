#!/usr/bin/env python3
"""
Test script to verify automatic final synthesis generation
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.graph import GraphExecutor
from src.core.memory import WorkingMemory
from src.core.agents import create_session_folder

async def test_automatic_synthesis():
    """Test that GraphExecutor automatically generates final synthesis"""
    print("🧪 Testing Automatic Final Synthesis Generation")
    print("=" * 60)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Create test session
    session_folder = create_session_folder()
    print(f"📁 Test session: {session_folder}")
    
    # Create simple test plan
    test_plan = {
        "title": "Test Analysis Plan",
        "original_goal": "анализ простой медицинской проблемы",
        "tasks": [
            {
                "id": 1,
                "description": "Изучить основную информацию о проблеме",
                "agent": "UniversalAgent",
                "dependencies": []
            },
            {
                "id": 2,
                "description": "Проанализировать возможные решения",
                "agent": "UniversalAgent", 
                "dependencies": [1]
            }
        ]
    }
    
    # Run GraphExecutor
    print("🚀 Running GraphExecutor...")
    try:
        graph_executor = GraphExecutor()
        working_memory = WorkingMemory()
        
        final_state = await graph_executor.run(
            plan=test_plan,
            working_memory=working_memory,
            session_folder=str(session_folder)
        )
        
        print("✅ GraphExecutor completed")
        
        # Check if synthesis file was created
        synthesis_file = session_folder / "FINAL_COMPREHENSIVE_SYNTHESIS.md"
        
        if synthesis_file.exists():
            print("✅ AUTOMATIC SYNTHESIS: SUCCESS!")
            print(f"📄 Synthesis file created: {synthesis_file}")
            
            # Show file size and content preview
            file_size = synthesis_file.stat().st_size
            print(f"📊 File size: {file_size} bytes")
            
            if file_size > 100:
                content = synthesis_file.read_text(encoding='utf-8')
                preview = content[:300] + ("..." if len(content) > 300 else "")
                print(f"📝 Content preview:")
                print(preview)
                print("✅ FINAL SYNTHESIS CONTENT: SUCCESS!")
            else:
                print("⚠️ File exists but seems too small")
                
        else:
            print("❌ AUTOMATIC SYNTHESIS: FAILED!")
            print("❌ Synthesis file was not created")
            
            # List what files were created
            print("📋 Files in session folder:")
            for file_path in session_folder.glob("*"):
                if file_path.is_file():
                    size_kb = file_path.stat().st_size / 1024
                    print(f"   {file_path.name} ({size_kb:.1f} KB)")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_automatic_synthesis())