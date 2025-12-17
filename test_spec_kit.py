#!/usr/bin/env python3
"""
Test script to verify SpecKit agent implementation
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_spec_kit_agent():
    """Test that SpecKit agent is properly implemented and can be imported"""
    try:
        # Test importing the SpecKit agent
        from backend.rag_backend.subagents.spec_kit import SpecKit
        print("[PASS] SpecKit class imported successfully")

        # Test creating an instance
        spec_kit = SpecKit()
        print(f"[PASS] SpecKit instance created with name: {spec_kit.name}")
        print(f"[PASS] SpecKit description: {spec_kit.description}")

        # Test that it's a subclass of BaseSubagent
        from backend.rag_backend.subagents.base_subagent import BaseSubagent
        assert isinstance(spec_kit, BaseSubagent), "SpecKit should be a subclass of BaseSubagent"
        print("[PASS] SpecKit is properly subclassed from BaseSubagent")

        # Test that it has the required execute method
        assert hasattr(spec_kit, 'execute'), "SpecKit should have an execute method"
        print("[PASS] SpecKit has execute method")

        # Test importing the registry and checking if SpecKit can be registered
        from backend.rag_backend.subagents.subagent_registry import SubagentRegistry
        registry = SubagentRegistry()
        registry.register_subagent("spec-kit", spec_kit)
        retrieved_agent = registry.get_subagent("spec-kit")
        assert retrieved_agent is not None, "SpecKit should be retrievable from registry"
        print("[PASS] SpecKit can be registered and retrieved from registry")

        # Test listing subagents
        agents = registry.list_subagents()
        assert "spec-kit" in agents, "spec-kit should be in the list of agents"
        print(f"[PASS] SpecKit appears in agent list: {agents}")

        print("\n[SUCCESS] All tests passed! SpecKit agent is properly implemented.")
        return True

    except Exception as e:
        print(f"[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_spec_kit_agent()
    sys.exit(0 if success else 1)