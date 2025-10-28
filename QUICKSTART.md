# 🚀 Quick Start Guide

Get your BigQuery chatbot up and running in 5 minutes!

## 📋 Prerequisites

- Python 3.8+
- Google Cloud Platform account
- OpenAI API key

## ⚡ Quick Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp env.example .env
# Edit .env with your credentials
```

### 3. Run Setup Script
```bash
python setup.py
```

### 4. Set Up BigQuery (One-time)
```bash
# Extract sample data
python scripts/extract_pdf_data.py

# Create BigQuery dataset and tables
python scripts/setup_bigquery.py
```

### 5. Start the System

**Terminal 1 - API Backend:**
```bash
python main.py
```

**Terminal 2 - Chat Interface:**
```bash
python run_chat.py
```

### 6. Test Everything
```bash
python test_system.py
```

## 🌐 Access Points

- **Chat Interface**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health

## 💬 Try These Questions

- "What data do you have?"
- "What was our revenue in Q2 2024?"
- "How many bookings did we have last quarter?"
- "Compare Q1 and Q2 2024 performance"

## 🐳 Docker Alternative

```bash
# Build and run with Docker Compose
docker-compose up --build
```

## 🔧 Troubleshooting

### API Not Starting
- Check your `.env` file has correct credentials
- Ensure BigQuery dataset exists
- Verify OpenAI API key is valid

### Chat Interface Not Loading
- Make sure API is running on port 8000
- Check browser console for errors
- Verify API key in streamlit app

### BigQuery Connection Issues
- Verify GCP project ID is correct
- Check service account credentials
- Ensure BigQuery API is enabled

## 📞 Need Help?

- Check the full README.md for detailed documentation
- Review API documentation at `/docs`
- Run `python test_system.py` to diagnose issues

---

**Happy chatting! 🏠📊**
