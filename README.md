# 🏠 Airbnb Metrics Chatbot

A sophisticated natural language interface for querying Airbnb quarterly metrics data using LangChain, BigQuery, and FastAPI.

## 🚀 Features

- **Natural Language Queries**: Ask questions in plain English about your business metrics
- **BigQuery Integration**: Direct connection to Google BigQuery for real-time data access
- **Conversational AI**: Maintains context across multiple questions in a session
- **Agent-to-Agent Communication**: REST API endpoints for integration with other systems
- **Beautiful Chat Interface**: Streamlit-based web interface for easy interaction
- **Session Management**: 30-minute session timeout with Redis backend
- **Data Discovery**: Automatically describes available metrics and time periods

## 📊 Sample Questions

- "What was our revenue in Q2 2024?"
- "How many bookings did we have last quarter?"
- "Compare our performance between Q1 and Q2 2024"
- "What are our top performing metrics this year?"
- "Show me occupancy rates by quarter"

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Streamlit    │    │   FastAPI       │    │   BigQuery      │
│   Chat UI      │◄──►│   Backend       │◄──►│   Database      │
│   (Port 8501)  │    │   (Port 8000)   │    │   (GCP)         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   LangChain     │
                       │   + OpenAI      │
                       │   + Tools       │
                       └─────────────────┘
```

## 🛠️ Technology Stack

- **Backend**: FastAPI, LangChain, OpenAI GPT-4
- **Database**: Google BigQuery
- **Frontend**: Streamlit
- **Session Management**: Redis (with in-memory fallback)
- **Authentication**: API Key-based (placeholder for OAuth)
- **Deployment**: Docker-ready, cloud-deployable

## 📋 Prerequisites

- Python 3.8+
- Google Cloud Platform account
- OpenAI API key
- Redis (optional, falls back to in-memory)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd Chatbot
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp env.example .env
# Edit .env with your credentials
```

Required environment variables:
```env
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
GCP_PROJECT_ID=your-gcp-project-id
BIGQUERY_DATASET=airbnb_metrics
API_KEY=demo-key-12345
```

### 3. Set Up BigQuery

```bash
# Extract data from PDF (creates sample data)
python scripts/extract_pdf_data.py

# Set up BigQuery dataset and tables
python scripts/setup_bigquery.py
```

### 4. Start the Application

```bash
# Terminal 1: Start FastAPI backend
python main.py

# Terminal 2: Start Streamlit chat interface
python run_chat.py
```

### 5. Access the Application

- **Chat Interface**: http://localhost:8501
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health

## 📁 Project Structure

```
Chatbot/
├── src/
│   ├── agents/           # LangChain agents and tools
│   ├── api/              # FastAPI endpoints
│   ├── chat_interface/   # Streamlit UI
│   ├── database/         # BigQuery client
│   └── utils/            # Session management
├── config/               # Configuration files
├── scripts/              # Setup and data extraction
├── data/                 # CSV data files
├── main.py              # FastAPI entry point
├── run_chat.py          # Streamlit entry point
└── requirements.txt     # Dependencies
```

## 🔧 Configuration

### BigQuery Schema

The system uses two main tables:

1. **quarterly_metrics**: Main fact table with all metrics
2. **metric_definitions**: Metadata explaining each metric

### Session Management

- **Timeout**: 30 minutes of inactivity
- **Backend**: Redis (with in-memory fallback)
- **Memory**: Last 10 message exchanges per session

### API Authentication

- **Method**: API Key in header (`X-API-Key`)
- **Default Key**: `demo-key-12345`
- **Future**: OAuth 2.0 integration planned

## 🔌 API Endpoints

### Chat Endpoints

- `POST /api/v1/chat` - Main chat interface
- `POST /api/v1/session/new` - Create new session
- `DELETE /api/v1/session/{session_id}` - Delete session

### Agent Endpoints

- `POST /api/v1/agent/query` - Agent-to-agent communication
- `GET /api/v1/datasets` - Get available datasets

### Utility Endpoints

- `GET /api/v1/health` - Health check
- `GET /api/v1/session/{session_id}/stats` - Session statistics

## 🧪 Testing

```bash
# Test BigQuery connection
curl -H "X-API-Key: demo-key-12345" http://localhost:8000/api/v1/health

# Test chat endpoint
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: demo-key-12345" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test-session", "message": "What data do you have?"}'
```

## 🐳 Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000 8501

CMD ["python", "main.py"]
```

```bash
# Build and run
docker build -t airbnb-chatbot .
docker run -p 8000:8000 -p 8501:8501 airbnb-chatbot
```

## 🔒 Security Considerations

- **API Keys**: Store securely, rotate regularly
- **BigQuery**: Use service account with minimal permissions
- **CORS**: Configure appropriately for production
- **Rate Limiting**: Implement for production use
- **Input Validation**: All inputs are validated and sanitized

## 🚀 Production Deployment

### Google Cloud Run

```bash
# Build container
gcloud builds submit --tag gcr.io/PROJECT_ID/airbnb-chatbot

# Deploy to Cloud Run
gcloud run deploy airbnb-chatbot \
  --image gcr.io/PROJECT_ID/airbnb-chatbot \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### Environment Variables for Production

```env
OPENAI_API_KEY=your_production_key
GOOGLE_APPLICATION_CREDENTIALS=/app/credentials.json
GCP_PROJECT_ID=your-production-project
BIGQUERY_DATASET=airbnb_metrics_prod
API_KEY=your_secure_api_key
REDIS_URL=redis://your-redis-instance:6379
```

## 📈 Monitoring and Logging

- **Logs**: Structured logging with configurable levels
- **Health Checks**: Built-in endpoint for monitoring
- **Session Stats**: Track active sessions and usage
- **Error Handling**: Comprehensive error handling and reporting

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the logs for error details

## 🔮 Future Enhancements

- **Multi-dataset Support**: Handle multiple companies/datasets
- **Advanced Analytics**: Trend analysis and forecasting
- **Voice Interface**: Speech-to-text integration
- **Mobile App**: React Native mobile interface
- **Advanced Security**: OAuth 2.0, RBAC, audit logs
- **Performance**: Query caching, connection pooling
- **Monitoring**: Prometheus metrics, Grafana dashboards

---

**Built with ❤️ using LangChain, FastAPI, and Streamlit**
