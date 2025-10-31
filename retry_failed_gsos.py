"""
Retry failed GSOS business detail scraping
Extracts all failed entries from gsos_business_details.jsonl and retries them
"""
import json
import time
import pandas as pd
from bs4 import BeautifulSoup
from seleniumbase import SB
from typing import Dict, Any

INPUT_JSONL = 'gsos_business_details.jsonl'
OUTPUT_JSONL = 'gsos_business_details_retry.jsonl'
MAX_RETRIES = 3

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
        tables = soup.find_all('table', {'cellpadding': '4'})
        
        for table in tables:
            rows = table.find_all('tr')
            
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 4:
                    if 'Business Name:' in cells[0].get_text():
                        business['business_information']['business_name'] = cells[1].get_text(strip=True)
                    if 'Control Number:' in cells[2].get_text():
                        business['business_information']['control_number'] = cells[3].get_text(strip=True)
                    if 'Business Type:' in cells[0].get_text():
                        business['business_information']['business_type'] = cells[1].get_text(strip=True)
                    if 'Business Status:' in cells[2].get_text():
                        business['business_information']['business_status'] = cells[3].get_text(strip=True)
                    if 'Business Purpose:' in cells[0].get_text():
                        business['business_information']['business_purpose'] = cells[1].get_text(strip=True)
                    if 'NAICS Code:' in cells[0].get_text():
                        business['business_information']['naics_code'] = cells[1].get_text(strip=True)
                        naics_sub = cells[3].get_text(strip=True) if len(cells) > 3 else ''
                        if naics_sub:
                            business['business_information']['naics_sub_code'] = naics_sub
                    if 'Principal Office Address:' in cells[0].get_text():
                        business['business_information']['principal_office_address'] = cells[1].get_text(strip=True)
                    if 'Date of Formation / Registration Date:' in cells[2].get_text():
                        business['business_information']['formation_date'] = cells[3].get_text(strip=True)
                    if 'State of Formation:' in cells[0].get_text():
                        business['business_information']['state_of_formation'] = cells[1].get_text(strip=True)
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
        
        if business['business_information'] or business['registered_agent_information'] or business['officers']:
            business['success'] = True
    
    except Exception as e:
        business['error'] = str(e)
    
    return business

def main():
    """Main retry function"""
    print("=" * 80)
    print("Retry Failed GSOS Business Details")
    print("=" * 80)
    
    # Load failed entries
    failed_urls = []
    print(f"Reading {INPUT_JSONL}...")
    
    try:
        with open(INPUT_JSONL, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    data = json.loads(line.strip())
                    if not data.get('success', False):
                        url = data.get('url', '')
                        if url:
                            failed_urls.append(url)
                except:
                    pass
    except FileNotFoundError:
        print(f"❌ File {INPUT_JSONL} not found!")
        return
    
    total = len(failed_urls)
    print(f"Found {total} failed entries to retry")
    
    if total == 0:
        print("✓ No failed entries to retry!")
        return
    
    print(f"Results will be saved to: {OUTPUT_JSONL}")
    print("\n⚠ First search will require manual CAPTCHA solve!")
    print("\nStarting in 5 seconds...")
    time.sleep(5)
    
    success_count = 0
    failed_count = 0
    
    # Single Chrome session
    with SB(uc=True, headless=False, page_load_strategy='normal') as sb:
        first_search = True
        
        for idx, url in enumerate(failed_urls, 1):
            print(f"\n[{idx}/{total}] Retrying: {url}")
            
            sb.open(url)
            
            if first_search:
                print("⏳ Solving initial CAPTCHA... waiting 30 seconds")
                time.sleep(30)
                first_search = False
            else:
                time.sleep(7)
            
            business_data = {
                'url': url,
                'success': False,
                'business_information': {},
                'registered_agent_information': {},
                'officers': []
            }
            
            try:
                title = sb.get_title().lower()
                if 'cloudflare' in title or 'just a moment' in title or 'access denied' in title:
                    print("  ⚠ Cloudflare/Access Denied detected, waiting 15s...")
                    time.sleep(15)
                
                html = sb.get_page_source()
                business_data = parse_business_details(html, url)
                
                if business_data['success']:
                    success_count += 1
                    print(f"  ✓ Success: Extracted business details")
                else:
                    failed_count += 1
                    print(f"  ✗ Failed to extract data")
                
                # Save result immediately
                with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(business_data, ensure_ascii=False) + '\n')
                    
            except Exception as e:
                print(f"  ✗ Error: {e}")
                failed_count += 1
                error_result = {
                    'url': url,
                    'success': False,
                    'error': str(e)
                }
                with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(error_result, ensure_ascii=False) + '\n')
            
            if idx % 50 == 0:
                print(f"\n{'='*80}")
                print(f"Progress: {idx}/{total} ({idx/total*100:.1f}%)")
                print(f"Success: {success_count}, Failed: {failed_count}")
                print(f"{'='*80}")
            
            if idx < total:
                print(f"  Waiting 8s before next search...")
                time.sleep(8)
    
    print("\n" + "=" * 80)
    print("RETRY COMPLETE")
    print("=" * 80)
    print(f"Total failed entries: {total}")
    print(f"Successfully retried: {success_count}")
    print(f"Still failed: {failed_count}")
    print(f"\n✓ Results saved to: {OUTPUT_JSONL}")

if __name__ == "__main__":
    main()

