import logging
import json
import re
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from .scraper import LinkedInScraper
from . import search

logger = logging.getLogger(__name__)

def extract_domain(url: str) -> str:
    """Extract clean domain from URL: 'https://www.domain.com/page' -> 'domain.com'"""
    if not url: 
        return ""
    if not url.startswith("http"): 
        url = "http://" + url
    try:
        netloc = urlparse(url).netloc.lower()
        return netloc.replace("www.", "")
    except:
        return ""

def extract_page_title(url: str) -> str:
    """Extract brand name from page title"""
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, 'html.parser')
            title_text = soup.title.string if soup.title else ""
            if title_text:
                # Take first part before separator
                title = re.split(r'\||-|–', title_text)[0].strip()
                # Filter out generic titles
                generic = ["home", "index", "default", "welcome", "page not found", "error", "error 404", "loading..."]
                if title.lower() not in generic:
                    return title
    except:
        pass
    return ""

def process_target(target_url: str):
    """
    Main matching flow - simplified to 2 search attempts:
    1. Primary: domain + "linkedin" 
    2. Fallback: page title + "linkedin"
    """
    domain = extract_domain(target_url)
    
    # Skip if already processed
    safe_name = domain.replace(".", "_") if domain else "search_result"
    filename = f"{safe_name}_linkedin_data.json"
    import os
    if os.path.exists(filename):
        logger.info(f"✅ Skipping {target_url} - Result file already exists: {filename}")
        return

    logger.info(f"🎯 Processing: {domain}")
    
    # Extract page title for fallback
    page_title = extract_page_title(target_url)
    if page_title:
        logger.info(f"   Page Title: {page_title}")
    
    scraper = LinkedInScraper()
    
    # PRIMARY: Domain search
    logger.info(f"🔍 Primary Search: '{domain} linkedin'")
    candidates = search.search_linkedin_urls(f"{domain} linkedin", limit=10)
    
    # If API returned no candidates OR no company pages, try browser fallback
    company_candidates = [c for c in candidates if "/company/" in c]
    
    if not candidates or not company_candidates:
        logger.warning(f"⚠️ API returned no company results for '{domain} linkedin'. Trying Browser Fallback...")
        fallback_url = scraper.find_linkedin_url_via_browser(f"{domain} linkedin")
        if fallback_url:
            candidates = [fallback_url]
    
    for i, linkedin_url in enumerate(candidates):
        logger.info(f"   Checking candidate {i+1}/{len(candidates)}: {linkedin_url}")
        
        # Only process company pages
        if "/company/" not in linkedin_url:
            logger.info(f"   -> Skipping non-company URL")
            continue
        
        # Scrape the company page
        data = scraper.scrape_company_page(linkedin_url, search_domain=domain)
        
        # Match by website domain
        extracted_website = (data.get("website") or "").split()[0] if data.get("website") else ""
        extracted_domain = extract_domain(extracted_website)
        
        logger.info(f"   -> Target: {domain} | Extracted: {extracted_domain}")
        
        if domain and extracted_domain and domain == extracted_domain:
            logger.info(f"✅ MATCH FOUND! {linkedin_url}")
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            return
    

    
    # FALLBACK #1: Page title search (only if still no candidates)
    if not candidates and page_title:
        logger.info(f"🔍 Fallback Search: '{page_title} linkedin'")
        candidates = search.search_linkedin_urls(f"{page_title} linkedin", limit=10)
        
        # Browser fallback for title search too
        if not candidates:
             logger.warning(f"⚠️ API returned no results for '{page_title} linkedin'. Trying Browser Fallback...")
             fallback_url = scraper.find_linkedin_url_via_browser(f"{page_title} linkedin")
             if fallback_url:
                 candidates = [fallback_url]
    
    if not candidates:
        logger.warning(f"❌ No matching LinkedIn page found for {target_url} (API & Browser failed)")
        return
