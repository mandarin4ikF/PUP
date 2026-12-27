#!/usr/bin/env python3
"""
Test script to verify LLM JSON format fix
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT

async def test_llm_json_fix():
    """Test that LLM doesn't use JSON format when not requested"""
    print("🧪 Testing LLM JSON Format Fix")
    print("=" * 60)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Test 1: System prompt WITHOUT JSON - should NOT use JSON format
    print("🔬 Test 1: System prompt WITHOUT JSON")
    response1 = await CONTEXT.ollama_client.invoke(
        model="llama3",
        system_prompt="Ты медицинский эксперт. НЕ пиши JSON. Отвечай полными предложениями.",
        user_prompt="Расскажи о целиакии"
    )
    print(f"Response 1 length: {len(response1)} characters")
    print(f"Response 1 preview: {response1[:300]}...")
    is_json1 = response1.strip().startswith('{') and response1.strip().endswith('}')
    print(f"Is JSON format: {is_json1}")
    
    print("\n" + "-" * 60 + "\n")
    
    # Test 2: System prompt WITH JSON - should use JSON format
    print("🔬 Test 2: System prompt WITH JSON")
    response2 = await CONTEXT.ollama_client.invoke(
        model="llama3",
        system_prompt="Return ONLY valid JSON with a 'message' field.",
        user_prompt="Create a simple greeting"
    )
    print(f"Response 2 length: {len(response2)} characters")
    print(f"Response 2 preview: {response2[:300]}...")
    is_json2 = response2.strip().startswith('{') and response2.strip().endswith('}')
    print(f"Is JSON format: {is_json2}")
    
    print("\n" + "=" * 60)
    print("🎯 Results:")
    print(f"   Test 1 (no JSON): {'✅ PASSED' if not is_json1 else '❌ FAILED'}")
    print(f"   Test 2 (with JSON): {'✅ PASSED' if is_json2 else '❌ FAILED'}")
    
    if not is_json1 and is_json2:
        print("✅ LLM JSON format fix is working correctly!")
    else:
        print("❌ LLM JSON format fix needs more work")

if __name__ == "__main__":
    asyncio.run(test_llm_json_fix())