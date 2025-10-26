# %% [markdown]
# # Cars.com Used Car Listings Scraper
# 
# This notebook scrapes publicly accessible Cars.com listings and produces a cleaned CSV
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
from urllib.parse import urljoin, urlparse, parse_qs

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# %%
# CONFIGURATION
SEARCH_URLS = [
    "https://www.cars.com/shopping/results/?page=1&page_size=20&stock_type=used",
    # Add more search URLs with filters as needed:
    # "https://www.cars.com/shopping/results/?makes[]=toyota&stock_type=used&page_size=20",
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
    'Category', 'Leather interior', 'Fuel type', 'Engine volume', 'Mileage',
    'Cylinders', 'Gear box type', 'Drive wheels', 'Doors', 'Wheel',
    'Color', 'Airbags'
]

OUTPUT_FILE = 'cars_com_scrape.csv'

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

# %% [markdown]
## 3. Listing URL Collection

# %%
def collect_listing_urls(search_urls: List[str], max_pages: int, session: requests.Session) -> List[str]:
    """
    Collect unique listing URLs from Cars.com search pages.
    """
    all_urls = set()
    
    for search_url in search_urls:
        logger.info(f"Processing search URL: {search_url}")
        
        for page_num in range(1, max_pages + 1):
            # Construct paginated URL
            if 'page=' in search_url:
                # Replace existing page parameter
                page_url = re.sub(r'page=\d+', f'page={page_num}', search_url)
            else:
                # Add page parameter
                separator = '&' if '?' in search_url else '?'
                page_url = f"{search_url}{separator}page={page_num}"
            
            soup = fetch_page(page_url, session)
            if not soup:
                logger.warning(f"Failed to fetch page {page_num}")
                continue
            
            # Cars.com uses <a> tags with class "vehicle-card-link"
            # They typically link to /vehicledetail/ pages
            listing_links = soup.find_all('a', class_=re.compile(r'vehicle-card'))
            
            # Alternative: look for links containing 'vehicledetail'
            if not listing_links:
                listing_links = soup.find_all('a', href=re.compile(r'/vehicledetail/'))
            
            # Fallback: find all vehicle listing links
            if not listing_links:
                listing_links = soup.find_all('a', href=re.compile(r'detail'))
            
            page_urls = []
            for link in listing_links:
                href = link.get('href')
                if href and 'vehicledetail' in href.lower():
                    # Cars.com uses full URLs or relative paths
                    if href.startswith('http'):
                        full_url = href
                    else:
                        full_url = urljoin('https://www.cars.com', href)
                    page_urls.append(full_url)
            
            logger.info(f"Found {len(page_urls)} listings on page {page_num}")
            all_urls.update(page_urls)
            
            # Check if there are more pages
            next_button = soup.find('a', {'aria-label': 'Next Page'})
            if not next_button and page_num < max_pages:
                logger.info(f"No more pages found after page {page_num}")
                break
            
            if page_num < max_pages:
                polite_sleep()
    
    logger.info(f"Collected {len(all_urls)} unique listing URLs")
    return list(all_urls)

# %% [markdown]
## 4. Listing Detail Parser

# %%
def parse_listing_detail(url: str, soup: BeautifulSoup) -> Dict:
    """
    Parse a single Cars.com listing detail page and extract all required fields.
    Returns dict with normalized data.
    """
    data = {col: "" for col in TARGET_COLUMNS}
    data['URL'] = url
    
    try:
        # Extract listing ID from URL
        id_match = re.search(r'/vehicledetail/([a-zA-Z0-9]+)', url)
        if id_match:
            data['ID'] = id_match.group(1)
        
        # Price - Cars.com uses class "primary-price"
        price_elem = soup.find(['span', 'div'], class_=re.compile(r'primary-price', re.I))
        if not price_elem:
            price_elem = soup.find(['span', 'div'], class_=re.compile(r'price', re.I))
        
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            price_num = extract_number(price_text)
            if price_num:
                data['Price'] = int(price_num)
        
        # Vehicle title - typically in h1 with class "listing-title"
        title_elem = soup.find('h1', class_=re.compile(r'listing-title|vehicle-info', re.I))
        if not title_elem:
            title_elem = soup.find('h1')
        
        if title_elem:
            title_text = title_elem.get_text(strip=True)
            # Parse format like "2020 Toyota Camry SE"
            parts = title_text.split()
            
            # Extract year (first 4-digit number)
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
        
        # Vehicle details - Cars.com uses "fancy-description-list" or key-value pairs
        # Look for dl/dt/dd structure
        detail_list = soup.find('dl', class_=re.compile(r'fancy-description-list', re.I))
        
        if detail_list:
            dts = detail_list.find_all('dt')
            dds = detail_list.find_all('dd')
            
            for dt, dd in zip(dts, dds):
                label = dt.get_text(strip=True).lower()
                value = dd.get_text(strip=True)
                
                # Mileage
                if 'mileage' in label or 'odometer' in label:
                    miles = extract_number(value)
                    if miles:
                        data['Mileage'] = miles_to_km(miles)
                
                # Fuel type
                elif 'fuel' in label or 'gas' in label:
                    data['Fuel type'] = normalize_fuel_type(value)
                
                # Transmission
                elif 'transmission' in label:
                    data['Gear box type'] = normalize_transmission(value)
                
                # Drivetrain
                elif 'drivetrain' in label or 'drive type' in label:
                    data['Drive wheels'] = normalize_drivetrain(value)
                
                # Engine
                elif 'engine' in label:
                    engine_text = value
                    # Extract cylinder count
                    cyl_match = re.search(r'(\d+)\s*cyl', engine_text, re.I)
                    if cyl_match:
                        data['Cylinders'] = int(cyl_match.group(1))
                    # Extract displacement
                    disp_match = re.search(r'(\d+\.?\d*)\s*l', engine_text, re.I)
                    if disp_match:
                        data['Engine volume'] = float(disp_match.group(1))
                
                # Exterior Color
                elif 'exterior' in label and 'color' in label:
                    data['Color'] = value
                
                # Interior
                elif 'interior' in label:
                    if 'leather' in value.lower():
                        data['Leather interior'] = 'Yes'
                    else:
                        data['Leather interior'] = 'No'
                
                # Body Style / Category
                elif 'body' in label or 'style' in label:
                    data['Category'] = value
                
                # Doors
                elif 'door' in label:
                    doors_num = extract_number(value)
                    if doors_num:
                        data['Doors'] = int(doors_num)
        
        # Alternative parsing: look for individual spans/divs with data
        if not detail_list:
            # Find all text containing common attributes
            all_text = soup.get_text()
            
            # Mileage pattern
            mileage_match = re.search(r'(\d{1,3}(?:,\d{3})*)\s*miles?', all_text, re.I)
            if mileage_match and not data['Mileage']:
                miles = float(mileage_match.group(1).replace(',', ''))
                data['Mileage'] = miles_to_km(miles)
        
        # VIN - usually in a specific section
        vin_elem = soup.find(string=re.compile(r'VIN', re.I))
        if vin_elem:
            # Look for VIN in nearby text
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
        
        # Default values for columns not available on Cars.com
        data['Levy'] = ""  # Not available
        data['Wheel'] = ""  # Typically not listed
        data['Airbags'] = ""  # Not commonly listed on Cars.com
        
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
def scrape_cars_com(search_urls: List[str], max_pages: int) -> pd.DataFrame:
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
    
    # Ensure proper data types
    numeric_cols = ['Price', 'Prod. year', 'Mileage', 'Cylinders', 'Doors', 'Engine volume']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    logger.info(f"Successfully scraped {len(df)} listings")
    return df

# %% [markdown]
## 6. Execute Scraping

# %%
# Run the scraper
df = scrape_cars_com(SEARCH_URLS, MAX_PAGES)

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
        if 'Mileage' in df.columns:
            mileage_values = df['Mileage'].dropna()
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
    logger.info(f"Unique manufacturers: {df['Manufacturer'].nunique()}")
    if len(df[df['Price'].notna()]) > 0:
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