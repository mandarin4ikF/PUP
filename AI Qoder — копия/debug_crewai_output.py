#!/usr/bin/env python3
"""
Debug script to examine CrewAI output structure
"""

import asyncio
import sys
import json
import logging
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.crew import PlanRefinementCrew

# Simplified logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def debug_crewai_output():
    """Debug the CrewAI output structure"""
    
    print("🔍 === DEBUG CrewAI OUTPUT STRUCTURE ===\n")
    
    try:
        CONTEXT.initialize()
        print("✅ System initialized\n")
    except Exception as e:
        print(f"❌ Initialization error: {e}")
        return False
    
    # Simple test plan
    test_plan = {
        "title": "Simple test",
        "tasks": [
            {
                "id": 1,
                "description": "Test task",
                "agent": "UniversalAgent",
                "dependencies": []
            }
        ]
    }
    
    print("🚀 Running CrewAI with detailed output analysis...")
    
    try:
        # Create CrewAI and modify it to capture raw output
        refinement_crew = PlanRefinementCrew()
        
        # Run CrewAI
        import time
        start_time = time.time()
        
        result = await asyncio.to_thread(
            refinement_crew.run,
            json.dumps(test_plan, indent=2, ensure_ascii=False),
            "Simple test goal"
        )
        
        execution_time = time.time() - start_time
        print(f"⏱️ Execution time: {execution_time:.2f} seconds")
        
        # Analyze the result
        print(f"\n📊 RESULT ANALYSIS:")
        print(f"   Result type: {type(result)}")
        print(f"   Result value: {result}")
        print(f"   Result is None: {result is None}")
        print(f"   Result is empty string: {result == ''}")
        
        if result:
            print(f"   Result length: {len(str(result))}")
            print(f"   First 100 chars: {str(result)[:100]}...")
            
            # Try to parse as JSON
            try:
                parsed = json.loads(result)
                print(f"   ✅ Valid JSON with {len(parsed.get('tasks', []))} tasks")
                return True
            except json.JSONDecodeError as e:
                print(f"   ❌ Invalid JSON: {e}")
                return False
        else:
            print("   ❌ No result returned")
            return False
            
    except Exception as e:
        print(f"❌ Error during execution: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        result = asyncio.run(debug_crewai_output())
        print(f"\n🎯 Final result: {'SUCCESS' if result else 'FAILURE'}")
    except Exception as e:
        print(f"💥 Critical error: {e}")
        import traceback
        traceback.print_exc()