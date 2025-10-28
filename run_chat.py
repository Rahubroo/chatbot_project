"""Run the Streamlit chat interface."""

import subprocess
import sys
from pathlib import Path

def main():
    """Run the Streamlit chat interface."""
    print("Starting Airbnb Metrics Chatbot...")
    print("Make sure the FastAPI backend is running on http://localhost:8000")
    print("Opening chat interface in your browser...")
    
    # Run Streamlit app
    streamlit_app = Path(__file__).parent / "src" / "chat_interface" / "streamlit_app.py"
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            str(streamlit_app),
            "--server.port", "8501",
            "--server.address", "localhost"
        ])
    except KeyboardInterrupt:
        print("\nChat interface stopped")
    except Exception as e:
        print(f"Error starting chat interface: {e}")

if __name__ == "__main__":
    main()
