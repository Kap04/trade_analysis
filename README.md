# Trade Opportunities API

A FastAPI-based service that analyzes market data and provides trade opportunity insights for specific sectors in India.

## 🚀 Features

- **Market Data Collection**: Automated web search and scraping of recent market news
- **AI-Powered Analysis**: Google Gemini API integration for comprehensive sector analysis
- **Structured Reports**: Markdown-formatted reports with actionable insights
- **Security**: JWT authentication with rate limiting (10 requests/hour)
- **Caching**: In-memory caching for improved performance
- **Async Processing**: Fast, non-blocking API operations

## 📋 Requirements

- Python 3.9+
- Google Gemini API key (free tier available)
- Internet connection for web scraping

## 🛠️ Installation

### 1. Clone/Navigate to Project Directory

```bash
cd python_assignment
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the root directory:

```bash
# Copy the example file
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# API Keys
GEMINI_API_KEY=your_gemini_api_key_here

# JWT Configuration
SECRET_KEY=your_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60


# Rate Limiting
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_PERIOD=3600

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

#### Get Gemini API Key:
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with Google account
3. Create API key (free tier available)
4. Copy and paste into `.env` file

#### Generate Secret Key:
```bash
# Option 1: Using Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Option 2: Using OpenSSL (if available)
openssl rand -hex 32
```

## 🚀 Running the Application

### Start the Server

```bash
# Option 1: Using Python directly
python -m app.main

# Option 2: Using Uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API Base**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📖 API Usage

### 1. Authentication

#### Register (Optional - Demo account available)

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "testpass123",
    "email": "test@example.com"
  }'
```

#### Login

```bash
# Using demo credentials
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "demo_user",
    "password": "demo_password"
  }'
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Save the `access_token` for subsequent requests!**

### 2. List Available Sectors

```bash
curl -X GET "http://localhost:8000/api/v1/sectors" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 3. Analyze a Sector

```bash
curl -X GET "http://localhost:8000/api/v1/analyze/pharmaceuticals" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Response:**
```json
{
  "sector": "pharmaceuticals",
  "report": "# Trade Opportunities Report: Pharmaceuticals Sector\n\n...",
  "metadata": {
    "sector": "pharmaceuticals",
    "generated_at": "2026-01-14T10:30:00",
    "sources_analyzed": 8,
    "articles_analyzed": 5,
    "status": "success",
    "cached": false
  },
  "sources": [...]
}
```

### 4. Download Report as Markdown File

```bash
curl -X GET "http://localhost:8000/api/v1/analyze/pharmaceuticals/download" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -o pharmaceuticals_report.md
```

### 5. Check Rate Limit Status

```bash
curl -X GET "http://localhost:8000/api/v1/rate-limit" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 🎯 Supported Sectors

- pharmaceuticals
- technology
- agriculture
- automotive
- banking
- textiles
- chemicals
- energy
- steel
- infrastructure
- real_estate
- fmcg
- telecom
- healthcare
- education
- renewable_energy
- manufacturing
- logistics
- tourism
- retail

## 📊 API Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/` | API info | ❌ |
| GET | `/api/v1/health` | Health check | ❌ |
| POST | `/api/v1/auth/register` | Register new user | ❌ |
| POST | `/api/v1/auth/login` | Login and get token | ❌ |
| GET | `/api/v1/auth/me` | Get current user info | ✅ |
| GET | `/api/v1/sectors` | List available sectors | ✅ |
| GET | `/api/v1/analyze/{sector}` | Analyze sector | ✅ |
| GET | `/api/v1/analyze/{sector}/download` | Download report | ✅ |
| GET | `/api/v1/rate-limit` | Check rate limit status | ✅ |

## 🏗️ Project Structure

```
python_assignment/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py          # API endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   ├── auth.py            # JWT authentication
│   │   ├── rate_limiter.py    # Rate limiting (token bucket)
│   │   └── security.py        # Input validation
│   ├── services/
│   │   ├── __init__.py
│   │   ├── data_collector.py  # Web search & scraping
│   │   ├── ai_analyzer.py     # Gemini AI integration
│   │   └── report_generator.py # Markdown report generation
│   └── models/
│       ├── __init__.py
│       └── schemas.py         # Pydantic models
├── .env                        # Environment variables (create this)
├── .env.example               # Environment template
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## 🔒 Security Features

1. **JWT Authentication**: Secure token-based authentication
2. **Password Hashing**: Bcrypt hashing for password storage
3. **Input Validation**: Whitelist-based sector validation
4. **Rate Limiting**: Token bucket algorithm (10 req/hour)
5. **Session Management**: In-memory session tracking
6. **CORS**: Configurable cross-origin resource sharing

## 🧪 Testing the API

### Using the Interactive Docs

1. Open http://localhost:8000/docs
2. Click "Authorize" button
3. Login to get token
4. Paste token in format: `Bearer <your_token>`
5. Try the endpoints!

### Using Postman

1. Import the API into Postman
2. Set Authorization to "Bearer Token"
3. Paste your access token
4. Send requests

### Using Python

```python
import requests

# Login
response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    json={"username": "demo_user", "password": "demo_password"}
)
token = response.json()["access_token"]

# Analyze sector
headers = {"Authorization": f"Bearer {token}"}
response = requests.get(
    "http://localhost:8000/api/v1/analyze/pharmaceuticals",
    headers=headers
)

report = response.json()
print(report["report"])
```

## 🎨 Workflow Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  FastAPI    │ ◄─── JWT Auth + Rate Limiting
└──────┬──────┘
       │
       ▼
┌──────────────────────────────┐
│      Data Collection          │
│  ┌────────────────────────┐  │
│  │  1. DuckDuckGo Search  │  │ ◄─── Find recent news
│  └────────────────────────┘  │
│  ┌────────────────────────┐  │
│  │  2. Web Scraping       │  │ ◄─── Extract full articles
│  └────────────────────────┘  │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│      AI Analysis              │
│  ┌────────────────────────┐  │
│  │  Google Gemini API     │  │ ◄─── Analyze all data
│  └────────────────────────┘  │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│    Report Generation          │
│  ┌────────────────────────┐  │
│  │  Markdown Formatter    │  │ ◄─── Structure report
│  └────────────────────────┘  │
│  ┌────────────────────────┐  │
│  │  Cache Manager         │  │ ◄─── Store for reuse
│  └────────────────────────┘  │
└──────┬───────────────────────┘
       │
       ▼
┌─────────────┐
│   Report    │
└─────────────┘
```

## ⚠️ Troubleshooting

### Import Errors
```bash
# Make sure you're in the project root and venv is activated
python -m app.main
```

### Gemini API Errors
- Check if API key is valid
- Verify API key in `.env` file
- Check [API quotas](https://ai.google.dev/)

### Rate Limit Issues
- Wait for the time period to reset (1 hour)
- Check status at `/api/v1/rate-limit`
- Adjust limits in `.env` if needed

### Connection Errors
- Check if the server is running
- Verify port 8000 is not in use
- Check firewall settings

## 📝 Notes

- **In-Memory Storage**: All data (sessions, cache, rate limits) is stored in memory and will be lost on restart
- **Demo Account**: Pre-configured demo account available for testing
- **Rate Limits**: Default is 10 requests per hour per user
- **Caching**: Reports are cached for 1 hour per user per sector
- **Web Scraping**: Respectful scraping with timeouts and error handling

## 🔄 Future Enhancements

- Database integration (PostgreSQL/MongoDB)
- Redis for distributed caching and rate limiting
- Background tasks with Celery
- WebSocket support for real-time updates
- PDF report generation
- Email notifications
- Advanced analytics dashboard
- Multi-language support

## 📄 License

This project is created for the assignment evaluation purposes.

## 👥 Demo Credentials

**Default Test Account:**
- Username: `demo_user`
- Password: `demo_password`

## 🆘 Support

For issues or questions:
1. Check the logs for error messages
2. Review the API documentation at `/docs`
3. Verify environment variables in `.env`
4. Ensure all dependencies are installed

---

**Built with ❤️ using FastAPI, Google Gemini AI, and Python**
