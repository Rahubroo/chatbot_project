"""Terminal-based chat interface to test the agent responses."""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

def main():
    """Run terminal chat interface."""
    print("=" * 60)
    print("AIRBNB METRICS CHATBOT - TERMINAL INTERFACE")
    print("=" * 60)
    print("Type your questions about the BigQuery data")
    print("Type 'quit' to exit")
    print("=" * 60)
    
    try:
        # Initialize the agent
        from src.agents.simple_chat_agent import SimpleChatAgent
        agent = SimpleChatAgent()
        print("SUCCESS: Agent initialized and connected to BigQuery")
        print()
        
        session_id = "terminal_session"
        
        while True:
            # Get user input
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break
            
            if not user_input:
                continue
            
            print("\nAgent: Processing your question...")
            print("-" * 50)
            
            try:
                # Get agent response
                result = agent.chat(user_input, session_id)
                
                if result.get("success"):
                    print("RESPONSE:")
                    print(result["response"])
                else:
                    print("ERROR:", result.get("error", "Unknown error"))
                    
            except Exception as e:
                print(f"ERROR: {e}")
            
            print("-" * 50)
        
    except Exception as e:
        print(f"ERROR initializing agent: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
