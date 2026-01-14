from fastapi import FastAPI, Request, status, Depends, Query, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import logging
import sys

from app.api.routes import router
import app.api.routes as api_routes
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.auth import verify_token, fake_users_db
from app.core.rate_limiter import rate_limiter
from app.core.security import validate_sector_name
from app.models.schemas import AnalysisResponse, AnalysisMetadata, DataSource

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Trade Opportunities API...")
    logger.info("Initializing services...")
    yield
    # Shutdown
    logger.info("Shutting down Trade Opportunities API...")


# Create FastAPI application
app = FastAPI(
    title="Trade Opportunities API",
    description="""
    ## Trade Opportunities Analysis API
    
    This API analyzes market data and provides trade opportunity insights for specific sectors in India.
    
    ### Features
    - 🔍 **Market Data Collection**: Searches and scrapes recent market news and data
    - 🤖 **AI Analysis**: Uses Google Gemini API for comprehensive market analysis
    - 📊 **Structured Reports**: Generates detailed markdown reports with actionable insights
    - 🔐 **Secure**: JWT authentication and rate limiting
    - ⚡ **Fast**: Async processing and in-memory caching
    
    ### Authentication
    1. Register a new account using `/auth/register` (or use demo credentials)
    2. Login using `/auth/login` to get an access token
    3. Use the token in the Authorization header: `Bearer <token>`
    
    **Demo Credentials:**
    - Username: `demo_user`
    - Password: `demo_password`
    
    ### Rate Limits
    - 10 requests per hour per user
    - Check your status at `/rate-limit`
    
    ### Workflow
    1. Authenticate and get access token
    2. Check available sectors at `/sectors`
    3. Request analysis for a sector at `/analyze/{sector}`
    4. Download report as .md file at `/analyze/{sector}/download`
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "detail": [str(error) for error in exc.errors()]
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred. Please try again later."
        }
    )


# Include routers
app.include_router(router, prefix="/api/v1")


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint - API information.
    """
    return {
        "message": "Trade Opportunities API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/v1/health",
        "status": "operational"
    }


security = HTTPBearer()


@app.get("/api/v1/analyze/{sector}", response_model=AnalysisResponse, tags=["Analysis-Direct"])
async def analyze_sector_direct(
    sector: str,
    include_raw_data: bool = Query(False),
    cache_enabled: bool = Query(True),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Direct analysis endpoint override to avoid any body requirements."""
    # Auth
    token = credentials.credentials
    payload = verify_token(token)
    username = payload.get("sub")
    user = fake_users_db.get(username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    # Rate limiting
    if not rate_limiter.check_rate_limit(username):
        stats = rate_limiter.get_user_stats(username)
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "stats": stats,
            },
        )
    rate_limiter.log_request(username)

    # Validate sector
    sector = validate_sector_name(sector)

    # Cache
    if cache_enabled:
        cached_report = api_routes.report_generator.get_cached_report(sector, username)
        if cached_report:
            metadata = AnalysisMetadata(
                sector=sector,
                generated_at="",
                sources_analyzed=0,
                articles_analyzed=0,
                status="cached",
                cached=True,
            )
            return AnalysisResponse(
                sector=sector,
                report=cached_report,
                metadata=metadata,
                sources=[],
            )

    # Collect and analyze
    collected_data = await api_routes.data_collector.collect_sector_data(sector)
    analysis_result = await api_routes.ai_analyzer.analyze_sector(sector, collected_data)
    report = api_routes.report_generator.generate_report(
        sector=sector,
        analysis_result=analysis_result,
        collected_data=collected_data,
        user=username,
    )

    sources = [
        DataSource(
            title=r.get("title", "Untitled"),
            url=r.get("url", "#"),
            snippet=r.get("snippet", "")[:200],
        )
        for r in collected_data.get("search_results", [])
    ]

    metadata = AnalysisMetadata(
        sector=sector,
        generated_at=collected_data.get("collected_at", ""),
        sources_analyzed=len(collected_data.get("search_results", [])),
        articles_analyzed=len(collected_data.get("articles", [])),
        status=analysis_result.get("status", "success"),
        cached=False,
    )

    response_data = {
        "sector": sector,
        "report": report,
        "metadata": metadata,
        "sources": sources,
    }
    if include_raw_data:
        response_data["raw_data"] = collected_data

    return AnalysisResponse(**response_data)


if __name__ == "__main__":
    import uvicorn
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    
    logger.info(f"Starting server on {host}:{port}")
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
