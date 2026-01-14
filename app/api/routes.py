from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import PlainTextResponse
from datetime import datetime, timedelta
from typing import Optional

from app.models.schemas import (
    UserLogin,
    UserRegister,
    Token,
    UserResponse,
    AnalysisResponse,
    AnalysisMetadata,
    DataSource,
    RateLimitInfo,
    SectorsListResponse,
    HealthResponse
)
from app.core.auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    register_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from app.core.rate_limiter import check_rate_limit_dependency, rate_limiter
from app.core.security import validate_sector_name, get_allowed_sectors
from app.services.data_collector import DataCollector
from app.services.ai_analyzer import AIAnalyzer
from app.services.report_generator import ReportGenerator

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize services
data_collector = DataCollector()
ai_analyzer = AIAnalyzer()
report_generator = ReportGenerator()


@router.post("/auth/register", response_model=UserResponse, tags=["Authentication"])
async def register(user_data: UserRegister):
    """
    Register a new user.
    
    - **username**: Username (3-50 characters)
    - **password**: Password (min 6 characters)
    - **email**: Valid email address
    """
    try:
        result = register_user(user_data.username, user_data.password, user_data.email)
        return result
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/auth/login", response_model=Token, tags=["Authentication"])
async def login(credentials: UserLogin):
    """
    Authenticate user and get access token.
    
    - **username**: Your username
    - **password**: Your password
    
    **Default credentials for testing:**
    - Username: `demo_user`
    - Password: `demo_password`
    """
    user = authenticate_user(credentials.username, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]},
        expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


@router.get("/auth/me", response_model=UserResponse, tags=["Authentication"])
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user information."""
    return {
        "username": current_user["username"],
        "email": current_user["email"]
    }


@router.get("/sectors", response_model=SectorsListResponse, tags=["Sectors"])
async def list_sectors(current_user: dict = Depends(get_current_user)):
    """
    Get list of all available sectors for analysis.
    
    **Requires authentication.**
    """
    sectors = get_allowed_sectors()
    return {
        "sectors": sectors,
        "total": len(sectors),
        "description": "List of available sectors for analysis"
    }


@router.get("/rate-limit", response_model=RateLimitInfo, tags=["Utility"])
async def get_rate_limit_status(current_user: dict = Depends(get_current_user)):
    """
    Check your current rate limit status.
    
    **Requires authentication.**
    """
    stats = rate_limiter.get_user_stats(current_user["username"])
    return stats


@router.get(
    "/analyze/{sector}",
    response_model=AnalysisResponse,
    tags=["Analysis"],
    summary="Analyze sector and generate trade opportunities report"
)
async def analyze_sector(
    sector: str,
    current_user: dict = Depends(get_current_user),
    rate_limited_user: dict = Depends(check_rate_limit_dependency),
    include_raw_data: bool = Query(False, description="Include raw collected data in response"),
    cache_enabled: bool = Query(True, description="Use cached results if available within 1 hour")
):
    """
    Analyze a specific sector and generate a comprehensive trade opportunities report.
    
    **Process:**
    1. Validates sector name
    2. Searches for recent market news and data
    3. Scrapes detailed information from top sources
    4. Uses AI (Gemini) to analyze all collected data
    5. Generates structured markdown report
    
    **Parameters:**
    - **sector**: Sector name (e.g., "pharmaceuticals", "technology", "agriculture")
    - **include_raw_data**: Include raw collected data in response (default: false)
    - **cache_enabled**: Use cached results if available within 1 hour (default: true)
    
    **Rate Limit:** 10 requests per hour per user
    
    **Returns:** Structured analysis report in markdown format
    
    **Example sectors:**
    - pharmaceuticals
    - technology
    - agriculture
    - automotive
    - banking
    """
    try:
        # Validate sector name
        sector = validate_sector_name(sector)
        username = current_user["username"]
        
        logger.info(f"Analysis request for sector '{sector}' by user '{username}'")
        
        # Check cache if enabled
        if cache_enabled:
            cached_report = report_generator.get_cached_report(sector, username)
            if cached_report:
                logger.info(f"Returning cached report for {sector}")
                return AnalysisResponse(
                    sector=sector,
                    report=cached_report,
                    metadata=AnalysisMetadata(
                        sector=sector,
                        generated_at=datetime.utcnow().isoformat(),
                        sources_analyzed=0,
                        articles_analyzed=0,
                        status="cached",
                        cached=True
                    )
                )
        
        # Step 1: Collect data
        logger.info(f"Collecting data for {sector}...")
        collected_data = await data_collector.collect_sector_data(sector)

        # Even if no search results were found, let the AI layer
        # handle "insufficient data" gracefully instead of hard 404.
        # This way the client always receives a structured report
        # explaining that data was not available, rather than an error.

        # Step 2: Analyze with AI
        logger.info(f"Analyzing data with AI for {sector}...")
        analysis_result = await ai_analyzer.analyze_sector(sector, collected_data)
        
        if not analysis_result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI analysis failed. Please try again."
            )
        
        # Step 3: Generate report
        logger.info(f"Generating report for {sector}...")
        report = report_generator.generate_report(
            sector=sector,
            analysis_result=analysis_result,
            collected_data=collected_data,
            user=username
        )
        
        # Prepare response
        sources = [
            DataSource(
                title=result.get('title', 'Untitled'),
                url=result.get('url', '#'),
                snippet=result.get('snippet', '')[:200]
            )
            for result in collected_data.get('search_results', [])
        ]
        
        metadata = AnalysisMetadata(
            sector=sector,
            generated_at=datetime.utcnow().isoformat(),
            sources_analyzed=analysis_result.get('sources_analyzed', 0),
            articles_analyzed=analysis_result.get('articles_analyzed', 0),
            status=analysis_result.get('status', 'success'),
            cached=False
        )
        
        response_data = {
            "sector": sector,
            "report": report,
            "metadata": metadata,
            "sources": sources
        }
        
        if include_raw_data:
            response_data["raw_data"] = collected_data
        
        logger.info(f"Analysis complete for {sector}")
        return AnalysisResponse(**response_data)
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in analyze_sector: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred: {str(e)}"
        )


@router.get(
    "/analyze/{sector}/download",
    response_class=PlainTextResponse,
    tags=["Analysis"],
    summary="Download sector analysis as markdown file"
)
async def download_sector_analysis(
    sector: str,
    current_user: dict = Depends(get_current_user),
    rate_limited_user: dict = Depends(check_rate_limit_dependency)
):
    """
    Generate and download sector analysis report as a .md file.
    
    This endpoint generates the analysis and returns it as a downloadable markdown file.
    """
    try:
        # Validate sector
        sector = validate_sector_name(sector)
        username = current_user["username"]
        
        # Check cache first
        cached_report = report_generator.get_cached_report(sector, username)
        if cached_report:
            return PlainTextResponse(
                content=cached_report,
                media_type="text/markdown",
                headers={
                    "Content-Disposition": f"attachment; filename=trade_opportunities_{sector}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
                }
            )
        
        # Generate new analysis
        collected_data = await data_collector.collect_sector_data(sector)
        analysis_result = await ai_analyzer.analyze_sector(sector, collected_data)
        
        if not analysis_result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate analysis"
            )
        
        report = report_generator.generate_report(
            sector=sector,
            analysis_result=analysis_result,
            collected_data=collected_data,
            user=username
        )
        
        return PlainTextResponse(
            content=report,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f"attachment; filename=trade_opportunities_{sector}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
            }
        )
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error in download endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate downloadable report"
        )


@router.get("/health", response_model=HealthResponse, tags=["Utility"])
async def health_check():
    """
    Health check endpoint.
    
    **No authentication required.**
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }
