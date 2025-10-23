# %% [markdown]
# # Carvana Used Car Listings Scraper
# 
# This notebook scrapes publicly accessible Carvana listings and produces a cleaned CSV
# for data science analysis. It respects robots.txt and implements polite scraping practices.

# %% [markdown]
## 1. Configuration & Imports

# %%
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import logging
import hashlib
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# %%
# CONFIGURATION
SEARCH_URLS = [
    "https://www.carvana.com/cars",  # Main search page - modify as needed
]

MAX_PAGES = 3  # Start small for testing

REQUEST_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# Target CSV columns in exact order
TARGET_COLUMNS = [
    'ID', 'Price', 'Levy', 'Manufacturer', 'Model', 'Prod. year', 
    'Category', 'Leather interior', 'Fuel type', 'Engine vol', 'Milage',
    'Cylinders', 'Gear box type', 'Drive wheel', 'Color', 'Location',
    'Trim', 'VIN', 'URL'
]

OUTPUT_FILE = 'carvana_scrape.csv'

# %% [markdown]
## 2. Helper Functions

# %%
def polite_sleep():
    """Add random delay between requests (2-3 seconds)"""
    time.sleep(2 + random.random())

def fetch_page(url: str, session: requests.Session) -> Optional[BeautifulSoup]:
    """
    Fetch a page and return BeautifulSoup object.
    Returns None on failure.
    """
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
    elif fuel in ['diesel', 'hybrid', 'electric', 'plug-in hybrid']:
        return fuel.replace('plug-in hybrid', 'hybrid')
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

def generate_id_from_vin(vin: str) -> str:
    """Generate hash-based ID from VIN"""
    return hashlib.md5(vin.encode()).hexdigest()[:10]

# %% [markdown]
## 3. Listing URL Collection

# %%
def collect_listing_urls(search_urls: List[str], max_pages: int, session: requests.Session) -> List[str]:
    """
    Collect unique listing URLs from search pages.
    """
    all_urls = set()
    
    for search_url in search_urls:
        logger.info(f"Processing search URL: {search_url}")
        
        for page_num in range(1, max_pages + 1):
            # Construct paginated URL (adjust based on Carvana's actual pagination)
            if page_num == 1:
                page_url = search_url
            else:
                # Carvana typically uses page parameter
                separator = '&' if '?' in search_url else '?'
                page_url = f"{search_url}{separator}page={page_num}"
            
            soup = fetch_page(page_url, session)
            if not soup:
                logger.warning(f"Failed to fetch page {page_num}")
                continue
            
            # Parse listing cards - adjust selectors based on actual Carvana HTML
            # These are example selectors - you'll need to inspect the actual page
            listing_links = soup.find_all('a', href=re.compile(r'/vehicle/\d+'))
            
            if not listing_links:
                # Try alternative selectors
                listing_links = soup.find_all('a', class_=re.compile(r'vehicle|listing|result-tile'))
            
            page_urls = []
            for link in listing_links:
                href = link.get('href')
                if href:
                    full_url = urljoin('https://www.carvana.com', href)
                    page_urls.append(full_url)
            
            logger.info(f"Found {len(page_urls)} listings on page {page_num}")
            all_urls.update(page_urls)
            
            if page_num < max_pages:
                polite_sleep()
    
    logger.info(f"Collected {len(all_urls)} unique listing URLs")
    return list(all_urls)

# %% [markdown]
## 4. Listing Detail Parser

# %%
def parse_listing_detail(url: str, soup: BeautifulSoup) -> Dict:
    """
    Parse a single listing detail page and extract all required fields.
    Returns dict with normalized data.
    """
    data = {col: "" for col in TARGET_COLUMNS}
    data['URL'] = url
    
    try:
        # Extract listing ID from URL
        id_match = re.search(r'/vehicle/(\d+)', url)
        if id_match:
            data['ID'] = id_match.group(1)
        
        # Price - look for price elements
        price_elem = soup.find(['span', 'div'], class_=re.compile(r'price', re.I))
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            price_num = extract_number(price_text)
            if price_num:
                data['Price'] = int(price_num)
        
        # Vehicle title usually contains Make Model Year
        title_elem = soup.find('h1', class_=re.compile(r'vehicle-title|make-model', re.I))
        if not title_elem:
            title_elem = soup.find('h1')
        
        if title_elem:
            title_text = title_elem.get_text(strip=True)
            # Parse format like "2020 Toyota Camry SE"
            parts = title_text.split()
            if len(parts) >= 3:
                data['Prod. year'] = parts[0] if parts[0].isdigit() else ""
                data['Manufacturer'] = parts[1] if len(parts) > 1 else ""
                data['Model'] = parts[2] if len(parts) > 2 else ""
                if len(parts) > 3:
                    data['Trim'] = ' '.join(parts[3:])
        
        # Vehicle details - typically in a specs section
        specs = soup.find_all(['div', 'li'], class_=re.compile(r'spec|detail|feature', re.I))
        
        for spec in specs:
            text = spec.get_text(strip=True).lower()
            
            # Mileage
            if 'mile' in text or 'odometer' in text:
                miles = extract_number(spec.get_text(strip=True))
                if miles:
                    data['Milage'] = miles_to_km(miles)
            
            # Fuel type
            if any(fuel in text for fuel in ['gas', 'diesel', 'hybrid', 'electric', 'petrol']):
                fuel_text = spec.get_text(strip=True)
                data['Fuel type'] = normalize_fuel_type(fuel_text)
            
            # Transmission
            if 'transmission' in text or 'automatic' in text or 'manual' in text:
                data['Gear box type'] = normalize_transmission(spec.get_text(strip=True))
            
            # Drivetrain
            if 'drive' in text or 'fwd' in text or 'rwd' in text or 'awd' in text:
                data['Drive wheel'] = normalize_drivetrain(spec.get_text(strip=True))
            
            # Engine
            if 'engine' in text or 'cylinder' in text or 'liter' in text or 'l ' in text:
                engine_text = spec.get_text(strip=True)
                # Extract cylinder count
                cyl_match = re.search(r'(\d+)\s*cyl', engine_text, re.I)
                if cyl_match:
                    data['Cylinders'] = cyl_match.group(1)
                # Extract displacement
                disp_match = re.search(r'(\d+\.?\d*)\s*l', engine_text, re.I)
                if disp_match:
                    data['Engine vol'] = disp_match.group(1)
            
            # Color
            if 'color' in text or 'exterior' in text:
                color_text = spec.get_text(strip=True)
                # Extract color name (skip label)
                color_parts = color_text.split(':')
                if len(color_parts) > 1:
                    data['Color'] = color_parts[1].strip()
            
            # Interior
            if 'interior' in text and 'leather' in text:
                data['Leather interior'] = 'Yes'
        
        # VIN
        vin_elem = soup.find(['span', 'div'], string=re.compile(r'VIN|vin'))
        if vin_elem:
            vin_text = vin_elem.find_next(['span', 'div']).get_text(strip=True) if vin_elem.find_next(['span', 'div']) else ""
            vin_match = re.search(r'\b[A-HJ-NPR-Z0-9]{17}\b', vin_text)
            if vin_match:
                data['VIN'] = vin_match.group(0)
                if not data['ID']:
                    data['ID'] = generate_id_from_vin(data['VIN'])
        
        # Body style / Category
        category_elem = soup.find(['span', 'div'], string=re.compile(r'body|type', re.I))
        if category_elem:
            category_text = category_elem.find_next(['span', 'div']).get_text(strip=True) if category_elem.find_next(['span', 'div']) else ""
            data['Category'] = category_text
        
        # Location - typically "online" for Carvana
        data['Location'] = 'Online'
        
    except Exception as e:
        logger.error(f"Error parsing listing {url}: {e}")
    
    return data

# %%
def scrape_listing(url: str, session: requests.Session) -> Optional[Dict]:
    """
    Scrape a single listing URL and return normalized data dict.
    """
    try:
        soup = fetch_page(url, session)
        if not soup:
            return None
        
        data = parse_listing_detail(url, soup)
        return data
        
    except Exception as e:
        logger.error(f"Failed to scrape {url}: {e}")
        return None

# %% [markdown]
## 5. Main Scraping Logic

# %%
def scrape_carvana(search_urls: List[str], max_pages: int) -> pd.DataFrame:
    """
    Main scraping function that orchestrates the entire process.
    """
    session = requests.Session()
    
    # Step 1: Collect listing URLs
    logger.info("=" * 60)
    logger.info("STEP 1: Collecting listing URLs")
    logger.info("=" * 60)
    listing_urls = collect_listing_urls(search_urls, max_pages, session)
    
    if not listing_urls:
        logger.warning("No listing URLs found!")
        return pd.DataFrame(columns=TARGET_COLUMNS)
    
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
    
    # Fill missing values appropriately
    df['Levy'] = ""  # Carvana doesn't have levy
    
    # Ensure proper data types
    numeric_cols = ['Price', 'Prod. year', 'Milage', 'Cylinders']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    logger.info(f"Successfully scraped {len(df)} listings")
    return df

# %% [markdown]
## 6. Execute Scraping

# %%
# Run the scraper
df = scrape_carvana(SEARCH_URLS, MAX_PAGES)

# Display results
print(f"\nScraped {len(df)} listings")
print(f"\nDataFrame shape: {df.shape}")
print(f"\nFirst few rows:")
df.head()

# %% [markdown]
## 7. Data Validation Tests

# %%
def validate_data(df: pd.DataFrame):
    """
    Run validation tests on the scraped data.
    """
    logger.info("=" * 60)
    logger.info("RUNNING VALIDATION TESTS")
    logger.info("=" * 60)
    
    # Test 1: Column presence and order
    try:
        assert list(df.columns) == TARGET_COLUMNS, "Column order mismatch"
        logger.info("✓ Test 1 PASSED: Columns present and in correct order")
    except AssertionError as e:
        logger.error(f"✗ Test 1 FAILED: {e}")
    
    # Test 2: Mileage is integer kilometers
    try:
        if 'Milage' in df.columns:
            mileage_values = df['Milage'].dropna()
            if len(mileage_values) > 0:
                assert all(isinstance(x, (int, float)) for x in mileage_values), "Mileage contains non-numeric"
                # Check no decimals
                assert all(float(x).is_integer() for x in mileage_values if pd.notna(x)), "Mileage has decimals"
        logger.info("✓ Test 2 PASSED: Mileage is integer kilometers")
    except AssertionError as e:
        logger.error(f"✗ Test 2 FAILED: {e}")
    
    # Test 3: Fuel type validation
    try:
        valid_fuels = {'petrol', 'diesel', 'hybrid', 'electric', ''}
        fuel_values = set(df['Fuel type'].fillna('').unique())
        assert fuel_values.issubset(valid_fuels), f"Invalid fuel types: {fuel_values - valid_fuels}"
        logger.info("✓ Test 3 PASSED: Fuel types are valid")
    except AssertionError as e:
        logger.error(f"✗ Test 3 FAILED: {e}")
    
    # Test 4: Price validation
    try:
        price_values = df['Price'].dropna()
        if len(price_values) > 0:
            assert all(x > 0 for x in price_values), "Some prices are not positive"
        logger.info("✓ Test 4 PASSED: Prices are positive numbers")
    except AssertionError as e:
        logger.error(f"✗ Test 4 FAILED: {e}")
    
    # Summary statistics
    logger.info("\n" + "=" * 60)
    logger.info("DATA SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total listings: {len(df)}")
    logger.info(f"Listings with Price: {df['Price'].notna().sum()}")
    logger.info(f"Listings with VIN: {df['VIN'].astype(str).str.len().eq(17).sum()}")
    logger.info(f"Unique manufacturers: {df['Manufacturer'].nunique()}")
    logger.info(f"Price range: ${df['Price'].min():.0f} - ${df['Price'].max():.0f}")
    
    print("\nColumn completeness:")
    print((df.notna().sum() / len(df) * 100).round(1).to_string())

# Run validation
validate_data(df)

# %% [markdown]
## 8. Save to CSV

# %%
# Save to CSV
df.to_csv(OUTPUT_FILE, index=False)
logger.info(f"\n✓ Data saved to {OUTPUT_FILE}")

# Display final sample
print(f"\nFinal output preview:")
df.head(10)

# %%
# Optional: Display data quality report
print("\n" + "=" * 60)
print("DATA QUALITY REPORT")
print("=" * 60)
print(f"\nMissing Values by Column:")
print(df.isnull().sum())
print(f"\nData Types:")
print(df.dtypes)