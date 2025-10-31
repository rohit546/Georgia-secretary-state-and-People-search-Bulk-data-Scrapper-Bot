"""
Bulk search Registered Agents from tobacco_results_single_match.csv
on SearchPeopleFree.com using single visible Chrome session
"""
import json
import time
import re
import pandas as pd
from bs4 import BeautifulSoup
from seleniumbase import SB
from typing import List, Dict, Any

INPUT_CSV = 'Leads data/tobacco_results_single_match.csv'
OUTPUT_JSONL = 'registered_agents_search_results.jsonl'
STATE = 'ga'
START_FROM_ROW = 348  # Resume from this row number (1-indexed)

def format_name_for_url(name):
    """Convert name to URL-safe format"""
    # Clean the name
    name = name.strip()
    # Replace common separators with hyphens
    name = re.sub(r'[,\s]+', '-', name)
    # Remove any remaining special characters except hyphens
    name = re.sub(r'[^a-zA-Z0-9\-]', '', name)
    # Make lowercase
    name = name.lower()
    # Remove multiple consecutive hyphens
    name = re.sub(r'-+', '-', name)
    # Remove leading/trailing hyphens
    name = name.strip('-')
    return name

def extract_phone_number(text):
    """Extract phone number from text"""
    match = re.search(r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text)
    return match.group(0) if match else text

def parse_person_card(card):
    """Extract information from a person card"""
    person = {}
    try:
        h2 = card.find('h2', class_='h2')
        if h2:
            link = h2.find('a')
            if link:
                person['name'] = (link.contents[0].strip() if link.contents else "")
                location_span = link.find('span')
                if location_span:
                    person['location'] = location_span.text.strip().replace('in ', '')
                aka_span = link.find('span', class_='text-aka')
                if aka_span and aka_span.parent:
                    person['aka'] = aka_span.parent.get_text().replace('also', '').strip()
                person['detail_url'] = 'https://www.searchpeoplefree.com' + link.get('href', '')

        # Age
        age_h3 = card.find('h3', string=lambda x: x and 'Age' in x)
        if age_h3:
            age_span = age_h3.find('span')
            if age_span:
                person['age'] = (age_span.contents[0].strip() if age_span.contents else "")
                birth_year = age_span.find('i', class_='text-muted')
                if birth_year:
                    person['birth_year'] = birth_year.text.strip()

        # Addresses
        addresses = []
        for i_tag in card.find_all('i', class_='text-muted'):
            if 'address' in i_tag.text.lower():
                address_ul = i_tag.find_next_sibling('ul')
                break
        else:
            address_ul = None
        
        if address_ul:
            for li in address_ul.find_all('li'):
                data = {}
                link = li.find('a')
                if link:
                    data['address'] = link.text.strip()
                current_tag = li.find('i', string=lambda x: x and 'Current' in x)
                data['is_current'] = bool(current_tag)
                addresses.append(data)
        person['addresses'] = addresses

        # Phones
        phones = []
        for i_tag in card.find_all('i', class_='text-muted'):
            if 'telephone' in i_tag.text.lower() or 'phone' in i_tag.text.lower():
                phone_ul = i_tag.find_next_sibling('ul')
                break
        else:
            phone_ul = None
        
        if phone_ul:
            for li in phone_ul.find_all('li'):
                data = {}
                link = li.find('a')
                if link:
                    data['number'] = extract_phone_number(link.text)
                type_tag = li.find('i', string=lambda x: x and ('Wireless' in x or 'LandLine' in x))
                if type_tag:
                    data['type'] = type_tag.text.strip().replace(' - ', '')
                current_tag = li.find('i', string=lambda x: x and 'Current' in x)
                data['is_current'] = bool(current_tag)
                phones.append(data)
        person['phones'] = phones

        # Relatives
        relatives = []
        for i_tag in card.find_all('i', class_='text-muted'):
            if 'spouse' in i_tag.text.lower() or 'family' in i_tag.text.lower():
                rel_ul = i_tag.find_next_sibling('ul')
                if rel_ul:
                    for li in rel_ul.find_all('li'):
                        link = li.find('a')
                        if link:
                            relatives.append(link.text.strip())
                break
        person['relatives'] = relatives

        # Associates
        associates = []
        for i_tag in card.find_all('i', class_='text-muted'):
            if 'friends' in i_tag.text.lower() or 'associates' in i_tag.text.lower():
                assoc_ul = i_tag.find_next_sibling('ul')
                if assoc_ul:
                    for li in assoc_ul.find_all('li'):
                        link = li.find('a')
                        if link:
                            associates.append(link.text.strip())
                break
        person['associates'] = associates

    except Exception as e:
        person['parsing_error'] = str(e)
    return person

def main():
    """Main scraping function"""
    print("=" * 80)
    print("Bulk Search Registered Agents on SearchPeopleFree.com")
    print("=" * 80)
    
    # Load CSV
    print(f"Loading {INPUT_CSV}...")
    df = pd.read_csv(INPUT_CSV)
    
    # Get unique registered agents
    registered_agents = df['Registered Agent'].dropna().unique().tolist()
    total = len(registered_agents)
    
    print(f"Found {total} unique Registered Agents")
    print(f"Results will be saved to: {OUTPUT_JSONL}")
    
    # Calculate starting position
    start_idx = START_FROM_ROW - 1  # Convert to 0-indexed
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
        for idx, agent_name in enumerate(registered_agents[start_idx:], start_idx + 1):
            url_name = format_name_for_url(agent_name)
            url = f"https://www.searchpeoplefree.com/find/{url_name}/{STATE}"
            
            current_position = idx - start_idx
            print(f"\n[{current_position}/{remaining}] Searching: {agent_name} (Row {idx}/{total})")
            print(f"URL: {url_name}")
            
            sb.open(url)
            
            # Only wait long on first search after resume (for CAPTCHA)
            if first_search:
                print("⏳ Solving initial CAPTCHA... waiting 30 seconds")
                time.sleep(30)
                first_search = False
            else:
                # Quick wait for subsequent searches (session maintained)
                time.sleep(5)
            
            result = {
                'search_name': agent_name,
                'url': url,
                'success': False,
                'people': [],
                'method': 'seleniumbase_uc_bulk',
            }
            
            try:
                title = sb.get_title().lower()
                if 'cloudflare' in title or 'just a moment' in title:
                    print("  ⚠ Cloudflare detected again, waiting 15s...")
                    time.sleep(15)
                
                html = sb.get_page_source()
                soup = BeautifulSoup(html, 'html.parser')
                cards = soup.find_all('li', class_='l-i')
                
                if not cards:
                    cards = soup.select('li.list-item')
                
                print(f"  Found {len(cards)} results")
                
                people_found = 0
                for card in cards[:10]:  # Limit to 10 results per person
                    person = parse_person_card(card)
                    if person:
                        people_found += 1
                        # Save EACH person as a separate entry
                        individual_result = {
                            'search_name': agent_name,
                            'person_name': person.get('name', ''),
                            'location': person.get('location', ''),
                            'detail_url': person.get('detail_url', ''),
                            'addresses': person.get('addresses', []),
                            'phones': person.get('phones', []),
                            'relatives': person.get('relatives', []),
                            'associates': person.get('associates', []),
                            'method': 'seleniumbase_uc_bulk'
                        }
                        
                        with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                            f.write(json.dumps(individual_result, ensure_ascii=False) + '\n')
                
                if people_found > 0:
                    success_count += 1
                    print(f"  ✓ Success: {people_found} people found and saved")
                else:
                    failed_count += 1
                    print(f"  ✗ No results found")
                    # Save empty result
                    result['success'] = False
                    with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(result, ensure_ascii=False) + '\n')
                    
            except Exception as e:
                print(f"  ✗ Error: {e}")
                result['error'] = str(e)
                failed_count += 1
                # Save error result
                with open(OUTPUT_JSONL, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(result, ensure_ascii=False) + '\n')
            
            # Progress update every 50 records
            if idx % 50 == 0:
                print(f"\n{'='*80}")
                print(f"Progress: {idx}/{total} ({idx/total*100:.1f}%)")
                print(f"Success: {success_count}, Failed: {failed_count}")
                print(f"{'='*80}")
            
            # Longer delay between searches to avoid rate limiting
            time.sleep(8)
    
    # Final summary
    print("\n" + "=" * 80)
    print("SCRAPING COMPLETE")
    print("=" * 80)
    print(f"Total processed: {total}")
    print(f"Successful: {success_count}")
    print(f"Failed: {failed_count}")
    print(f"\n✓ Results saved to: {OUTPUT_JSONL}")

if __name__ == "__main__":
    main()

