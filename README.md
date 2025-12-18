# GS_LinkedIn_client

A robust, stealth-oriented LinkedIn Company Scraper using a "Google First" strategy to bypass authentication walls.

## Overview

This tool extracts:

- Company Name
- Website URL
- Industry, Size, Headquarters
- **Employee Names & Headlines**

### Key Technologies

1. **Selenium WebDriver (Headless Chrome)**: For browser automation and rendering dynamic JS content.
2. **Google Custom Search JSON API**: To find accurate LinkedIn Company Pages without direct scraping.
3. **BeautifulSoup4**: For high-speed HTML parsing once the DOM is captured.
4. **Stealth Logic**:
    - **Indirect Navigation**: Never visits LinkedIn directly. Always navigates via Google Referrer.
    - **Browser Fallback**: If the API misses a target, the scraper auto-launches a browser to find the link via Google Search.
    - **Smart Selectors**: Targets hidden employee lists using robust DOM traversal strategies.

---

## Setup & Installation

### 1. Prerequisites

* Python 3.10+
- Google Chrome (latest version)

### 2. Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. API Key Configuration

You need two keys from Google Cloud Platform:

1. **API Key**: To access the Custom Search JSON API.
2. **Search Engine ID (CX)**: To route queries to a search engine configured for the web.

**How to get them:**

1. Go to **[Google Cloud Console](https://console.cloud.google.com/)**.
2. Create a project and enable the **Custom Search API**.
3. Create an API Key in **Credentials**.
4. Go to **[Programmable Search Engine](https://programmablesearchengine.google.com/)**.
5. Create a search engine (Search the entire web).
6. Get your **Search Engine ID (CX)** from the overview page.

### 4. Environment Variables

Create a file named `.env` in the root directory:

```bash
touch .env
```

Add your credentials (you can rotate multiple keys):

```ini
# Primary Key
SEARCH_KEY_1=your_google_api_key_here
SEARCH_CX_1=your_search_engine_id_here

# Backup Keys (Optional)
SEARCH_KEY_2=...
SEARCH_CX_2=...
```

---

## Usage

### 1. Prepare Target List

Create a file named `targets.txt` with one domain per line:

```text
kitemedia.com
twotalldigitalmarketing.com
emmadvertising.com
```

### 2. Run the Scraper

```bash
python main.py targets.txt
```

### 3. Output

Results are saved as individual JSON files in the project root:
- `kitemedia_com_linkedin_data.json`
- `twotalldigitalmarketing_com_linkedin_data.json`

---

## Sample Results

### Example 1: Standard Extraction

**Target**: `kitemedia.com`
**Method**: API Search -> Indirect Navigation -> Selector Extraction.
**Result**:

```json
{
  "name": "Kite Media",
  "website": "https://www.kitemedia.com",
  "employees": [
    { "name": "Garrett Kite", "url": "..." },
    { "name": "Samantha Scholle", "url": "..." }
  ]
}
```

### Example 2: Browser Fallback ("Invisible" Targets)

**Target**: `twotalldigitalmarketing.com`
**Challenge**: Domain not indexed by Google API.
**Solution**: Scraper auto-triggered **Browser Search**, found the LinkedIn page, and extracted data.
**Result**:

```json
{
  "name": "Two Tall Digital Marketing",
  "employees": [
    { "name": "Christopher Jaquess", "url": "..." }
  ]
}
```

---

## License

MIT
