#!/usr/bin/env python3
"""
Comprehensive test for enhanced domain classification across ALL domains
Tests the significantly expanded keyword mapping to ensure accurate task routing
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.agents import MasterOrchestrator

async def test_comprehensive_classification():
    """Test enhanced classification for ALL domains"""
    print("🔬 Testing Comprehensive Domain Classification Enhancement")
    print("=" * 80)
    
    # Initialize context
    if not hasattr(CONTEXT, '_initialized') or not CONTEXT._initialized:
        CONTEXT.initialize()
    
    # Create master orchestrator
    master = MasterOrchestrator()
    
    # Test cases for each domain with enhanced keywords
    test_cases = [
        # MEDICINE - Should now work correctly
        ("Assess the efficacy of different treatment approaches (e.g., gluten-free diet, medication)", "medicine"),
        ("Analyze hypertension treatment effectiveness and patient recovery rates", "medicine"),
        ("Study cardiovascular disease prognosis and diagnostic methods", "medicine"),
        ("Compare pharmaceutical interventions for chronic diabetes management", "medicine"),
        
        # PROGRAMMING - Enhanced coverage
        ("Create a React frontend with REST API integration using Node.js", "code"),
        ("Implement machine learning algorithm with TensorFlow and PyTorch", "code"),
        ("Design microservice architecture using Docker and Kubernetes", "code"),
        ("Develop database optimization using SQL queries and indexing", "code"),
        
        # PHYSICS/MATHEMATICS - Enhanced coverage  
        ("Calculate electromagnetic wave propagation in quantum mechanics", "physics"),
        ("Solve thermodynamic equilibrium equations with calculus derivatives", "physics"),
        ("Analyze gravitational force vectors in relativistic mechanics", "physics"),
        ("Study particle acceleration in nuclear physics experiments", "physics"),
        
        # BIOLOGY - Enhanced coverage
        ("Examine cellular membrane protein synthesis and enzyme catalysis", "biology"),
        ("Study genetic mutation effects on chromosome heredity patterns", "biology"),
        ("Analyze biodiversity in ecosystem food chains and species adaptation", "biology"),
        ("Research molecular biology techniques in biotechnology applications", "biology"),
        
        # CHEMISTRY - Enhanced coverage
        ("Investigate organic polymer synthesis with catalytic reactions", "chemistry"),
        ("Study acid-base equilibrium in electrochemical solution analysis", "chemistry"),
        ("Analyze molecular bond formation through oxidation-reduction processes", "chemistry"),
        ("Examine crystallographic structures of inorganic compounds", "chemistry"),
        
        # LITERATURE/POETRY - Enhanced coverage
        ("Analyze metaphorical symbolism in epic poetry and dramatic tragedy", "poetry"),
        ("Study narrative structure and character development in fiction novels", "poetry"),
        ("Examine rhyme schemes and verse patterns in lyrical compositions", "poetry"),
        ("Compare prose styles across different literary genres and authors", "poetry"),
        
        # NATURE/ECOLOGY - Enhanced coverage
        ("Study wildlife conservation in endangered species habitats", "nature"),
        ("Analyze ocean ecosystem food chains and predator-prey relationships", "nature"),
        ("Examine forest migration patterns and climate change effects", "nature"),
        ("Research pollution impact on carnivore and herbivore populations", "nature"),
        
        # HISTORY - Enhanced coverage
        ("Examine Roman Empire expansion and medieval feudalism development", "history"),
        ("Study Renaissance revolution impact on ancient civilization artifacts", "history"),
        ("Analyze Viking conquest patterns and archaeological monument discoveries", "history"),
        ("Research pharaoh dynasties and Egyptian imperial independence movements", "history"),
        
        # ENGINEERING - Enhanced coverage
        ("Design automotive manufacturing systems with aerospace materials", "engineering"),
        ("Develop structural architecture for construction project prototypes", "engineering"),
        ("Create electrical circuit designs for electronic device assembly", "engineering"),
        ("Engineer turbine systems with mechanical gear configurations", "engineering"),
        
        # ROBOTICS - Enhanced coverage
        ("Program autonomous humanoid robots with artificial intelligence sensors", "robotics"),
        ("Design drone control systems using Arduino microcontrollers", "robotics"),
        ("Develop servo actuator automation with Raspberry Pi programming", "robotics"),
        ("Create machine learning algorithms for robotic vision systems", "robotics"),
    ]
    
    print(f"🧪 Testing {len(test_cases)} enhanced classification scenarios...\n")
    
    correct_classifications = 0
    total_tests = len(test_cases)
    
    for i, (task_description, expected_domain) in enumerate(test_cases, 1):
        try:
            # Test classification
            classified_domain = await master.classify_request(task_description)
            
            # Check result
            is_correct = classified_domain == expected_domain
            if is_correct:
                correct_classifications += 1
                status = "✅ CORRECT"
            else:
                status = "❌ INCORRECT"
            
            print(f"Test {i:2d}: {status}")
            print(f"   Task: {task_description[:70]}...")
            print(f"   Expected: {expected_domain}")
            print(f"   Got: {classified_domain}")
            print()
            
        except Exception as e:
            print(f"Test {i:2d}: ❌ ERROR - {e}")
            print(f"   Task: {task_description[:70]}...")
            print()
    
    # Calculate accuracy
    accuracy = (correct_classifications / total_tests) * 100
    
    print("=" * 80)
    print("🎯 COMPREHENSIVE CLASSIFICATION RESULTS:")
    print(f"   Total Tests: {total_tests}")
    print(f"   Correct: {correct_classifications}")
    print(f"   Accuracy: {accuracy:.1f}%")
    
    if accuracy >= 90:
        print("✅ EXCELLENT: Enhanced classification working perfectly!")
    elif accuracy >= 80:
        print("✅ GOOD: Enhanced classification working well!")
    elif accuracy >= 70:
        print("⚠️  ACCEPTABLE: Enhanced classification needs minor improvements")
    else:
        print("❌ NEEDS WORK: Enhanced classification requires more improvements")
    
    print("\n🔍 SPECIFIC IMPROVEMENTS VALIDATED:")
    
    # Test specific problematic cases that were fixed
    medical_tests = [case for case in test_cases if case[1] == "medicine"]
    medical_correct = 0
    
    for task_description, expected_domain in medical_tests:
        classified_domain = await master.classify_request(task_description)
        if classified_domain == expected_domain:
            medical_correct += 1
    
    medical_accuracy = (medical_correct / len(medical_tests)) * 100
    print(f"   Medical Domain Accuracy: {medical_accuracy:.1f}% ({medical_correct}/{len(medical_tests)})")
    
    # Test all other domains
    other_domains = ['code', 'physics', 'biology', 'chemistry', 'poetry', 'nature', 'history', 'engineering', 'robotics']
    for domain in other_domains:
        domain_tests = [case for case in test_cases if case[1] == domain]
        if domain_tests:
            domain_correct = 0
            for task_description, expected_domain in domain_tests:
                classified_domain = await master.classify_request(task_description)
                if classified_domain == expected_domain:
                    domain_correct += 1
            domain_accuracy = (domain_correct / len(domain_tests)) * 100
            print(f"   {domain.title()} Domain Accuracy: {domain_accuracy:.1f}% ({domain_correct}/{len(domain_tests)})")
    
    return accuracy >= 80

if __name__ == "__main__":
    success = asyncio.run(test_comprehensive_classification())
    if success:
        print("\n🎉 COMPREHENSIVE ENHANCEMENT: SUCCESS!")
    else:
        print("\n❌ COMPREHENSIVE ENHANCEMENT: NEEDS MORE WORK")