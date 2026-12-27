#!/usr/bin/env python3
"""
Debug script to test BiologyExpert agent and fix empty responses
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.agents import BiologyExpert, MasterOrchestrator

async def test_biology_agent():
    """Test BiologyExpert agent directly"""
    print("🧬 Testing BiologyExpert Agent")
    print("="*60)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Test with the exact task that failed
    test_description = "Analyze the role of gut microbiome in celiac disease pathophysiology"
    
    print(f"🚀 Testing with task: {test_description}")
    
    # Test direct BiologyExpert
    biology_expert = BiologyExpert()
    print(f"Domain: {biology_expert.domain}")
    print(f"System prompt preview: {biology_expert.system_prompt[:200]}...")
    
    try:
        # Test LLM call directly
        print("\n📡 Testing direct LLM call...")
        response = await CONTEXT.ollama_client.invoke(
            model="llama3",
            system_prompt=biology_expert.system_prompt,
            user_prompt=f"Задача: {test_description}"
        )
        
        print(f"✅ LLM Response length: {len(response)} characters")
        print(f"Response preview: {response[:300]}...")
        
        if response.strip() == '{}':
            print("❌ LLM returned empty JSON - this is the problem!")
        elif len(response.strip()) < 10:
            print("❌ LLM returned very short response")
        else:
            print("✅ LLM response looks good")
            
    except Exception as e:
        print(f"❌ Error in direct LLM call: {e}")
    
    # Test through execute_task method
    print("\n🔧 Testing through execute_task method...")
    try:
        result = await biology_expert.execute_task(test_description, {
            "task_id": 2,
            "context": "",
            "session_folder": None
        })
        
        print(f"✅ execute_task completed")
        print(f"Success: {result.get('success', False)}")
        print(f"Response length: {len(result.get('response', ''))}")
        print(f"Response preview: {result.get('response', '')[:300]}...")
        
    except Exception as e:
        print(f"❌ Error in execute_task: {e}")
        import traceback
        traceback.print_exc()
    
    # Test through MasterOrchestrator
    print("\n🎭 Testing through MasterOrchestrator...")
    try:
        master = MasterOrchestrator()
        
        # Test classification first
        domain = await master.classify_request(test_description)
        print(f"Classified as domain: {domain}")
        
        result = await master.delegate_task(test_description, {
            "task_id": 2,
            "context": "",
            "session_folder": None
        })
        
        print(f"✅ MasterOrchestrator completed")
        print(f"Domain: {result.get('domain', 'unknown')}")
        print(f"Success: {result.get('success', False)}")
        print(f"Response length: {len(result.get('response', ''))}")
        print(f"Response preview: {result.get('response', '')[:300]}...")
        
    except Exception as e:
        print(f"❌ Error in MasterOrchestrator: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_biology_agent())