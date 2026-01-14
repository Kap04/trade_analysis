import re
from typing import List
from fastapi import HTTPException, status

# Whitelist of allowed sectors
ALLOWED_SECTORS = [
    "pharmaceuticals",
    "technology",
    "agriculture",
    "automotive",
    "banking",
    "textiles",
    "chemicals",
    "energy",
    "steel",
    "infrastructure",
    "real_estate",
    "fmcg",
    "telecom",
    "healthcare",
    "education",
    "renewable_energy",
    "manufacturing",
    "logistics",
    "tourism",
    "retail"
]


def validate_sector_name(sector: str) -> str:
    """
    Validate and sanitize sector name input.
    
    Args:
        sector: Sector name to validate
        
    Returns:
        Sanitized sector name
        
    Raises:
        HTTPException: If sector name is invalid
    """
    # Convert to lowercase and replace spaces with underscores
    sector = sector.lower().strip().replace(" ", "_")
    
    # Check if sector contains only alphanumeric characters and underscores
    if not re.match(r'^[a-z0-9_]+$', sector):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sector name. Only letters, numbers, and underscores are allowed."
        )
    
    # Check if sector is in whitelist
    if sector not in ALLOWED_SECTORS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Sector '{sector}' is not supported. Allowed sectors: {', '.join(ALLOWED_SECTORS)}"
        )
    
    return sector


def get_allowed_sectors() -> List[str]:
    """Get list of all allowed sectors."""
    return ALLOWED_SECTORS.copy()


def sanitize_text(text: str, max_length: int = 10000) -> str:
    """
    Sanitize text input to prevent injection attacks.
    
    Args:
        text: Text to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Truncate to max length
    text = text[:max_length]
    
    # Remove potentially harmful characters
    # Keep alphanumeric, common punctuation, and whitespace
    text = re.sub(r'[^\w\s\-.,;:!?()\[\]{}\'\"\/&%$#@+]', '', text)
    
    return text.strip()
