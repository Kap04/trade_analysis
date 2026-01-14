import asyncio
import httpx
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import logging
from duckduckgo_search import DDGS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataCollector:
    """Collects market data through web search and scraping."""
    
    def __init__(self):
        """Initialize the data collector."""
        self.timeout = httpx.Timeout(10.0, connect=5.0)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    async def search_sector_news(self, sector: str, max_results: int = 5) -> List[Dict[str, str]]:
        """
        Search for recent news about a sector using DuckDuckGo.
        
        Args:
            sector: Sector name to search for
            max_results: Maximum number of results to return
            
        Returns:
            List of search results with title, url, and snippet
        """
        try:
            # Keep the query broad enough so generic sectors
            # like banking, tourism, technology, etc. still
            # return results reliably.
            query = f"{sector} sector India market news India {datetime.now().year}"
            logger.info(f"Searching for: {query}")
            
            # Use DuckDuckGo search
            with DDGS() as ddgs:
                results = []
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        'title': r.get('title', ''),
                        'url': r.get('href', ''),
                        'snippet': r.get('body', '')
                    })
                
                logger.info(f"Found {len(results)} search results")
                return results
                
        except Exception as e:
            logger.error(f"Error searching for sector news: {e}")
            return []
    
    async def scrape_article(self, url: str) -> Optional[Dict[str, str]]:
        """
        Scrape content from a single article URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            Dictionary with scraped content or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'lxml')
                
                # Remove script and style elements
                for script in soup(["script", "style", "nav", "footer", "header"]):
                    script.decompose()
                
                # Try to find article content
                content = ""
                
                # Common article content selectors
                article_selectors = [
                    'article',
                    '[class*="article"]',
                    '[class*="content"]',
                    '[class*="post"]',
                    'main',
                    '.story-body',
                    '.article-body'
                ]
                
                for selector in article_selectors:
                    article_element = soup.select_one(selector)
                    if article_element:
                        paragraphs = article_element.find_all('p')
                        if paragraphs:
                            content = ' '.join([p.get_text().strip() for p in paragraphs])
                            break
                
                # Fallback: get all paragraphs
                if not content:
                    paragraphs = soup.find_all('p')
                    content = ' '.join([p.get_text().strip() for p in paragraphs[:10]])
                
                # Get title
                title = ""
                title_tag = soup.find('h1') or soup.find('title')
                if title_tag:
                    title = title_tag.get_text().strip()
                
                # Truncate content to reasonable length
                content = content[:5000] if content else ""
                
                if content:
                    logger.info(f"Successfully scraped content from {url[:50]}...")
                    return {
                        'url': url,
                        'title': title,
                        'content': content
                    }
                else:
                    logger.warning(f"No content found at {url}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None
    
    async def scrape_multiple_articles(self, urls: List[str], max_concurrent: int = 3) -> List[Dict[str, str]]:
        """
        Scrape multiple articles concurrently.
        
        Args:
            urls: List of URLs to scrape
            max_concurrent: Maximum number of concurrent requests
            
        Returns:
            List of scraped articles
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scrape_with_semaphore(url: str):
            async with semaphore:
                return await self.scrape_article(url)
        
        tasks = [scrape_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None and exceptions
        articles = [r for r in results if isinstance(r, dict) and r is not None]
        logger.info(f"Successfully scraped {len(articles)} out of {len(urls)} articles")
        
        return articles
    
    async def collect_sector_data(self, sector: str) -> Dict[str, any]:
        """
        Collect comprehensive data about a sector.
        
        Args:
            sector: Sector name
            
        Returns:
            Dictionary with search results and scraped articles
        """
        logger.info(f"Starting data collection for sector: {sector}")
        
        # Step 1: Search for news
        search_results = await self.search_sector_news(sector, max_results=8)
        
        if not search_results:
            logger.warning(f"No search results found for {sector}")
            return {
                'sector': sector,
                'search_results': [],
                'articles': [],
                'collected_at': datetime.utcnow().isoformat()
            }
        
        # Step 2: Extract URLs from search results
        urls = [result['url'] for result in search_results if result.get('url')]
        
        # Step 3: Scrape articles (limit to top 5 to avoid timeout)
        articles = await self.scrape_multiple_articles(urls[:5], max_concurrent=3)
        
        logger.info(f"Data collection complete for {sector}")
        
        return {
            'sector': sector,
            'search_results': search_results,
            'articles': articles,
            'collected_at': datetime.utcnow().isoformat(),
            'total_sources': len(search_results),
            'scraped_articles': len(articles)
        }
    
    async def get_sector_summary(self, sector: str) -> str:
        """
        Get a text summary of all collected data.
        
        Args:
            sector: Sector name
            
        Returns:
            Formatted text summary
        """
        data = await self.collect_sector_data(sector)
        
        summary_parts = [
            f"# Market Data Collection for {sector.title()} Sector",
            f"\nCollected at: {data['collected_at']}",
            f"Total sources found: {data['total_sources']}",
            f"Articles scraped: {data['scraped_articles']}\n",
            "\n## Search Results Summary:\n"
        ]
        
        for idx, result in enumerate(data['search_results'], 1):
            summary_parts.append(f"{idx}. {result['title']}")
            summary_parts.append(f"   {result['snippet'][:200]}...")
            summary_parts.append(f"   Source: {result['url']}\n")
        
        if data['articles']:
            summary_parts.append("\n## Detailed Article Content:\n")
            for idx, article in enumerate(data['articles'], 1):
                summary_parts.append(f"\n### Article {idx}: {article['title']}")
                summary_parts.append(f"Content: {article['content'][:1000]}...")
                summary_parts.append(f"URL: {article['url']}\n")
        
        return '\n'.join(summary_parts)
