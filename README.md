# Georgia Secretary of State & People Search Bulk Data Scraper Bot

A comprehensive web scraping solution for extracting business and personal information from the Georgia Secretary of State website and SearchPeopleFree.com.

## Features

### 1. Georgia Secretary of State Business Scraper
- **Search businesses** by name
- **Extract detailed information** including:
  - Business Name, Control Number, Type, Status
  - NAICS Code and Sub Code
  - Principal Office Address
  - Registered Agent Information
  - Officer Information
- **Cloudflare bypass** using SeleniumBase UC mode
- **Batch processing** with progress tracking
- **Error handling** and retry mechanisms

### 2. SearchPeopleFree.com Registered Agents Scraper
- **Bulk search** registered agents
- **Extract personal information**:
  - Phone numbers (Wireless/LandLine)
  - Addresses (Current/Previous)
  - Relatives and Associates
- **Single visible Chrome session** (one-time CAPTCHA solve)
- **Parallel processing** support (multiple PCs)
- **Individual results** (one JSON line per person)

### 3. GSOS Business Details Scraper
- **Scrape from business links**
- **Complete business profiles**
- **Retry failed entries** automatically
- **NAICS code extraction**

## Installation

```bash
# Install Python 3.11 or higher
# Download from: https://www.python.org/downloads/

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Georgia Secretary of State Business Search

```python
from georgia_biz_scraper import GeorgiaBizScraper

scraper = GeorgiaBizScraper(debug=True)

# Single business search
result = scraper.search_business("280 Griffin LLC")
print(result)

# Batch search
results = scraper.batch_search([
    "Business Name 1",
    "Business Name 2",
    "Business Name 3"
])

# Export to JSON
scraper.export_to_json(results, "output.json")
```

### SearchPeopleFree Registered Agents Scraper

```bash
# Edit bulk_search_registered_agents.py
# Set START_FROM_ROW to your starting point

python bulk_search_registered_agents.py
```

For parallel processing on multiple PCs:
- **PC 1**: START_FROM_ROW = 1
- **PC 2**: START_FROM_ROW = 900
- **PC 3**: START_FROM_ROW = 1800

### GSOS Business Details Scraper

```bash
# Edit scrape_gsos_business_details.py
# Set START_FROM_ROW to resume from specific point

python scrape_gsos_business_details.py

# Retry failed entries
python retry_failed_gsos.py
```

## Output Formats

### Business Search Results (JSON)
```json
{
  "business_name": "ABC Company LLC",
  "control_number": "12345678",
  "business_type": "Domestic Limited Liability Company",
  "registered_agent": "John Doe",
  "address": "123 Main St, Atlanta, GA",
  "status": "Active/Compliance",
  "detail_url": "https://..."
}
```

### Registered Agent Results (JSONL)
Each person gets their own line:
```json
{
  "search_name": "John Doe",
  "person_name": "John Doe",
  "location": "Atlanta, GA",
  "phones": [
    {
      "number": "(404) 123-4567",
      "type": "Wireless",
      "is_current": true
    }
  ],
  "addresses": [
    {
      "address": "123 Main St, Atlanta, GA",
      "is_current": true
    }
  ]
}
```

## Important Notes

- **Cloudflare Protection**: All scrapers use SeleniumBase UC mode to bypass Cloudflare
- **CAPTCHA**: First search requires manual CAPTCHA solve in visible Chrome browser
- **Rate Limiting**: 8-second delay between searches to avoid blocking
- **Resume Support**: Scripts support resuming from any row number
- **Data Quality**: NAICS codes only available for newer businesses

## Project Structure

```
data enrichment/
├── georgia_biz_scraper.py          # Main Georgia SoS business scraper
├── bulk_search_registered_agents.py  # SearchPeopleFree bulk scraper
├── scrape_gsos_business_details.py  # GSOS detail pages scraper
├── retry_failed_gsos.py            # Retry failed GSOS entries
├── requirements.txt                # Python dependencies
├── .gitignore                      # Git ignore rules
├── Leads data/
│   └── tobacco_results_single_match.csv  # Input data (2663 registered agents)
└── README.md                       # This file
```

## Requirements

- Python 3.11+
- Google Chrome browser
- Internet connection
- 8GB RAM recommended

## License

MIT License

## Author

Georgia Secretary of State & People Search Bulk Data Scraper Bot

