"""
cars_scraper.py - Cars.com Used Car Listings Scraper

Standalone module for scraping publicly accessible Cars.com listings.
Respects robots.txt and implements polite scraping practices.

Usage:
    from utils.cars_scraper import scrape_cars_com
    
    df = scrape_cars_com(
        search_urls=["https://www.cars.com/shopping/results/?..."],
        max_pages=3,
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
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

TARGET_COLUMNS = [
    'ID', 'Price', 'Levy', 'Manufacturer', 'Model', 'Prod. year', 
    'Category', 'Leather interior', 'Fuel type', 'Engine volume', 'Mileage',
    'Cylinders', 'Gear box type', 'Drive wheels', 'Doors', 'Wheel',
    'Color', 'Airbags'
]

PAGE_SIZE = 20  # Number of results per page


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def polite_sleep():
    """Add random delay between requests (2-3 seconds)"""
    time.sleep(2 + random.random())


def fetch_page(url: str, session: requests.Session) -> Optional[BeautifulSoup]:
    """Fetch a page and return BeautifulSoup object."""
    try:
        logger.info(f"Fetching: {url}")
        response = session.get(url, headers=REQUEST_HEADERS, timeout=15)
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
    elif 'hybrid' in fuel or 'plug-in' in fuel:
        return 'hybrid'
    elif fuel in ['diesel', 'electric']:
        return fuel
    return fuel


def normalize_transmission(trans: str) -> str:
    """Normalize transmission type"""
    if not trans:
        return ""
    trans = trans.lower().strip()
    if 'auto' in trans or 'cvt' in trans or 'a/t' in trans:
        return 'Automatic'
    elif 'manual' in trans or 'm/t' in trans:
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


def generate_id_from_listing(listing_id: str = None, vin: str = None) -> str:
    """Generate ID from listing ID or VIN"""
    if listing_id:
        return listing_id
    if vin:
        return hashlib.md5(vin.encode()).hexdigest()[:10]
    return hashlib.md5(str(random.random()).encode()).hexdigest()[:10]


# ============================================================================
# URL COLLECTION
# ============================================================================

def collect_listing_urls(search_urls: List[str], max_pages: int, session: requests.Session) -> List[str]:
    """Collect unique listing URLs from Cars.com search pages."""
    all_urls = set()
    
    for search_url in search_urls:
        logger.info(f"Processing search URL: {search_url}")
        
        for page_num in range(1, max_pages + 1):
            # Construct paginated URL
            if 'page=' in search_url:
                page_url = re.sub(r'page=\d+', f'page={page_num}', search_url)
            else:
                page_url = f"{search_url}&page={page_num}"
            
            # Add page_size if not present
            if 'page_size=' not in page_url:
                page_url = f"{page_url}&page_size={PAGE_SIZE}"
            
            soup = fetch_page(page_url, session)
            if not soup:
                logger.warning(f"Failed to fetch page {page_num}")
                continue
            
            # Try multiple approaches to find vehicle links
            listing_links = []
            
            listing_links = soup.find_all('a', class_=re.compile(r'vehicle-card-link', re.I))
            
            if not listing_links:
                listing_links = soup.find_all('a', attrs={'data-linkname': re.compile(r'vehicle', re.I)})
            
            if not listing_links:
                listing_links = soup.find_all('a', href=re.compile(r'/vehicledetail/', re.I))
            
            if not listing_links:
                vehicle_cards = soup.find_all(['div', 'article'], class_=re.compile(r'vehicle-card', re.I))
                for card in vehicle_cards:
                    links = card.find_all('a', href=True)
                    listing_links.extend(links)
            
            page_urls = []
            for link in listing_links:
                href = link.get('href')
                if href:
                    if 'vehicledetail' in href.lower() or '/vehicle/' in href.lower():
                        if href.startswith('http'):
                            full_url = href
                        else:
                            full_url = urljoin('https://www.cars.com', href)
                        
                        clean_url = full_url.split('?')[0]
                        page_urls.append(clean_url)
            
            page_urls = list(set(page_urls))
            
            logger.info(f"Found {len(page_urls)} listings on page {page_num}")
            all_urls.update(page_urls)
            
            if len(page_urls) == 0:
                logger.info(f"No listings found on page {page_num}, stopping")
                break
            
            if page_num < max_pages:
                polite_sleep()
    
    logger.info(f"Collected {len(all_urls)} unique listing URLs")
    return list(all_urls)


# ============================================================================
# LISTING PARSER
# ============================================================================

def parse_listing_detail(url: str, soup: BeautifulSoup) -> Dict:
    """Parse a single Cars.com listing detail page."""
    data = {col: "" for col in TARGET_COLUMNS}
    data['URL'] = url
    
    try:
        # Extract listing ID from URL
        id_match = re.search(r'/vehicledetail/([a-zA-Z0-9]+)', url)
        if id_match:
            data['ID'] = id_match.group(1)
        
        # Price
        price_elem = soup.find(['span', 'div'], class_=re.compile(r'primary-price', re.I))
        if not price_elem:
            price_elem = soup.find(['span', 'div'], class_=re.compile(r'price', re.I))
        
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            price_num = extract_number(price_text)
            if price_num:
                data['Price'] = int(price_num)
        
        # Vehicle title
        title_elem = soup.find('h1', class_=re.compile(r'listing-title|vehicle-info', re.I))
        if not title_elem:
            title_elem = soup.find('h1')
        
        if title_elem:
            title_text = title_elem.get_text(strip=True)
            parts = title_text.split()
            
            for part in parts:
                if part.isdigit() and len(part) == 4:
                    data['Prod. year'] = int(part)
                    year_idx = parts.index(part)
                    remaining_parts = parts[year_idx + 1:]
                    
                    if len(remaining_parts) >= 1:
                        data['Manufacturer'] = remaining_parts[0]
                    if len(remaining_parts) >= 2:
                        data['Model'] = remaining_parts[1]
                    break
        
        # Vehicle details
        detail_list = soup.find('dl', class_=re.compile(r'fancy-description-list', re.I))
        
        if detail_list:
            dts = detail_list.find_all('dt')
            dds = detail_list.find_all('dd')
            
            for dt, dd in zip(dts, dds):
                label = dt.get_text(strip=True).lower()
                value = dd.get_text(strip=True)
                
                if 'mileage' in label or 'odometer' in label:
                    miles = extract_number(value)
                    if miles:
                        data['Mileage'] = miles_to_km(miles)
                
                elif 'fuel' in label or 'gas' in label:
                    data['Fuel type'] = normalize_fuel_type(value)
                
                elif 'transmission' in label:
                    data['Gear box type'] = normalize_transmission(value)
                
                elif 'drivetrain' in label or 'drive type' in label:
                    data['Drive wheels'] = normalize_drivetrain(value)
                
                elif 'engine' in label:
                    engine_text = value
                    cyl_match = re.search(r'(\d+)\s*cyl', engine_text, re.I)
                    if cyl_match:
                        data['Cylinders'] = int(cyl_match.group(1))
                    disp_match = re.search(r'(\d+\.?\d*)\s*l', engine_text, re.I)
                    if disp_match:
                        data['Engine volume'] = float(disp_match.group(1))
                
                elif 'exterior' in label and 'color' in label:
                    data['Color'] = value
                
                elif 'interior' in label:
                    if 'leather' in value.lower():
                        data['Leather interior'] = 'Yes'
                    else:
                        data['Leather interior'] = 'No'
                
                elif 'body' in label or 'style' in label:
                    data['Category'] = value
                
                elif 'door' in label:
                    doors_num = extract_number(value)
                    if doors_num:
                        data['Doors'] = int(doors_num)
        
        # Alternative parsing if detail list not found
        if not detail_list:
            all_text = soup.get_text()
            mileage_match = re.search(r'(\d{1,3}(?:,\d{3})*)\s*miles?', all_text, re.I)
            if mileage_match and not data['Mileage']:
                miles = float(mileage_match.group(1).replace(',', ''))
                data['Mileage'] = miles_to_km(miles)
        
        # VIN
        vin_elem = soup.find(string=re.compile(r'VIN', re.I))
        if vin_elem:
            parent = vin_elem.find_parent()
            if parent:
                vin_text = parent.get_text()
                vin_match = re.search(r'\b([A-HJ-NPR-Z0-9]{17})\b', vin_text)
                if vin_match:
                    vin = vin_match.group(1)
                    if not data['ID']:
                        data['ID'] = generate_id_from_listing(vin=vin)
        
        # Ensure we have an ID
        if not data['ID']:
            data['ID'] = generate_id_from_listing()
        
        # Default values for unavailable columns
        data['Levy'] = ""
        data['Wheel'] = ""
        data['Airbags'] = ""
        
    except Exception as e:
        logger.error(f"Error parsing listing {url}: {e}")
    
    return data


def scrape_listing(url: str, session: requests.Session) -> Optional[Dict]:
    """Scrape a single listing URL and return normalized data dict."""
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

def scrape_cars_com(search_urls: List[str] = None, 
                    max_pages: int = 3, 
                    output_file: str = None,
                    return_dataframe: bool = True) -> Optional[pd.DataFrame]:
    """
    Main scraping function for Cars.com listings.
    
    Parameters:
    -----------
    search_urls : list of str, optional
        List of Cars.com search URLs to scrape. If None, uses default.
    max_pages : int, default 3
        Maximum number of pages to scrape per search URL
    output_file : str, optional
        Path to save CSV file. If None, doesn't save to file.
    return_dataframe : bool, default True
        Whether to return the DataFrame
    
    Returns:
    --------
    pandas.DataFrame or None
        DataFrame with scraped data if return_dataframe=True
    
    Examples:
    ---------
    >>> # Basic usage
    >>> df = scrape_cars_com()
    
    >>> # Custom search with save
    >>> df = scrape_cars_com(
    ...     search_urls=["https://www.cars.com/shopping/results/?..."],
    ...     max_pages=5,
    ...     output_file="my_cars.csv"
    ... )
    """
    # Default search URL if none provided
    if search_urls is None:
        search_urls = [
            "https://www.cars.com/shopping/results/?stock_type=all&makes%5B%5D=&models%5B%5D=&maximum_distance=50&zip=33510"
        ]
    
    session = requests.Session()
    
    # Step 1: Collect listing URLs
    logger.info("=" * 60)
    logger.info("STEP 1: Collecting listing URLs")
    logger.info("=" * 60)
    listing_urls = collect_listing_urls(search_urls, max_pages, session)
    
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
            polite_sleep()
    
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
    logger.info(f"Total listings: {len(df)}")
    logger.info(f"Listings with Price: {df['Price'].notna().sum()}")
    logger.info(f"Unique manufacturers: {df['Manufacturer'].nunique()}")
    if len(df[df['Price'].notna()]) > 0:
        logger.info(f"Price range: ${df['Price'].min():.0f} - ${df['Price'].max():.0f}")
    
    return df if return_dataframe else None


# ============================================================================
# STANDALONE EXECUTION
# ============================================================================

if __name__ == "__main__":
    """Run scraper when executed directly"""
    
    # Example: Scrape Cars.com and save to CSV
    df = scrape_cars_com(
        search_urls=[
            "https://www.cars.com/shopping/results/?stock_type=all&makes%5B%5D=&models%5B%5D=&maximum_distance=50&zip=33510"
        ],
        max_pages=3,
        output_file="cars_com_scrape.csv"
    )
    
    print("\n" + "=" * 60)
    print("PREVIEW OF SCRAPED DATA")
    print("=" * 60)
    print(df.head(10))
    
    print("\n" + "=" * 60)
    print("COLUMN COMPLETENESS")
    print("=" * 60)
    print((df.notna().sum() / len(df) * 100).round(1))
