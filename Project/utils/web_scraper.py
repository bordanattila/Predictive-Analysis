"""
craigslist_scraper.py - Craigslist Cars Scraper

Simple, reliable scraper for Craigslist car listings. Much easier than Cars.com!
Minimal JavaScript, simple HTML structure, perfect for learning/testing.

Usage:
    from utils.craigslist_scraper import scrape_craigslist_cars
    
    df = scrape_craigslist_cars(
        city="tampa",
        max_results=100,
        output_file="cars_data.csv"
    )
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import logging
import hashlib
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
REQUEST_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}

TARGET_COLUMNS = [
    'ID', 'Price', 'Levy', 'Manufacturer', 'Model', 'Prod. year', 
    'Category', 'Leather interior', 'Fuel type', 'Engine volume', 'Mileage',
    'Cylinders', 'Gear box type', 'Drive wheels', 'Doors', 'Wheel',
    'Color', 'Airbags'
]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def polite_sleep(base_delay: float = 2.0):
    """Add random delay between requests"""
    time.sleep(base_delay + random.random())


def fetch_page(url: str, session: requests.Session) -> Optional[BeautifulSoup]:
    """Fetch a page and return BeautifulSoup object."""
    try:
        logger.info(f"Fetching: {url}")
        response = session.get(url, headers=REQUEST_HEADERS, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'html.parser')
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch {url}: {e}")
        return None


def extract_number(text: str) -> Optional[float]:
    """Extract first number from text string"""
    if not text:
        return None
    match = re.search(r'[\d,]+\.?\d*', text)
    if match:
        return float(match.group().replace(',', ''))
    return None


def miles_to_km(miles: float) -> int:
    """Convert miles to kilometers, rounded to integer"""
    if miles is None:
        return None
    return round(miles * 1.60934)


def normalize_fuel_type(fuel: str) -> str:
    """Normalize fuel type to British English lowercase"""
    if not fuel:
        return ""
    fuel = fuel.lower().strip()
    if fuel in ['gas', 'gasoline']:
        return 'petrol'
    elif 'hybrid' in fuel:
        return 'hybrid'
    elif fuel in ['diesel', 'electric']:
        return fuel
    return fuel


def normalize_transmission(trans: str) -> str:
    """Normalize transmission type"""
    if not trans:
        return ""
    trans = trans.lower().strip()
    if 'auto' in trans or 'cvt' in trans:
        return 'Automatic'
    elif 'manual' in trans:
        return 'Manual'
    return 'Other'


def normalize_drivetrain(drive: str) -> str:
    """Normalize drivetrain"""
    if not drive:
        return ""
    drive = drive.lower().strip()
    if 'fwd' in drive or 'front' in drive:
        return 'FWD'
    elif 'rwd' in drive or 'rear' in drive:
        return 'RWD'
    elif 'awd' in drive or '4wd' in drive or 'all' in drive or 'four' in drive:
        return 'AWD/4WD'
    return drive


# ============================================================================
# LISTING COLLECTION
# ============================================================================

def collect_listing_urls(city: str, max_results: int, session: requests.Session) -> List[str]:
    """Collect listing URLs from Craigslist search results."""
    base_url = f"https://{city}.craigslist.org/search/cta"
    all_urls = []
    
    results_per_page = 120  # Craigslist shows 120 results per page
    max_pages = (max_results // results_per_page) + 1
    
    for page_num in range(max_pages):
        offset = page_num * results_per_page
        search_url = f"{base_url}?s={offset}"
        
        soup = fetch_page(search_url, session)
        if not soup:
            logger.warning(f"Failed to fetch page at offset {offset}")
            break
        
        # Try multiple selectors for Craigslist's changing HTML
        listings = []
        
        # New Craigslist design (2024+)
        listings = soup.find_all('a', class_='titlestring')
        
        # Fallback: older design
        if not listings:
            listings = soup.find_all('a', class_='result-title')
        
        # Fallback: find all links in result rows
        if not listings:
            result_rows = soup.find_all('li', class_='cl-search-result')
            for row in result_rows:
                link = row.find('a', href=True)
                if link:
                    listings.append(link)
        
        # Last resort: any link that looks like a listing
        if not listings:
            all_links = soup.find_all('a', href=True)
            listings = [link for link in all_links if '/cto/' in link.get('href', '') or '/ctd/' in link.get('href', '')]
        
        if not listings:
            logger.warning(f"No more listings found at offset {offset}")
            logger.debug(f"Page HTML preview: {str(soup)[:500]}")
            break
        
        for listing in listings:
            href = listing.get('href')
            if href:
                # Make sure it's a full URL
                if not href.startswith('http'):
                    href = urljoin(f"https://{city}.craigslist.org", href)
                all_urls.append(href)
                if len(all_urls) >= max_results:
                    break
        
        logger.info(f"Collected {len(all_urls)} URLs so far...")
        
        if len(all_urls) >= max_results:
            break
        
        polite_sleep()
    
    logger.info(f"Collected {len(all_urls)} total listing URLs")
    return all_urls[:max_results]


# ============================================================================
# LISTING PARSER
# ============================================================================

def parse_listing_detail(url: str, soup: BeautifulSoup) -> Dict:
    """Parse a single Craigslist listing page."""
    data = {col: "" for col in TARGET_COLUMNS}
    data['URL'] = url
    
    try:
        # Extract listing ID from URL
        id_match = re.search(r'/(\d+)\.html', url)
        if id_match:
            data['ID'] = id_match.group(1)
        else:
            data['ID'] = hashlib.md5(url.encode()).hexdigest()[:10]
        
        # Price - multiple possible locations
        price_elem = soup.find('span', class_='price')
        if not price_elem:
            price_elem = soup.find(class_='price')
        if not price_elem:
            # Look in postingtitle area
            posting_title = soup.find('span', class_='postingtitletext')
            if posting_title:
                price_elem = posting_title.find('span', class_='price')
        
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            price_num = extract_number(price_text)
            if price_num:
                data['Price'] = int(price_num)
        
        # Title - multiple possible locations
        title_elem = soup.find('span', id='titletextonly')
        if not title_elem:
            title_elem = soup.find('h1', class_='postingtitle')
        if not title_elem:
            posting_title = soup.find('span', class_='postingtitletext')
            if posting_title:
                title_elem = posting_title
        
        if title_elem:
            title_text = title_elem.get_text(strip=True)
            # Remove price from title if present
            title_text = re.sub(r'\$[\d,]+', '', title_text).strip()
            
            # Extract year (4 digits)
            year_match = re.search(r'\b(19|20)\d{2}\b', title_text)
            if year_match:
                data['Prod. year'] = int(year_match.group(0))
            
            # Try to extract make and model
            title_no_year = re.sub(r'\b(19|20)\d{2}\b', '', title_text).strip()
            parts = [p for p in title_no_year.split() if p]
            
            if len(parts) >= 1:
                data['Manufacturer'] = parts[0]
            if len(parts) >= 2:
                data['Model'] = parts[1]
        
        # Attributes - try both old and new structures
        # New structure: div with class "valu"
        attr_divs = soup.find_all('div', class_='valu')
        for div in attr_divs:
            text = div.get_text(strip=True).lower()
            
            # Try to determine what this attribute is
            parent = div.find_parent('div', class_='attr')
            if parent:
                label_div = parent.find('div', class_='labl')
                if label_div:
                    label = label_div.get_text(strip=True).lower()
                else:
                    label = ""
            else:
                label = ""
            
            full_text = f"{label} {text}".lower()
            
            # Parse based on content
            if 'odometer' in label or re.search(r'\d+k?\s*(miles|mi)', text):
                miles = extract_number(text)
                if miles:
                    data['Mileage'] = miles_to_km(miles)
            
            elif 'fuel' in label or any(f in text for f in ['gas', 'diesel', 'electric', 'hybrid']):
                data['Fuel type'] = normalize_fuel_type(text)
            
            elif 'transmission' in label or text in ['automatic', 'manual', 'other']:
                data['Gear box type'] = normalize_transmission(text)
            
            elif 'drive' in label or text in ['fwd', 'rwd', '4wd', 'awd']:
                data['Drive wheels'] = normalize_drivetrain(text)
            
            elif 'cylinders' in label:
                cyl_match = re.search(r'(\d+)', text)
                if cyl_match:
                    data['Cylinders'] = int(cyl_match.group(1))
            
            elif 'type' in label:
                data['Category'] = text
            
            elif 'paint' in label or 'color' in label:
                data['Color'] = text
        
        # Old structure: attrgroup with spans
        attr_groups = soup.find_all('p', class_='attrgroup')
        for group in attr_groups:
            spans = group.find_all('span')
            
            for span in spans:
                text = span.get_text(strip=True).lower()
                
                if not text:
                    continue
                
                # Odometer
                if 'odometer' in text or re.search(r'\d+k?\s*(miles|mi)', text):
                    miles = extract_number(text)
                    if miles and not data['Mileage']:
                        data['Mileage'] = miles_to_km(miles)
                
                # Fuel
                elif any(fuel in text for fuel in ['gas', 'diesel', 'electric', 'hybrid']):
                    if not data['Fuel type']:
                        data['Fuel type'] = normalize_fuel_type(text)
                
                # Transmission
                elif 'transmission' in text or 'automatic' in text or 'manual' in text:
                    if not data['Gear box type']:
                        data['Gear box type'] = normalize_transmission(text)
                
                # Drive
                elif 'drive' in text or any(d in text for d in ['fwd', 'rwd', 'awd', '4wd']):
                    if not data['Drive wheels']:
                        data['Drive wheels'] = normalize_drivetrain(text)
                
                # Cylinders
                elif 'cylinders' in text:
                    if not data['Cylinders']:
                        cyl_match = re.search(r'(\d+)', text)
                        if cyl_match:
                            data['Cylinders'] = int(cyl_match.group(1))
                
                # Type
                elif 'type:' in text:
                    if not data['Category']:
                        type_match = re.search(r'type:\s*(.+)', text, re.I)
                        if type_match:
                            data['Category'] = type_match.group(1).strip()
                
                # Color
                elif 'paint color:' in text:
                    if not data['Color']:
                        color_match = re.search(r'paint color:\s*(.+)', text, re.I)
                        if color_match:
                            data['Color'] = color_match.group(1).strip()
        
        # VIN - in posting body
        body = soup.find('section', id='postingbody')
        if body:
            body_text = body.get_text()
            vin_match = re.search(r'\b([A-HJ-NPR-Z0-9]{17})\b', body_text)
            if vin_match:
                data['VIN'] = vin_match.group(1)
        
        # Default values
        data['Levy'] = ""
        data['Wheel'] = ""
        data['Airbags'] = ""
        if not data.get('Leather interior'):
            data['Leather interior'] = ""
        if not data.get('Engine volume'):
            data['Engine volume'] = ""
        if not data.get('Doors'):
            data['Doors'] = ""
        
    except Exception as e:
        logger.error(f"Error parsing listing {url}: {e}", exc_info=True)
    
    return data


def scrape_listing(url: str, session: requests.Session) -> Optional[Dict]:
    """Scrape a single listing URL."""
    try:
        soup = fetch_page(url, session)
        if not soup:
            return None
        
        data = parse_listing_detail(url, soup)
        return data
        
    except Exception as e:
        logger.error(f"Failed to scrape {url}: {e}")
        return None


# ============================================================================
# MAIN SCRAPING FUNCTION
# ============================================================================

def scrape_craigslist_cars(city: str = "tampa",
                           max_results: int = 100,
                           output_file: str = None,
                           return_dataframe: bool = True,
                           delay: float = 2.0) -> Optional[pd.DataFrame]:
    """
    Scrape car listings from Craigslist.
    
    Parameters:
    -----------
    city : str, default "tampa"
        Craigslist city subdomain (e.g., "tampa", "newyork", "miami")
    max_results : int, default 100
        Maximum number of listings to scrape
    output_file : str, optional
        Path to save CSV file. If None, doesn't save to file.
    return_dataframe : bool, default True
        Whether to return the DataFrame
    delay : float, default 2.0
        Base delay in seconds between requests
    
    Returns:
    --------
    pandas.DataFrame or None
        DataFrame with scraped data if return_dataframe=True
    
    Examples:
    ---------
    >>> # Basic usage - Tampa area
    >>> df = scrape_craigslist_cars()
    
    >>> # Different city with more results
    >>> df = scrape_craigslist_cars(
    ...     city="miami",
    ...     max_results=200,
    ...     output_file="miami_cars.csv"
    ... )
    
    >>> # Common cities:
    >>> # tampa, miami, orlando, jacksonville (Florida)
    >>> # newyork, boston, chicago, losangeles, seattle, etc.
    """
    session = requests.Session()
    
    # Step 1: Collect listing URLs
    logger.info("=" * 60)
    logger.info("STEP 1: Collecting listing URLs")
    logger.info("=" * 60)
    listing_urls = collect_listing_urls(city, max_results, session)
    
    if not listing_urls:
        logger.warning("No listing URLs found!")
        return pd.DataFrame(columns=TARGET_COLUMNS) if return_dataframe else None
    
    # Step 2: Scrape each listing
    logger.info("=" * 60)
    logger.info(f"STEP 2: Scraping {len(listing_urls)} listings")
    logger.info("=" * 60)
    
    all_data = []
    for idx, url in enumerate(listing_urls, 1):
        logger.info(f"Scraping listing {idx}/{len(listing_urls)}")
        data = scrape_listing(url, session)
        if data:
            all_data.append(data)
        
        if idx < len(listing_urls):
            time.sleep(delay + random.random())
    
    # Step 3: Create DataFrame
    logger.info("=" * 60)
    logger.info("STEP 3: Creating DataFrame")
    logger.info("=" * 60)
    
    df = pd.DataFrame(all_data, columns=TARGET_COLUMNS)
    
    # Ensure proper data types
    numeric_cols = ['Price', 'Prod. year', 'Mileage', 'Cylinders', 'Doors', 'Engine volume']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    logger.info(f"Successfully scraped {len(df)} listings")
    
    # Save to file if requested
    if output_file:
        df.to_csv(output_file, index=False)
        logger.info(f"✓ Data saved to {output_file}")
    
    # Print summary
    logger.info("\n" + "=" * 60)
    logger.info("SCRAPING SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total listings scraped: {len(df)}")
    logger.info(f"Listings with Price: {df['Price'].notna().sum()}")
    logger.info(f"Unique manufacturers: {df['Manufacturer'].nunique()}")
    if len(df[df['Price'].notna()]) > 0:
        logger.info(f"Price range: ${df['Price'].min():.0f} - ${df['Price'].max():.0f}")
    
    return df if return_dataframe else None


# ============================================================================
# STANDALONE EXECUTION
# ============================================================================

# if __name__ == "__main__":
#     """Run scraper when executed directly"""
    
#     # Example: Scrape Tampa Craigslist
#     df = scrape_craigslist_cars(
#         city="tampa",
#         max_results=50,
#         output_file="craigslist_cars.csv"
#     )
    
#     print("\n" + "=" * 60)
#     print("PREVIEW OF SCRAPED DATA")
#     print("=" * 60)
#     print(df.head(10))
    
#     print("\n" + "=" * 60)
#     print("COLUMN COMPLETENESS")
#     print("=" * 60)
#     completeness = (df.notna().sum() / len(df) * 100).round(1)
#     for col, pct in completeness.items():
#         print(f"{col:20s}: {pct:5.1f}%")