#!/usr/bin/env python3
"""
Debug classification issues - see exactly what keywords are being matched
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.agents import MasterOrchestrator

async def debug_classification():
    """Debug specific classification failures"""
    print("🔍 Debugging Classification Issues")
    print("=" * 60)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Create master orchestrator
    master = MasterOrchestrator()
    
    # Test the problematic case
    test_cases = [
        "Assess the efficacy of different treatment approaches (e.g., gluten-free diet, medication)",
        "Analyze hypertension treatment effectiveness and patient recovery rates",
        "Study wildlife conservation in endangered species habitats",
        "Program autonomous humanoid robots with artificial intelligence sensors"
    ]
    
    for task in test_cases:
        print(f"\n🧪 Task: {task}")
        task_lower = task.lower()
        
        # Check which keywords match
        print("🔍 Keyword matches found:")
        matches = []
        for keyword, domain in master.domain_synonyms.items():
            if keyword in task_lower:
                matches.append((keyword, domain))
                print(f"   '{keyword}' → {domain}")
        
        if not matches:
            print("   No keyword matches found - will use LLM")
        else:
            print(f"   First match wins: '{matches[0][0]}' → {matches[0][1]}")
        
        # Get actual classification
        result = await master.classify_request(task)
        print(f"🎯 Final classification: {result}")
        print("-" * 60)

if __name__ == "__main__":
    asyncio.run(debug_classification())