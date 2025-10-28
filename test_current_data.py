"""Test the agent with current BigQuery data."""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

def test_current_data():
    """Test the agent with current BigQuery data."""
    print("TESTING AGENT WITH CURRENT BIGQUERY DATA")
    print("=" * 50)
    
    try:
        from src.agents.simple_chat_agent import SimpleChatAgent
        agent = SimpleChatAgent()
        print("SUCCESS: Agent initialized")
        
        # Test questions
        test_questions = [
            "What data do you have?",
            "What was our revenue in Q1 2024?",
            "Show me all Q2 2024 data",
            "What bookings data do you have?"
        ]
        
        for i, question in enumerate(test_questions, 1):
            print(f"\n{i}. Testing: '{question}'")
            print("-" * 40)
            
            try:
                result = agent.chat(question, f"test_session_{i}")
                
                if result.get("success"):
                    print("SUCCESS: Response received")
                    print("RESPONSE:")
                    print(result["response"][:500] + "..." if len(result["response"]) > 500 else result["response"])
                else:
                    print("ERROR:", result.get("error", "Unknown error"))
                    
            except Exception as e:
                print(f"ERROR testing question: {e}")
            
            print("-" * 40)
        
        print("\nTESTING COMPLETED!")
        
    except Exception as e:
        print(f"ERROR initializing agent: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_current_data()



