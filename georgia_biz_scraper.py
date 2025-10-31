"""
Georgia Secretary of State Business Scraper

A robust web scraper for searching businesses on the Georgia Secretary of State website.
Handles Cloudflare bot protection using SeleniumBase with Undetected ChromeDriver.

Author: Data Enrichment Project
"""

import time
import random
import json
from typing import List, Dict, Optional, Union
from seleniumbase import SB
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class GeorgiaBizScraper:
    """
    A scraper for the Georgia Secretary of State business search page.
    
    Uses SeleniumBase with UC (Undetected ChromeDriver) mode to bypass Cloudflare.
    """
    
    def __init__(self, headless: bool = True, debug: bool = False, timeout: int = 30):
        """
        Initialize the Georgia Business Scraper.
        
        Args:
            headless: Run browser in headless mode (default: True)
            debug: Enable debug mode for verbose output (default: False)
            timeout: Page load timeout in seconds (default: 30)
        """
        self.headless = headless
        self.debug = debug
        self.timeout = timeout
        self.base_url = "https://ecorp.sos.ga.gov/BusinessSearch"
        self.sb = None
        
    def _log(self, message: str):
        """Print debug message if debug mode is enabled."""
        if self.debug:
            print(f"[DEBUG] {message}")
    
    def _human_delay(self, min_seconds: float = 0.5, max_seconds: float = 2.0):
        """Wait for a random amount of time to simulate human behavior."""
        delay = random.uniform(min_seconds, max_seconds)
        self._log(f"Waiting {delay:.2f} seconds...")
        time.sleep(delay)
    
    def _human_type(self, text: str, element):
        """
        Type text in a human-like manner with random delays between characters.
        
        Args:
            text: Text to type
            element: Input element to type into
        """
        self._log(f"Typing: {text}")
        for char in text:
            element.send_keys(char)
            # Random delay between 50-150ms per character
            time.sleep(random.uniform(0.05, 0.15))
    
    def _bypass_cloudflare(self) -> bool:
        """
        Wait for Cloudflare challenge to complete.
        
        Returns:
            True if Cloudflare was bypassed successfully, False otherwise
        """
        self._log("Attempting to bypass Cloudflare...")
        
        try:
            # Wait for Cloudflare challenge to complete
            # Check if "Just a moment..." is still present
            start_time = time.time()
            max_wait = 15
            
            while time.time() - start_time < max_wait:
                try:
                    # Check if page title changed (Cloudflare passed)
                    page_title = self.sb.get_page_title()
                    
                    # If we can find the search form, Cloudflare is bypassed
                    if self.sb.is_element_visible('input[name="txtBusinessName"]'):
                        self._log("Cloudflare bypassed successfully!")
                        self._human_delay(1, 2)
                        return True
                    
                    # Still on Cloudflare page
                    if "Just a moment" in page_title:
                        time.sleep(1)
                        continue
                    
                    # Check for any error or unexpected page
                    if "error" in page_title.lower() or "blocked" in page_title.lower():
                        self._log(f"Error page detected: {page_title}")
                        return False
                        
                except Exception as e:
                    self._log(f"Waiting for Cloudflare... {e}")
                    time.sleep(1)
            
            # If we get here, check once more if search form is visible
            if self.sb.is_element_visible('input[name="txtBusinessName"]'):
                self._log("Cloudflare bypassed after timeout!")
                return True
            
            self._log("Failed to bypass Cloudflare - timeout exceeded")
            return False
            
        except Exception as e:
            self._log(f"Error in Cloudflare bypass: {e}")
            return False
    
    def _search_page(self, business_name: str) -> bool:
        """
        Perform the search on the Georgia SoS website.
        
        Args:
            business_name: Name of the business to search for
            
        Returns:
            True if search was successful, False otherwise
        """
        try:
            self._log(f"Navigating to search page...")
            
            # Open the business search page
            self.sb.open(self.base_url)
            
            # Wait for page to load
            time.sleep(3)
            
            # Try to bypass Cloudflare
            if not self._bypass_cloudflare():
                self._log("Could not bypass Cloudflare on initial attempt")
                return False
            
            # Scroll down slightly to bring search form into view
            self.sb.execute_script("window.scrollTo(0, 300);")
            self._human_delay(0.5, 1.0)
            
            # Find and fill the business name input field
            self._log("Looking for search input field...")
            search_input = self.sb.wait_for_element('input[name="txtBusinessName"]')
            
            # Clear the field first
            search_input.clear()
            self._human_delay(0.2, 0.5)
            
            # Type the business name in a human-like manner
            self._human_type(business_name, search_input)
            
            # Wait a bit before clicking search
            self._human_delay(1, 2)
            
            # Find and click the search button using JavaScript (more reliable)
            self._log("Clicking search button...")
            search_button = self.sb.find_element('input#btnSearch')

            # Use JavaScript click to avoid detection
            self.sb.execute_script("arguments[0].click();", search_button)
            
            # Wait for search results
            self._log("Waiting for search results...")
            time.sleep(3)
            
            # Check if results loaded
            if self.sb.is_element_visible('table, .search-results, #results'):
                self._log("Search results page loaded!")
                return True
            else:
                self._log("No results found or page didn't load")
                return False
                
        except TimeoutException:
            self._log("Timeout while waiting for page elements")
            return False
        except NoSuchElementException:
            self._log("Could not find search elements")
            return False
        except Exception as e:
            self._log(f"Error during search: {e}")
            return False
    
    def _extract_results(self) -> List[Dict]:
        """
        Extract business information from the search results table.
        
        Returns:
            List of dictionaries containing business information
        """
        results = []
        try:
            # Get the main results table by id
            table = self.sb.find_element('#grid_businessList')
            tbody = table.find_element(By.TAG_NAME, 'tbody')
            rows = tbody.find_elements(By.TAG_NAME, 'tr')
            self._log(f"Found {len(rows)} result rows")
            for idx, row in enumerate(rows):
                try:
                    cells = row.find_elements(By.TAG_NAME, 'td')
                    if len(cells) < 6:
                        continue
                    business_info = {'row_number': idx + 1}
                    business_info['business_name'] = cells[0].text.strip()
                    try:
                        link = cells[0].find_element(By.TAG_NAME, 'a')
                        if link:
                            href = link.get_attribute('href')
                            if href:
                                business_info['detail_url'] = href
                    except:
                        pass
                    business_info['control_number'] = cells[1].text.strip()
                    business_info['business_type'] = cells[2].text.strip()
                    business_info['address'] = cells[3].text.strip()
                    business_info['registered_agent'] = cells[4].text.strip()
                    business_info['status'] = cells[5].text.strip()
                    results.append(business_info)
                    self._log(f"Extracted: {business_info.get('business_name')}")
                except Exception as e:
                    self._log(f"Error extracting row {idx}: {e}")
                    continue
            self._log(f"Total results extracted: {len(results)}")
            return results
        except Exception as e:
            self._log(f"Error extracting results: {e}")
            return results
    
    def search_business(
        self, 
        business_name: str, 
        max_retries: int = 3,
        fetch_details: bool = False
    ) -> Dict:
        """
        Search for a business on the Georgia Secretary of State website.
        
        Args:
            business_name: Name of the business to search for
            max_retries: Maximum number of retry attempts (default: 3)
            fetch_details: Whether to fetch detailed information (default: False)
            
        Returns:
            Dictionary containing search results and status
        """
        self._log(f"Starting search for: {business_name}")
        
        for attempt in range(1, max_retries + 1):
            self._log(f"Attempt {attempt} of {max_retries}")
            
            # Initialize SeleniumBase with UC mode
            self._log("Initializing SeleniumBase...")
            
            # Start SeleniumBase session
            with SB(
                uc=True,  # Enable Undetected ChromeDriver
                headless=self.headless,
                page_load_strategy='eager',
                disable_csp=True
            ) as self.sb:
                
                try:
                    # Try to search
                    if self._search_page(business_name):
                        # Extract results
                        results = self._extract_results()
                        
                        if results:
                            self._log(f"Successfully extracted {len(results)} results")
                            
                            # Optionally fetch details
                            if fetch_details and results:
                                for result in results:
                                    if result.get('detail_url'):
                                        details = self.get_business_details(
                                            result['detail_url']
                                        )
                                        result['details'] = details
                            
                            return {
                                'success': True,
                                'business_name': business_name,
                                'results': results,
                                'attempt': attempt
                            }
                        else:
                            # Search succeeded but no results found
                            return {
                                'success': True,
                                'business_name': business_name,
                                'results': [],
                                'message': 'No businesses found matching the search criteria',
                                'attempt': attempt
                            }
                    else:
                        self._log(f"Search failed on attempt {attempt}")
                        if attempt < max_retries:
                            self._human_delay(3, 5)  # Wait before retry
                
                except Exception as e:
                    self._log(f"Error on attempt {attempt}: {e}")
                    
                    if attempt < max_retries:
                        self._human_delay(3, 5)  # Wait before retry
                    else:
                        return {
                            'success': False,
                            'business_name': business_name,
                            'results': [],
                            'error': str(e),
                            'message': f'Failed after {max_retries} attempts',
                            'attempt': attempt
                        }
        
        return {
            'success': False,
            'business_name': business_name,
            'results': [],
            'message': 'Failed to complete search after all retries',
            'attempt': max_retries
        }
    
    def get_business_details(self, detail_url: str) -> Dict:
        """
        Fetch detailed information for a business from its detail page.
        
        Args:
            detail_url: URL of the business detail page
            
        Returns:
            Dictionary containing detailed business information
        """
        self._log(f"Fetching details from: {detail_url}")
        details = {}
        
        try:
            # Navigate to detail page
            self.sb.open(detail_url)
            time.sleep(2)
            
            # Extract detailed information based on page structure
            # This will need to be customized based on the actual page layout
            detail_fields = [
                'Entity Name', 'Control Number', 'Filing Type', 'Status',
                'Business Type', 'Formation Date', 'Registered Agent',
                'Principal Office Address', 'Mailing Address'
            ]
            
            for field in detail_fields:
                try:
                    # Try to find the label and value
                    label_xpath = f"//label[contains(text(), '{field}')]"
                    value = self.sb.get_text(
                        f"{label_xpath}/following-sibling::*[1]"
                    )
                    if value:
                        details[field.lower().replace(' ', '_')] = value
                except:
                    pass
            
            self._log(f"Extracted details: {details}")
            
        except Exception as e:
            self._log(f"Error fetching details: {e}")
        
        return details
    
    def batch_search(self, business_names: List[str], **kwargs) -> List[Dict]:
        """
        Search for multiple businesses.
        
        Args:
            business_names: List of business names to search
            **kwargs: Additional arguments to pass to search_business
            
        Returns:
            List of search results for each business
        """
        results = []
        
        for idx, name in enumerate(business_names, 1):
            self._log(f"Processing {idx}/{len(business_names)}: {name}")
            result = self.search_business(name, **kwargs)
            results.append(result)
            
            # Wait between searches to avoid detection
            if idx < len(business_names):
                self._human_delay(3, 5)
        
        return results
    
    def export_to_json(self, data: Union[Dict, List[Dict]], filename: str = None):
        """
        Export results to a JSON file.
        
        Args:
            data: Search results to export
            filename: Output filename (optional)
        """
        if filename is None:
            filename = f"georgia_business_results_{int(time.time())}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        self._log(f"Results exported to: {filename}")


# Example usage
if __name__ == "__main__":
    # Initialize scraper
    scraper = GeorgiaBizScraper(headless=False, debug=True)
    
    # Search for a business
    results = scraper.search_business("280 griffin llc", max_retries=3)
    
    # Print results
    print("\n" + "="*80)
    print("SEARCH RESULTS")
    print("="*80)
    print(json.dumps(results, indent=2))
    print("="*80)
    
    # Export to JSON
    if results.get('results'):
        scraper.export_to_json(results)

