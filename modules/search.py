import requests
import logging
import urllib.parse
from .credentials import get_search_pool

logger = logging.getLogger(__name__)

def search_linkedin_urls(query_term: str, limit=10, is_domain=True) -> list:
    """
    Search for LinkedIn company URLs.
    If is_domain is True, query is '{query_term} site:linkedin.com/company'
    Else, query is '{query_term} linkedin'
    """
    suffix = " linkedin" if "linkedin" not in query_term.lower() else ""
    query = f"{query_term}{suffix}"
    encoded_query = urllib.parse.quote(query)
    
    results = []
    pool = get_search_pool()
    
    for creds in pool:
        api_key = creds["key"]
        cx = creds["cx"]
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                "key": api_key,
                "cx": cx,
                "q": query,
                "num": min(limit, 10) # API max is 10 per request, we might need 2 calls if limit > 10
            }
            
            all_results = []
            
            logger.info(f"Searching: {query} (Key: ...{api_key[-4:]})")
            # First 10
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                items = resp.json().get("items", [])
                for item in items:
                    link = item.get("link", "")
                    title = item.get("title", "") # Log title for debugging
                    if any(x in link for x in ["linkedin.com/company", "linkedin.com/posts", "linkedin.com/in/"]):
                        logger.debug(f"Found LinkedIn link: {link} (Title: {title})")
                        all_results.append(link)
                
                # Get next 10 if needed
                if limit > 10 and len(all_results) < limit:
                    params["start"] = 11
                    resp2 = requests.get(url, params=params, timeout=10)
                    if resp2.status_code == 200:
                        items2 = resp2.json().get("items", [])
                        for item in items2:
                            link = item.get("link", "")
                            title = item.get("title", "") # Log title for debugging
                            if any(x in link for x in ["linkedin.com/company", "linkedin.com/posts", "linkedin.com/in/"]):
                                if link not in all_results:
                                    logger.debug(f"Found additional LinkedIn link: {link} (Title: {title})")
                                    all_results.append(link)
                
                if all_results:
                    return all_results[:limit] # Return up to the specified limit
            elif resp.status_code in [403, 429]:
                logger.warning(f"Quota Exceeded/Rate Limit (Key ending {api_key[-4:]}). Rotating...")
                continue # Try next key
            else:
                logger.warning(f"Search API Error {resp.status_code} for key {api_key[-4:]}: {resp.text}")
                continue # Try next key
                
        except Exception as e:
            logger.error(f"Search Exception: {e}")
            continue
            
    return results[:limit]

def search_people(brand: str, limit=5) -> list:
    """Search for personal profiles at a specific brand."""
    # Try brand as is, and with quotes if it has spaces
    queries = [f'site:linkedin.com/in "at {brand}"']
    if " " in brand:
        queries.append(f'site:linkedin.com/in {brand} linkedin')
    
    unique_links = []
    pool = get_search_pool()
    for query in queries:
        for creds in pool:
            api_key, cx = creds["key"], creds["cx"]
            try:
                url = "https://www.googleapis.com/customsearch/v1"
                params = {"key": api_key, "cx": cx, "q": query, "num": limit}
                logger.info(f"Searching People: {query}")
                resp = requests.get(url, params=params, timeout=10)
                if resp.status_code == 200:
                    links = [item.get("link") for item in resp.json().get("items", []) if "linkedin.com/in/" in item.get("link", "")]
                    for l in links:
                        if l not in unique_links: unique_links.append(l)
                    if len(unique_links) >= limit: return unique_links[:limit]
                    break # Try next query or next key? Break pool loop to try next query if we got some results
                elif resp.status_code in [403, 429]: continue
            except: continue
    return unique_links[:limit]
