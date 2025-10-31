"""
Scrape Georgia SOS Business Details from Business Link column
Single visible Chrome session, manual CAPTCHA once, then auto-scraping
"""
import json
import time
import pandas as pd
from bs4 import BeautifulSoup
from seleniumbase import SB
from typing import Dict, Any

INPUT_CSV = 'Leads data/tobacco_results_single_match.csv'
OUTPUT_JSONL = 'gsos_business_details.jsonl'
START_FROM_ROW = 683  # Change this to resume from a specific row

def parse_business_details(html: str, url: str) -> Dict[str, Any]:
    """Parse business information from GSOS HTML"""
    soup = BeautifulSoup(html, 'html.parser')
    business = {
        'url': url,
        'success': False,
        'business_information': {},
        'registered_agent_information': {},
        'officers': []
    }
    
    try:
        # Business Information Section
        # Find the table with business details
        tables = soup.find_all('table', {'cellpadding': '4'})
        
        for table in tables:
            rows = table.find_all('tr')
            
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 4:
                    # Business Name and Control Number
                    if 'Business Name:' in cells[0].get_text():
                        business['business_information']['business_name'] = cells[1].get_text(strip=True)
                    if 'Control Number:' in cells[2].get_text():
                        business['business_information']['control_number'] = cells[3].get_text(strip=True)
                    
                    # Business Type and Status
                    if 'Business Type:' in cells[0].get_text():
                        business['business_information']['business_type'] = cells[1].get_text(strip=True)
                    if 'Business Status:' in cells[2].get_text():
                        business['business_information']['business_status'] = cells[3].get_text(strip=True)
                    
                    # Business Purpose (optional field)
                    if 'Business Purpose:' in cells[0].get_text():
                        business['business_information']['business_purpose'] = cells[1].get_text(strip=True)
                    
                    # NAICS Code (Important!)
                    if 'NAICS Code:' in cells[0].get_text():
                        business['business_information']['naics_code'] = cells[1].get_text(strip=True)
                        # NAICS Sub Code is typically in the next cell
                        naics_sub = cells[3].get_text(strip=True) if len(cells) > 3 else ''
                        if naics_sub:
                            business['business_information']['naics_sub_code'] = naics_sub
                    
                    # Principal Office Address
                    if 'Principal Office Address:' in cells[0].get_text():
                        business['business_information']['principal_office_address'] = cells[1].get_text(strip=True)
                    
                    # Date of Formation
                    if 'Date of Formation / Registration Date:' in cells[2].get_text():
                        business['business_information']['formation_date'] = cells[3].get_text(strip=True)
                    
                    # State of Formation
                    if 'State of Formation:' in cells[0].get_text():
                        business['business_information']['state_of_formation'] = cells[1].get_text(strip=True)
                    
                    # Last Annual Registration Year
                    if 'Last Annual Registration Year:' in cells[2].get_text():
                        business['business_information']['last_annual_registration'] = cells[3].get_text(strip=True)
        
        # Registered Agent Information
        agent_tables = soup.find_all('table', {'cellpadding': '4'})
        for table in agent_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 2:
                    if 'Registered Agent Name:' in cells[0].get_text():
                        business['registered_agent_information']['name'] = cells[1].get_text(strip=True)
                    if 'Physical Address:' in cells[0].get_text():
                        business['registered_agent_information']['physical_address'] = cells[1].get_text(strip=True)
                    if 'County:' in cells[0].get_text():
                        business['registered_agent_information']['county'] = cells[1].get_text(strip=True)
        
        # Officer Information
        officer_table = soup.find('table', {'id': 'grid_principalList'})
        if officer_table:
            officer_rows = officer_table.find_all('tr', {'class': ['bgwhite', 'bgrowalt']})
            for row in officer_rows:
                cells = row.find_all('td')
                if len(cells) >= 3:
                    officer = {
                        'name': cells[0].get_text(strip=True),
                        'title': cells[1].get_text(strip=True),
                        'business_address': cells[2].get_text(strip=True)
                    }
                    business['officers'].append(officer)
        
        # Check if we got any data
        if business['business_information'] or business['registered_agent_information'] or business['officers']:
            business['success'] = True
    
    except Exception as e:
        business['error'] = str(e)
    
    return business

def main():
    """Main scraping function"""
    print("=" * 80)
    print("Georgia SOS Business Details Scraper")
    print("=" * 80)
    
    # Load CSV
    print(f"Loading {INPUT_CSV}...")
    df = pd.read_csv(INPUT_CSV)
    
    total = len(df)
    print(f"Found {total} businesses")
    print(f"Results will be saved to: {OUTPUT_JSONL}")
    
    # Calculate starting position
    start_idx = START_FROM_ROW - 1
    if start_idx < 0:
        start_idx = 0
    if start_idx >= total:
        print(f"⚠ Row {START_FROM_ROW} is beyond total {total} records. Starting from beginning.")
        start_idx = 0
    
    remaining = total - start_idx
    print(f"Starting from row {start_idx + 1} ({remaining} remaining)")
    print(f"\n⚠ First search will require manual CAPTCHA solve!")
    print("The browser will open - solve the CAPTCHA, then the script will continue automatically.")
    print("\nStarting in 5 seconds...")
    time.sleep(5)
    
    success_count = 0
    failed_count = 0
    
    # Single Chrome session
    with SB(uc=True, headless=False, page_load_strategy='normal') as sb:
        first_search = True
        
        for idx in range(start_idx, total):
            row = df.iloc[idx]
            business_link = row.get('Business Link', '')
            
            if pd.isna(business_link) or not business_link:
                print(f"\n[{idx+1}/{total}] Skipping row {idx+1} - No Business Link")
                failed_count += 1
                continue
            
            current_position = idx - start_idx + 1
            print(f"\n[{current_position}/{remaining}] Row {idx+1}/{total}")
            print(f"URL: {business_link}")
            
            sb.open(business_link)
            
            # Only wait long on first search (for CAPTCHA)
            if first_search:
                print("⏳ Solving initial CAPTCHA... waiting 30 seconds")
                time.sleep(30)
                first_search = False
            else:
                # Quick wait for subsequent searches
                time.sleep(7)
            
            try:
                title = sb.get_title().lower()
                if 'cloudflare' in title or 'just a moment' in title or 'access denied' in title:
                    print("  ⚠ Cloudflare/Access Denied detected, waiting 15s...")
                    time.sleep(15)
                
                html = sb.get_page_source()
                business_data = parse_business_details(html, business_link)
                
                if business_data['success']:
                    success_count += 1
                    print(f"  ✓ Success: Extracted business details")
                else:
                    failed_count += 1
                    print(f"  ✗ Failed to extract data")
                    # Save empty result with URL
                    business_data['success'] = False
                
                # Save result immediately
                with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(business_data, ensure_ascii=False) + '\n')
                    
            except Exception as e:
                print(f"  ✗ Error: {e}")
                failed_count += 1
                # Save error result
                error_result = {
                    'url': business_link,
                    'success': False,
                    'error': str(e)
                }
                with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(error_result, ensure_ascii=False) + '\n')
            
            # Progress update every 50 records
            if current_position % 50 == 0:
                print(f"\n{'='*80}")
                print(f"Progress: {current_position}/{remaining} ({current_position/remaining*100:.1f}%)")
                print(f"Success: {success_count}, Failed: {failed_count}")
                print(f"{'='*80}")
            
            # Delay between searches
            if current_position < remaining:
                print(f"  Waiting 8s before next search...")
                time.sleep(8)
    
    # Final summary
    print("\n" + "=" * 80)
    print("SCRAPING COMPLETE")
    print("=" * 80)
    print(f"Total in CSV: {total}")
    print(f"Searched: {remaining}")
    print(f"Successful: {success_count}")
    print(f"Failed: {failed_count}")
    print(f"\n✓ Results saved to: {OUTPUT_JSONL}")

if __name__ == "__main__":
    main()

