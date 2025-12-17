#!/usr/bin/env python3
"""
Test script to verify SpecKit agent is properly registered in the subagents module
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_spec_kit_registration():
    """Test that SpecKit agent is properly registered in the subagents module"""
    try:
        # Test importing the subagents module and registry
        from backend.rag_backend.subagents import registry
        print("[PASS] Subagents module imported successfully")

        # Check if SpecKit is in the registered agents
        agents = registry.list_subagents()
        print(f"[INFO] Available agents: {agents}")

        if "spec-kit" in agents:
            print("[PASS] SpecKit is registered in the subagent registry")

            # Get the agent and verify it's the right one
            spec_kit = registry.get_subagent("spec-kit")
            print(f"[PASS] Retrieved SpecKit agent: {spec_kit.name}")

            # Check description
            description = registry.get_subagent_description("spec-kit")
            print(f"[INFO] SpecKit description: {description}")
        else:
            print("[FAIL] SpecKit is NOT registered in the subagent registry")
            return False

        print("\n[SUCCESS] SpecKit registration test passed!")
        return True

    except Exception as e:
        print(f"[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_spec_kit_registration()
    sys.exit(0 if success else 1)