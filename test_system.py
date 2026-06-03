#!/usr/bin/env python3
"""
Test script to verify Chrissy AI system functionality
"""
import sys
import io

if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def test_emergency_detection():
    """Test emergency keyword detection."""
    print("[*] Testing Emergency Detection:")
    
    from rag_system import is_medical_emergency, get_emergency_response
    
    test_phrases = [
        "I have chest pain",
        "How do I treat diabetes?", 
        "What is the weather today?",
        "I think I'm having a heart attack",
        "What are the symptoms of high blood pressure?"
    ]
    
    for phrase in test_phrases:
        is_emergency = is_medical_emergency(phrase)
        status = "[!] EMERGENCY" if is_emergency else "[+] Normal"
        print(f"   \"{phrase}\" -> {status}")
    
    print(f"\n[*] Emergency Response Preview:")
    emergency_resp = get_emergency_response()
    print(f"   {emergency_resp[:100]}...")

def test_rag_system():
    """Test RAG medical knowledge retrieval."""
    print("\n[*] Testing RAG System:")
    
    try:
        from rag_system import MedicalRAGSystem
        rag = MedicalRAGSystem()
        
        if rag.vectorstore:
            # Test medical queries
            queries = ["diabetes symptoms", "chest pain", "blood pressure"]
            
            for query in queries:
                contexts = rag.retrieve_relevant_context(query, k=2)
                print(f"\n   Query: \"{query}\"")
                print(f"   Results: {len(contexts)} relevant contexts found")
                for i, ctx in enumerate(contexts):
                    print(f"   [{i+1}] {ctx[:80]}...")
        else:
            print("   [-] Vector store not initialized. Run main.py first to build the index.")
    except Exception as e:
        print(f"   [X] RAG test failed: {e}")

def test_memory_system():
    """Test conversation memory."""
    print("\n[*] Testing Memory System:")
    
    import os
    import json
    
    memory_file = "memory.json"
    if os.path.exists(memory_file):
        with open(memory_file, "r", encoding="utf-8") as f:
            memory = json.load(f)
        print(f"   [+] Memory file exists with {len(memory)} entries")
        if memory:
            print(f"   Last entry: {memory[-1].get('role', 'unknown')} - {memory[-1].get('content', '')[:50]}...")
    else:
        print("   [+] No memory file found (fresh start)")

def test_config():
    """Test configuration loading."""
    print("\n[*] Testing Configuration:")
    
    try:
        from config import CONFIG
        print(f"   [+] Config loaded successfully")
        print(f"   Memory file: {CONFIG.get('memory_file', 'N/A')}")
        print(f"   Max memory turns: {CONFIG.get('max_memory_turns', 'N/A')}")
        print(f"   Log level: {CONFIG.get('log_level', 'N/A')}")
    except Exception as e:
        print(f"   [X] Config test failed: {e}")

def main():
    """Run all tests."""
    print("=" * 60)
    print("  Chrissy AI -- System Tests")
    print("=" * 60)
    
    test_config()
    test_emergency_detection()
    test_rag_system()
    test_memory_system()
    
    print("\n" + "=" * 60)
    print("[+] All tests completed!")
    print("=" * 60)

if __name__ == "__main__":
    main()
