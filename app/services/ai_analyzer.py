import google.generativeai as genai
import os
from typing import Dict, Optional
import logging
from dotenv import load_dotenv
import asyncio

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIAnalyzer:
    """Analyzes market data using Google Gemini API."""
    
    def __init__(self):
        """Initialize the AI analyzer with Gemini API."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.error("GEMINI_API_KEY not found in environment variables")
            raise ValueError("GEMINI_API_KEY is required")
        
        genai.configure(api_key=api_key)
        # Allow configuring the model via environment; default to a
        # currently supported Gemini model for text generation.
        # Common options (as of 2025):
        #   - "gemini-1.5-flash" (faster/cheaper)
        #   - "gemini-1.5-pro" (more capable)
        model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash-lite")
        self.model = genai.GenerativeModel(model_name)
        logger.info(f"AI Analyzer initialized with Gemini model: {model_name}")
    
    def _create_analysis_prompt(self, sector: str, collected_data: Dict) -> str:
        """
        Create a detailed prompt for Gemini to analyze market data.
        
        Args:
            sector: Sector name
            collected_data: Dictionary with collected market data
            
        Returns:
            Formatted prompt string
        """
        prompt = f"""You are an expert market analyst specializing in Indian trade opportunities. 
Analyze the following market data for the {sector.upper()} sector in India and provide a comprehensive trade opportunities report.

COLLECTED MARKET DATA:
---
"""
        
        # Add search results
        if collected_data.get('search_results'):
            prompt += "\n## Recent News Headlines and Summaries:\n"
            for idx, result in enumerate(collected_data['search_results'][:8], 1):
                prompt += f"\n{idx}. Title: {result.get('title', 'N/A')}\n"
                prompt += f"   Summary: {result.get('snippet', 'N/A')}\n"
                prompt += f"   Source: {result.get('url', 'N/A')}\n"
        
        # Add scraped article content
        if collected_data.get('articles'):
            prompt += "\n## Detailed Article Content:\n"
            for idx, article in enumerate(collected_data['articles'][:5], 1):
                prompt += f"\n### Article {idx}: {article.get('title', 'N/A')}\n"
                content = article.get('content', '')[:2000]  # Limit content length
                prompt += f"Content: {content}\n"
                prompt += f"Source: {article.get('url', 'N/A')}\n"
        
        prompt += """
---

Based on the above data, provide a comprehensive market analysis report with the following structure:

1. **Executive Summary** (3-4 sentences)
   - Key market trends and overall sector health
   - Primary trade opportunities identified

2. **Market Analysis**
   - Current market size and growth projections
   - Key drivers of growth
   - Major players and market dynamics
   - Recent developments and policy changes

3. **Trade Opportunities**
   - Export opportunities (specific products/services, target markets)
   - Import opportunities (demand areas, supply gaps)
   - Domestic market opportunities
   - Investment opportunities
   - Quantify opportunities where possible (market size, growth rates)

4. **Risk Assessment**
   - Market risks
   - Regulatory challenges
   - Competition analysis
   - External factors (economic, political)

5. **Strategic Recommendations**
   - Actionable entry strategies for businesses
   - Key success factors
   - Timeline considerations
   - Resource requirements

6. **Key Metrics & Statistics**
   - Relevant market data and statistics
   - Growth rates and projections
   - Key performance indicators

Be specific, data-driven, and actionable. Include numbers, percentages, and concrete examples where available from the source data.
Format the response in clean, well-structured markdown.
"""
        
        return prompt
    
    async def analyze_sector(self, sector: str, collected_data: Dict) -> Optional[Dict[str, str]]:
        """
        Analyze collected market data using Gemini AI.
        
        Args:
            sector: Sector name
            collected_data: Dictionary with collected market data
            
        Returns:
            Dictionary with analysis results or None if failed
        """
        try:
            logger.info(f"Starting AI analysis for {sector} sector")
            
            # Check if we have data to analyze
            if not collected_data.get('search_results') and not collected_data.get('articles'):
                logger.warning(f"No data available to analyze for {sector}")
                return {
                    'sector': sector,
                    'analysis': f"# Trade Opportunities Report: {sector.title()} Sector\n\n**Note:** Insufficient market data available for comprehensive analysis. Please try again later or check data sources.",
                    'status': 'insufficient_data'
                }
            
            # Create analysis prompt
            prompt = self._create_analysis_prompt(sector, collected_data)

            # Generate analysis using Gemini with simple retry on rate limits
            max_retries = 3
            base_delay = 2  # seconds
            last_error: Optional[Exception] = None

            for attempt in range(1, max_retries + 1):
                try:
                    logger.info(f"Sending request to Gemini API (attempt {attempt})...")
                    response = self.model.generate_content(prompt)

                    if not response or not getattr(response, "text", None):
                        logger.error("Empty response from Gemini API")
                        last_error = RuntimeError("Empty response from Gemini API")
                    else:
                        analysis_text = response.text
                        logger.info(
                            f"Successfully generated analysis ({len(analysis_text)} characters)"
                        )
                        return {
                            'sector': sector,
                            'analysis': analysis_text,
                            'status': 'success',
                            'sources_analyzed': len(collected_data.get('search_results', [])),
                            'articles_analyzed': len(collected_data.get('articles', []))
                        }

                except Exception as e:
                    last_error = e
                    message = str(e).lower()
                    # Heuristically detect rate-limit style errors
                    if "429" in message or "rate limit" in message or "resource exhausted" in message:
                        logger.warning(
                            f"Gemini rate limit encountered on attempt {attempt}: {e}"
                        )
                        if attempt < max_retries:
                            delay = base_delay * attempt
                            logger.info(f"Waiting {delay} seconds before retrying...")
                            await asyncio.sleep(delay)
                            continue
                    else:
                        logger.error(f"Error during AI analysis (non-retriable): {e}")
                        break

            # If we reach here, all attempts failed
            error_msg = (
                "AI analysis is temporarily unavailable due to rate limits or an internal "
                "error. Please try again later."
            )
            logger.error(f"AI analysis failed after retries: {last_error}")
            return {
                'sector': sector,
                'analysis': f"# Trade Opportunities Report: {sector.title()} Sector\n\n"
                            f"**Note:** {error_msg}",
                'status': 'rate_limited',
                'sources_analyzed': len(collected_data.get('search_results', [])),
                'articles_analyzed': len(collected_data.get('articles', []))
            }

        except Exception as e:
            logger.error(f"Error during AI analysis: {e}")
            return {
                'sector': sector,
                'analysis': f"# Trade Opportunities Report: {sector.title()} Sector\n\n"
                            "**Note:** An unexpected error occurred during AI analysis. "
                            "Please try again later.",
                'status': 'error',
                'sources_analyzed': len(collected_data.get('search_results', [])),
                'articles_analyzed': len(collected_data.get('articles', []))
            }
    
    async def generate_quick_summary(self, sector: str, text_data: str) -> Optional[str]:
        """
        Generate a quick summary of text data.
        
        Args:
            sector: Sector name
            text_data: Text to summarize
            
        Returns:
            Summary text or None if failed
        """
        try:
            prompt = f"""Provide a brief 3-4 sentence summary of the following market information about the {sector} sector in India:

{text_data[:3000]}

Focus on key opportunities and trends."""
            
            response = self.model.generate_content(prompt)
            
            if response and response.text:
                return response.text
            return None
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return None
