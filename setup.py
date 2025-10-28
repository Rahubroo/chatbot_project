"""Setup script for the BigQuery chatbot system."""

import os
import sys
import subprocess
import json
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"   Error output: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible."""
    print("🔍 Checking Python version...")
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        return False
    print(f"✅ Python {sys.version.split()[0]} is compatible")
    return True

def install_dependencies():
    """Install Python dependencies."""
    print("📦 Installing dependencies...")
    return run_command("pip install -r requirements.txt", "Dependency installation")

def create_directories():
    """Create necessary directories."""
    print("📁 Creating directories...")
    directories = ["data", "logs", "config"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"   Created: {directory}/")
    return True

def setup_environment():
    """Set up environment file."""
    print("⚙️  Setting up environment...")
    
    env_file = Path(".env")
    env_example = Path("env.example")
    
    if not env_file.exists() and env_example.exists():
        # Copy example to .env
        with open(env_example, "r") as f:
            content = f.read()
        with open(env_file, "w") as f:
            f.write(content)
        print("✅ Created .env file from template")
        print("⚠️  Please edit .env with your actual credentials")
    elif env_file.exists():
        print("✅ .env file already exists")
    else:
        print("⚠️  No .env file found. Please create one manually.")
    
    return True

def extract_sample_data():
    """Extract sample data from PDF."""
    print("📊 Extracting sample data...")
    return run_command("python scripts/extract_pdf_data.py", "Data extraction")

def check_credentials():
    """Check if required credentials are configured."""
    print("🔐 Checking credentials...")
    
    required_vars = [
        "OPENAI_API_KEY",
        "GCP_PROJECT_ID"
    ]
    
    missing_vars = []
    
    # Load .env file if it exists
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file, "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    key, value = line.strip().split("=", 1)
                    os.environ[key] = value
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("   Please edit .env file with your credentials")
        return False
    
    print("✅ All required credentials are configured")
    return True

def test_imports():
    """Test if all modules can be imported."""
    print("🧪 Testing imports...")
    
    try:
        # Test core imports
        import fastapi
        import langchain
        import streamlit
        import google.cloud.bigquery
        print("✅ All core dependencies imported successfully")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def main():
    """Main setup function."""
    print("🚀 BigQuery Chatbot System Setup")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Create directories
    if not create_directories():
        return False
    
    # Install dependencies
    if not install_dependencies():
        return False
    
    # Test imports
    if not test_imports():
        return False
    
    # Setup environment
    if not setup_environment():
        return False
    
    # Extract sample data
    if not extract_sample_data():
        return False
    
    # Check credentials
    credentials_ok = check_credentials()
    
    print("=" * 50)
    print("📋 Setup Summary:")
    print("✅ Python dependencies installed")
    print("✅ Project directories created")
    print("✅ Sample data extracted")
    
    if credentials_ok:
        print("✅ Credentials configured")
        print("\n🎉 Setup completed successfully!")
        print("\n📝 Next steps:")
        print("1. Set up your BigQuery dataset: python scripts/setup_bigquery.py")
        print("2. Start the API: python main.py")
        print("3. Start the chat interface: python run_chat.py")
        print("4. Test the system: python test_system.py")
    else:
        print("⚠️  Setup completed with warnings")
        print("\n📝 Next steps:")
        print("1. Edit .env file with your credentials")
        print("2. Set up your BigQuery dataset: python scripts/setup_bigquery.py")
        print("3. Start the API: python main.py")
        print("4. Start the chat interface: python run_chat.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
