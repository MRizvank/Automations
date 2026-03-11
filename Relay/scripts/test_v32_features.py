# test_v32_features.py
import os
import sys
import json
import time

# Ensure we can import from the current directory
sys.path.append(os.getcwd())

from tools.web_tools import web_search, web_get_content
from tools.workspace_tools import workspace_create_file, workspace_edit_file, WORKSPACE_TOOLS
from services.llm_service import is_coding_task, is_research_task, ask_llm

def test_web_tools():
    print("\n--- 🌐 Testing Web Intelligence Toolset ---")
    query = "latest Python version"
    print(f"Searching for: {query}")
    result = web_search(query)
    print(f"Search Result (snippet): {result[:200]}...")
    
    # Test web_get
    url = "https://www.python.org"
    print(f"Fetching content from: {url}")
    content = web_get_content(url)
    print(f"Content length: {len(content)} characters")
    return len(result) > 0 and len(content) > 100

def test_atomic_operations():
    print("\n--- 🏗️ Testing Atomic Workspace Operations ---")
    path = "features/atomic_test.py"
    content = 'print("Hello Atomic World")'
    
    # Test create
    print(f"Creating file: {path}")
    res_create = workspace_create_file(path, content, overwrite=True)
    print(f"Create Result: {res_create.get('status')}")
    
    # Verify content
    with open(res_create['path'], 'r') as f:
        actual = f.read()
    
    # Test edit (Atomic replace)
    old = 'World'
    new = 'v3.2'
    print(f"Editing file (atomic replace '{old}' with '{new}')")
    res_edit = workspace_edit_file(path, old, new)
    print(f"Edit Result: {res_edit.get('status')}")
    
    # Verify final content
    with open(res_edit['path'], 'r') as f:
        final = f.read()
    print(f"Final Content: {final}")
    
    return "v3.2" in final

def test_model_routing():
    print("\n--- 🧠 Testing Intelligence Routing ---")
    
    coding_msg = [{"role": "user", "content": "Write a python function to sort a list"}]
    research_msg = [{"role": "user", "content": "Research the market trends of 2026"}]
    
    is_coding = is_coding_task(coding_msg)
    is_research = is_research_task(research_msg)
    
    print(f"Coding detection: {is_coding}")
    print(f"Research detection: {is_research}")
    
    return is_coding and is_research

def test_cross_integration():
    print("\n--- 🤖 Testing Tool Integration (MAS Registry) ---")
    # Check if web tools are in the workspace tools registry
    has_web_search = "ws_web_search" in WORKSPACE_TOOLS
    has_web_get = "ws_web_get" in WORKSPACE_TOOLS
    print(f"Registry has ws_web_search: {has_web_search}")
    print(f"Registry has ws_web_get: {has_web_get}")
    
    return has_web_search and has_web_get

if __name__ == "__main__":
    success = True
    
    if not test_web_tools():
        print("❌ Web tools test FAILD")
        success = False
    else:
        print("✅ Web tools test PASSED")
        
    if not test_atomic_operations():
        print("❌ Atomic operations test FAILED")
        success = False
    else:
        print("✅ Atomic operations test PASSED")
        
    if not test_model_routing():
        print("❌ Model routing test FAILED")
        success = False
    else:
        print("✅ Model routing test PASSED")
        
    if not test_cross_integration():
        print("❌ Cross integration test FAILED")
        success = False
    else:
        print("✅ Cross integration test PASSED")
        
    if success:
        print("\n🚀 ALL v3.2 FEATURE TESTS PASSED!")
    else:
        print("\n⚠️ SOME TESTS FAILED. CHECK LOGS.")
        sys.exit(1)
