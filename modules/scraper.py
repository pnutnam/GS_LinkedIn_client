import logging
import time
import random
import re
import json
import hashlib
import os
from typing import Dict
from urllib.parse import urlparse, parse_qs
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from .driver_utils import get_driver

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

class LinkedInScraper:
    def _get_driver(self):
        return get_driver()

    def scrape_company_page(self, url: str, search_domain=None, driver=None) -> Dict[str, str]:
        logger.info(f"Scraping LinkedIn page: {url}")
        data = self._init_company_data(url)

        if driver:
            try:
                self._scrape_logic(driver, url, data)
                return data
            except Exception as e:
                logger.error(f"External Driver Scrape Error: {e}")
                return data

        max_retries = 3
        attempt = 0
        while attempt < max_retries:
            internal_driver = None
            try:
                internal_driver = self._get_driver()
                
                # CACHE CHECK
                cache_dir = os.path.join(os.getcwd(), ".cache_html")
                os.makedirs(cache_dir, exist_ok=True)
                cache_key = hashlib.md5(url.encode()).hexdigest()
                cache_file = os.path.join(cache_dir, f"{cache_key}.html")
                
                loaded_from_cache = False
                if os.path.exists(cache_file) and (time.time() - os.path.getmtime(cache_file) < 3600):
                     logger.info(f"   -> Loading from cache: {cache_file}")
                     internal_driver.get(f"file://{cache_file}")
                     loaded_from_cache = True
                
                if loaded_from_cache:
                     self._scrape_logic(internal_driver, url, data)
                     break

                # Indirect Navigation (User's suggested flow)
                is_indirect_success = self._indirect_get(internal_driver, url, search_domain)
                logger.info(f"   -> Indirect Get Success: {is_indirect_success}")
                if is_indirect_success:
                     time.sleep(4)
                     curr_url = internal_driver.current_url
                     logger.info(f"   -> Current URL: {curr_url}")
                     
                     if "linkedin.com/authwall" not in curr_url:
                          with open(cache_file, "w") as f: f.write(internal_driver.page_source)
                          logger.info(f"   -> Saved cache to {cache_file}")
                     else:
                          logger.warning("   -> Authwall detected in URL, not caching.")
                          
                     self._scrape_logic(internal_driver, url, data)
                     break
                
                # Direct fallback
                internal_driver.get(url)
                time.sleep(4)
                if "linkedin.com/authwall" not in internal_driver.current_url:
                    self._scrape_logic(internal_driver, url, data)
                    break
                
                attempt += 1
                if internal_driver: internal_driver.quit()
                time.sleep(attempt * 10)
            except Exception as e:
                logger.error(f"Attempt {attempt+1} failed: {e}")
                attempt += 1
                if internal_driver: internal_driver.quit()
            finally:
                if internal_driver: internal_driver.quit()
        return data

    def scrape_personal_profile(self, url: str, driver=None) -> Dict[str, str]:
        logger.info(f"Scraping LinkedIn Profile: {url}")
        data = {
            "name": None,
            "headline": None,
            "about": None,
            "url": url,
            "company_links": [],
            "similar_profiles": []
        }

        if driver:
            try:
                if "linkedin.com" not in driver.current_url:
                    driver.get(url)
                    time.sleep(3)
                self._profile_logic(driver, url, data)
                return data
            except Exception as e:
                logger.error(f"External Driver Profile Error: {e}")
                return data

        max_retries = 3
        attempt = 0
        while attempt < max_retries:
            internal_driver = None
            try:
                internal_driver = self._get_driver()
                internal_driver.get("https://www.google.com")
                time.sleep(1)
                internal_driver.get(url)
                time.sleep(4)
                
                if "linkedin.com/authwall" in internal_driver.current_url:
                    attempt += 1
                    internal_driver.quit()
                    time.sleep(attempt * 5)
                    continue

                self._profile_logic(internal_driver, url, data)
                break
            except Exception as e:
                logger.error(f"Profile Scrape Error: {e}")
                attempt += 1
                if internal_driver: internal_driver.quit()
            finally:
                if internal_driver: internal_driver.quit()
        return data

    def _init_company_data(self, url):
        return {
            "employee_count": None,
            "follower_count": None,
            "about": None,
            "location": None,
            "url": url,
            "industry": None,
            "type": None,
            "specialties": None,
            "website": None,
            "company_size": None,
            "headquarters": None,
            "founded": None,
            "locations": [],
            "employees": [],
            "similar_pages": []
        }

    def _scrape_logic(self, driver, url, data):
        # Human-like Scroll and Interaction
        self._human_scroll(driver)
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        # DEBUG: Check for user-specified Employee Section
        if "Employees at Kite Media" in driver.page_source:
             logger.info("   -> DEBUG: FOUND 'Employees at Kite Media' text in source!")
        else:
             logger.info("   -> DEBUG: 'Employees at Kite Media' NOT found in source.")
        
        # DEBUG: List all H2s
        h2s = soup.find_all('h2')
        titles = [h.get_text(strip=True) for h in h2s]
        logger.info(f"   -> DEBUG: H2 Tags found: {titles}")
        
        # Name
        name_tag = soup.find('h1')
        if name_tag: data["name"] = name_tag.get_text(strip=True)

        # self._dismiss_modal(driver)
        
        # Helper for DT/DD pairs
        def get_detail(label_pattern):
            all_dts = soup.find_all('dt')
            for dt in all_dts:
                dt_text = dt.get_text(strip=True)
                if re.search(label_pattern, dt_text, re.IGNORECASE):
                    dd = dt.find_next_sibling('dd')
                    if dd:
                        if 'Website' in label_pattern:
                            link = dd.find('a', href=True)
                            if link: return link.get_text(strip=True)
                        return dd.get_text(strip=True)
            return None

        data["website"] = get_detail(r"Website")
        data["industry"] = get_detail(r"Industry")
        data["type"] = get_detail(r"Type")
        data["company_size"] = get_detail(r"Company size")
        data["founded"] = get_detail(r"Founded")
        data["specialties"] = get_detail(r"Specialties")
        data["headquarters"] = get_detail(r"Headquarters")

        # Fallback Website
        if not data["website"]:
            site_link = soup.find('a', href=True, attrs={'aria-label': re.compile(r'Visit company website|External link', re.IGNORECASE)})
            if not site_link:
                site_link = soup.find('a', href=True, string=re.compile(r'Visit website|Company Website', re.IGNORECASE))
            if site_link:
                data["website"] = site_link.get('href')
            else:
                all_links = soup.find_all('a', href=True)
                for l in all_links:
                    href = l['href'].split('?')[0]
                    if "linkedin.com" not in href and (href.startswith("http") or "www." in href):
                         data["website"] = href
                         break
        
        # Clean redirects
        if data["website"] and "linkedin.com/redir/redirect" in data["website"]:
             qs = parse_qs(urlparse(data["website"]).query)
             if 'url' in qs: data["website"] = qs['url'][0]

        # Employees, About, etc.
        emp_text = soup.find(string=re.compile(r"[\d,]+\+?\s+employees", re.IGNORECASE))
        if emp_text: data["employee_count"] = emp_text.strip()
        
        about_sec = soup.find('h2', string=re.compile(r"About", re.IGNORECASE))
        if about_sec:
             p = about_sec.find_parent()
             if p: data["about"] = p.get_text(separator="\n", strip=True).replace("About", "").strip()

        # Employees - Find individual profile links and their headlines
        self._extract_employees(soup, data)
        
        # RETRY: If no employees found, it might be an auth wall. Try dismissing and scraping again.
        if not data["employees"]:
            logger.info("   -> No employees found. Checking for Auth Wall/Modal...")
            self._dismiss_modal(driver)
            # Re-parse soup after interaction
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            self._extract_employees(soup, data)

        # Similar pages
        sim_items = soup.find_all('li', class_=re.compile(r"similar-pages|people-also-viewed", re.IGNORECASE))
        if not sim_items:
             sim_sec = soup.find('h2', string=re.compile(r"Similar pages|People also viewed", re.IGNORECASE))
             if sim_sec:
                 p = sim_sec.find_parent()
                 if p: sim_items = p.find_all('li')
        
        for item in sim_items:
            link = item.find('a', href=True)
            if link:
                url = link['href']
                if not url.startswith("http"): url = "https://www.linkedin.com" + url.split('?')[0]
                text_parts = [p.strip() for p in item.get_text(separator='|').split('|') if p.strip()]
                if text_parts:
                    data["similar_pages"].append({
                        "name": text_parts[0],
                        "url": url,
                        "industry": text_parts[1] if len(text_parts) > 1 else None
                    })

    def _extract_employees(self, soup, data):
        seen_profile_urls = set(e['url'] for e in data["employees"])
        containers = []
        
        # Strategy 1: "Employees at X" Section (User-verified structure)
        # Find H2 with "Employees at"
        emp_h2 = soup.find('h2', string=re.compile(r"Employees at", re.IGNORECASE))
        if emp_h2:
             # Navigate to content -> ul -> li
             # H2 is usually followed by a div with class core-section-container__content
             section_content = emp_h2.find_next_sibling('div')
             if section_content:
                  ul = section_content.find('ul')
                  if ul: 
                       # Found the specific list!
                       found_items = ul.find_all('li')
                       if found_items:
                            logger.info(f"   -> Found {len(found_items)} items in 'Employees at' section")
                            containers.extend(found_items)

        # Strategy 2: Generic Cards (base-card) if section not found or yielded nothing
        if not containers:
             containers = soup.find_all('li', class_=re.compile(r"item|profile|member"))
        
        # Strategy 3: Links with base-card class (Common in new layout)
        if not containers:
             links = soup.find_all('a', class_=re.compile(r"base-card"))
             containers = [l.find_parent('li') or l for l in links]

        # Strategy 4: Fallback generic link search
        if not containers:
             links = soup.find_all('a', href=re.compile(r"/in/"))
             containers = [l.find_parent(['li', 'div']) for l in links if l.find_parent(['li', 'div'])]

        for container in containers:
             if not container: continue
             
             # Locate Link
             link = container.find('a', href=re.compile(r"/in/"))
             # If container itself is the link (Strategy 3)
             if container.name == 'a' and 'href' in container.attrs and '/in/' in container['href']:
                  link = container

             if not link: continue
             
             url = link['href'].split('?')[0]
             if url in seen_profile_urls: continue
             
             # Extract Name
             name = None
             # Check for H3 title (common in base-cards)
             h3 = container.find('h3')
             if h3:
                  name = h3.get_text(strip=True)
             
             if not name:
                  # Try img alt text which often contains "Click here to view Name's profile"
                  img = container.find('img', alt=True)
                  if img and "view" in img['alt'] and "profile" in img['alt']:
                       parts = img['alt'].split('view ')
                       if len(parts) > 1:
                            name = parts[1].split('’s')[0].split("'s")[0]

             if not name:
                  # Text of the link
                  name = link.get_text(strip=True)
             
             if not name or "LinkedIn" in name or name == "Sign Up" or len(name) < 3: continue
             
             # Extract Headline
             headline = None
             # Look for subline classes
             sub = container.find(class_=re.compile(r"headline|subline|subtitle|secondary-text"))
             if sub: headline = sub.get_text(strip=True)
             
             data["employees"].append({
                "name": name,
                "url": url,
                "headline": headline
             })
             seen_profile_urls.add(url)

     # def _dismiss_modal(self, driver):
    #     """Try to find and click the 'X' or dismiss button on login modals, waiting for lazy load."""
    #     try:
    #         # Common LinkedIn dismiss selectors for public contextual modals
    #         close_selectors = [
    #             "button.contextual-sign-in-modal__dismiss",
    #             "button[aria-label='Dismiss']",
    #             "button.modal__dismiss",
    #             "icon[data-test-id='close-icon']",
    #             "button.artdeco-modal__dismiss",
    #             ".modal__dismiss-btn"
    #         ]
            
    #         # Poll for lazy-loaded modal buttons (User feedback: looking too fast)
    #         # Wait up to 5 seconds
    #         for attempt in range(5):
    #             found = False
    #             for sel in close_selectors:
    #                 try:
    #                     btns = driver.find_elements(By.CSS_SELECTOR, sel)
    #                     for btn in btns:
    #                         if btn.is_displayed():
    #                             logger.info(f"   -> Found visible modal button: {sel}")
    #                             btn.click()
    #                             logger.info(f"   -> Dismissed modal via {sel}")
    #                             time.sleep(1)
    #                             return # Only need to dismiss once
    #                 except: continue
                
    #             # Wait for lazy load
    #             time.sleep(1)
    #     except: pass

    def _indirect_get(self, driver, target_url, search_domain=None):
        """Goes to Google, searches for 'Domain/Name linkedin', and clicks the matching result."""
        try:
            driver.get("https://www.google.com")
            time.sleep(random.uniform(1, 2))
            
            # Construct query: Use search_domain if provided, else slug
            if search_domain:
                query_str = f"{search_domain} linkedin"
            else:
                slug = target_url.split('/company/')[-1].split('?')[0]
                query_str = slug.replace('-', ' ').replace('/', '').strip() + " linkedin"
            
            # Find search box
            search_box = driver.find_element(By.NAME, "q")
            search_box.send_keys(query_str)
            search_box.send_keys(Keys.ENTER)
            
            logger.info(f"   -> Indirect Navigation: Searching Google for '{query_str}'")
            time.sleep(random.uniform(2, 3))
            
            # Find the LinkedIn link in results
            links = driver.find_elements(By.TAG_NAME, "a")
            for l in links:
                href = l.get_attribute("href")
                # Strict filter: Must contain target, NOT be a google search/cache link
                if href and target_url in href:
                    if "google.com" in href or "webcache" in href or "search?" in href:
                        continue
                        
                    logger.info(f"   -> Indirect Navigation: Clicking {href}")
                    try:
                        l.click()
                    except:
                        driver.execute_script("arguments[0].click();", l)
                    return True
            return False
        except Exception as e:
            logger.warning(f"   -> Indirect Navigation failed: {e}")
            return False

    def find_linkedin_url_via_browser(self, query):
        """Fallback: Use Selenium to search Google and return the first LinkedIn Company URL."""
        driver = self._get_driver()
        try:
            logger.info(f"   -> Browser Fallback: Searching Google for '{query}'")
            driver.get("https://www.google.com")
            time.sleep(random.uniform(1, 2))
            
            search_box = driver.find_element(By.NAME, "q")
            search_box.send_keys(query)
            search_box.send_keys(Keys.ENTER)
            
            time.sleep(random.uniform(2, 4))
            
            links = driver.find_elements(By.TAG_NAME, "a")
            for l in links:
                try:
                    href = l.get_attribute("href")
                    if href and "linkedin.com/company/" in href and "google.com" not in href:
                         logger.info(f"   -> Browser Fallback Found: {href}")
                         return href
                except: continue
            
            logger.warning("   -> Browser Fallback: No LinkedIn URL found.")
            return None
        except Exception as e:
            logger.error(f"   -> Browser Fallback Error: {e}")
            return None

    def _profile_logic(self, driver, url, data):
        # Wait for either title or actual content body
        page_title = ""
        for i in range(10):
            page_title = (driver.title or "").strip()
            if page_title and "LinkedIn" in page_title: break
            time.sleep(1)
        
        source = driver.page_source
        if not source or len(source) < 500:
            source = driver.execute_script("return document.documentElement.outerHTML")
            
        logger.info(f"   -> Profile URL: {driver.current_url}")
        logger.info(f"   -> Profile Page Title: '{page_title}'")
        if not page_title:
            logger.info(f"   -> Page Source Snippet: {source[:200].replace('\n', ' ')}")

        soup = BeautifulSoup(source, 'html.parser')
        
        # Name Fallbacks from meta or title
        meta_name = soup.find('meta', property="og:title")
        if meta_name and meta_name.get('content'):
             content = meta_name['content']
             parts = [p.strip() for p in re.split(r' - | \| ', content)]
             if parts:
                 data["name"] = parts[0]
                 if len(parts) > 1:
                     data["headline"] = " - ".join(parts[1:-1])
        
        if not data.get("name") and page_title and " | LinkedIn" in page_title:
             data["name"] = page_title.split(" - ")[0].strip()

        if not data.get("name"):
            name_tag = soup.find('h1') or soup.find('h1', class_=re.compile(r"top-card.*name", re.IGNORECASE))
            if name_tag: data["name"] = name_tag.get_text(strip=True)
            
        # Headline Fallbacks
        if not data.get("headline") and page_title and " - " in page_title:
             parts = page_title.split(" - ")
             if len(parts) > 1:
                 data["headline"] = parts[1].split(" | ")[0].strip()

        if not data.get("headline"):
            meta_desc = soup.find('meta', attrs={'name': 'description'}) or soup.find('meta', property="og:description")
            if meta_desc and meta_desc.get('content'):
                desc = meta_desc['content']
                if "·" in desc:
                    data["headline"] = desc.split("·")[-1].strip()
                elif "at" in desc or "Founder" in desc:
                    data["headline"] = desc
        
        if not data.get("headline"):
            headline_tag = (
                soup.find('div', class_=re.compile(r"top-card.*headline", re.IGNORECASE)) or 
                soup.find('h2', class_=re.compile(r"top-card.*headline", re.IGNORECASE)) or
                soup.find('h2', class_="mt1") or
                soup.find('p', class_="text-body-medium")
            )
            if headline_tag: data["headline"] = headline_tag.get_text(strip=True)
        
        # About
        about_sec = soup.find('h2', string=re.compile(r"About", re.IGNORECASE))
        if about_sec:
            p = about_sec.find_parent()
            if p: data["about"] = p.get_text(separator="\n", strip=True).replace("About", "").strip()
        
        # Company Links
        seen_links = set()
        
        # 1. Top Card Company Link (User's specific request)
        # Selenium-based XPath extraction for maximum precision
        xpath_selectors = [
            '/html/body/main/section[1]/div/section/section[1]/div/div[2]/div[2]/div/div[1]/a'
        ]
        for xpath in xpath_selectors:
            try:
                elements = driver.find_elements(By.XPATH, xpath)
                for el in elements:
                    href = el.get_attribute('href')
                    if href and "/company/" in href:
                        href = href.split('?')[0]
                        if href not in seen_links:
                            data["company_links"].append(href)
                            seen_links.add(href)
                            logger.info(f"   -> Found Company Link via XPath: {href}")
            except: pass

        # 2. Refined CSS based on user's exact HTML/JS selectors
        top_card_selectors = [
            'a[data-test-id="top-card-link"]',
            'a[data-tracking-control-name="public_profile_topcard-current-company"]',
            'div.top-card-layout__entity-info a[href*="/company/"]',
            'div.top-card__experience-item a[href*="/company/"]',
            'div.ml-details-container-padding a[href*="/company/"]'
        ]
        for selector in top_card_selectors:
            links = soup.select(selector)
            for link in links:
                href = link.get('href', '').split('?')[0]
                if not href.startswith("http"): href = "https://www.linkedin.com" + href
                if href not in seen_links:
                    data["company_links"].append(href)
                    seen_links.add(href)
                    logger.info(f"   -> Found Top-Card Company Link: {href}")

        # 2. Direct href search in whole page
        exp_links = soup.find_all('a', href=re.compile(r"/company/"))
        for link in exp_links:
            clink = link['href'].split('?')[0]
            if not clink.startswith("http"): clink = "https://www.linkedin.com" + clink
            if clink not in seen_links:
                 data["company_links"].append(clink)
                 seen_links.add(clink)
        
        # 3. Search by data-control-name or other public view attributes
        pub_exp_links = soup.select("a.experience-item__subtitle-link, a.experience-item__title-link, a[data-tracking-control-name*='topcard']")
        for link in pub_exp_links:
            href = link.get('href', '').split('?')[0]
            if "/company/" in href:
                if not href.startswith("http"): href = "https://www.linkedin.com" + href
                if href not in seen_links:
                    data["company_links"].append(href)
                    seen_links.add(href)
        
        # 4. Similar Profiles
        sim_sections = soup.find_all('section', class_=re.compile(r"similar-profiles|people-also-viewed", re.I))
        if not sim_sections:
             h2 = soup.find('h2', string=re.compile(r"People also viewed|Other similar profiles", re.I))
             if h2:
                 parent = h2.find_parent('section') or h2.find_parent('div')
                 if parent: sim_sections = [parent]
        
        for section in sim_sections:
            if not section: continue
            items = section.find_all(['li', 'div'], class_=re.compile(r"item|member", re.I))
            for item in items:
                link = item.find('a', href=re.compile(r"/in/"))
                if link:
                    p_url = link['href'].split('?')[0]
                    if not p_url.startswith("http"): p_url = "https://www.linkedin.com" + p_url
                    
                    # Extract text parts: usually [Name, Headline, Location]
                    parts = [pt.strip() for pt in item.get_text(separator='|').split('|') if pt.strip()]
                    if parts:
                        data["similar_profiles"].append({
                            "name": parts[0],
                            "url": p_url,
                            "headline": parts[1] if len(parts) > 1 else None,
                            "location": parts[2] if len(parts) > 2 else None
                        })

    def _human_scroll(self, driver):
        total_height = driver.execute_script("return document.body.scrollHeight")
        current_scroll = 0
        while current_scroll < min(total_height, 2000):
            step = random.randint(100, 600)
            current_scroll += step
            driver.execute_script(f"window.scrollTo(0, {current_scroll});")
            time.sleep(random.uniform(0.3, 0.7))
