#!/usr/bin/env python3
"""
IRCC Processing Times - Complete Scraper & Plotter
==================================================

This standalone script:
1. Scrapes IRCC processing times data for August 2023 - August 2025
2. Extracts "months left" information from the website
3. Creates a line plot visualization
4. Generates analysis summary

All functionality is contained in this single file with no dependencies on other files.

Author: AI Assistant
Date: 2025-09-12
Usage: python ircc_complete_scraper_plotter.py [--gui] [--headless] [--verbose]
"""

import csv
import time
import re
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, ElementClickInterceptedException,
    StaleElementReferenceException, WebDriverException
)

class IRCCCompleteProcessor:
    """
    Complete IRCC processing times scraper and analyzer.
    Handles both data collection and visualization in one class.
    """
    
    def __init__(self, headless=True, verbose=True, months_to_scrape=1):
        """
        Initialize the processor.
        
        Args:
            headless (bool): Run browser in headless mode
            verbose (bool): Print detailed progress information
            months_to_scrape (int): Number of past months to scrape
        """
        self.url = "https://www.canada.ca/en/immigration-refugees-citizenship/services/application/check-processing-times.html"
        self.headless = headless
        self.verbose = verbose
        self.driver = None
        self.results = []
        self.output_dir = Path.cwd()  # Use current working directory
        
        # Create dynamic date range
        last_full_month = (pd.Timestamp.today().replace(day=1) - pd.DateOffset(months=1))
        start_date = last_full_month - pd.DateOffset(months=months_to_scrape - 1)
        self.date_range = pd.date_range(start=start_date, end=last_full_month, freq='MS')
        self.months = [(date.strftime("%B"), date.year) for date in self.date_range]
        
        if self.verbose:
            print(f"🚀 IRCC Complete Processor - Scraper & Plotter")
            print(f"📅 Date range: {self.date_range[0].strftime('%B %Y')} to {self.date_range[-1].strftime('%B %Y')}")
            print(f"📊 Total months to process: {len(self.months)}")
    
    def setup_driver(self):
        """Set up Chrome WebDriver with appropriate options."""
        try:
            chrome_options = Options()
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            if self.headless:
                chrome_options.add_argument("--headless")
                chrome_options.add_argument("--disable-gpu")
            
            # Use system chromium
            chrome_options.binary_location = "/usr/bin/chromium"
            service = Service("/usr/bin/chromedriver")
            
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            if self.verbose:
                print("✅ WebDriver setup successful")
            
            return True
            
        except Exception as e:
            print(f"❌ Error setting up WebDriver: {e}")
            return False
    
    def wait_for_element(self, locator, timeout=10):
        """Wait for an element to be present and return it."""
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(locator)
            )
            return element
        except TimeoutException:
            if self.verbose:
                print(f"⚠️  Timeout waiting for element: {locator}")
            return None
    
    def click_element_safe(self, element, description="element"):
        """Safely click an element with retry logic."""
        for attempt in range(3):
            try:
                self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
                time.sleep(0.5)
                element.click()
                if self.verbose:
                    print(f"  ✅ Clicked {description}")
                return True
            except (ElementClickInterceptedException, StaleElementReferenceException) as e:
                if self.verbose:
                    print(f"  ⚠️  Attempt {attempt + 1} failed clicking {description}: {e}")
                if attempt == 2:  # Last attempt
                    try:
                        self.driver.execute_script("arguments[0].click();", element)
                        if self.verbose:
                            print(f"  ✅ JavaScript click successful for {description}")
                        return True
                    except Exception as js_e:
                        if self.verbose:
                            print(f"  ❌ JavaScript click also failed for {description}: {js_e}")
                        return False
                time.sleep(1)
        return False
    
    def select_option_from_dropdown(self, select_element, option_text, description, use_value=False):
        """Select an option from a dropdown element."""
        try:
            select = Select(select_element)
            
            # Try to find the option by text or value
            for option in select.options:
                if use_value:
                    if option_text == option.get_attribute('value'):
                        option.click()
                        if self.verbose:
                            print(f"  ✅ Selected value '{option.get_attribute('value')}' for {description}")
                        return True
                else:
                    if option_text.lower() in option.text.lower():
                        option.click()
                        if self.verbose:
                            print(f"  ✅ Selected '{option.text}' for {description}")
                        return True
            
            if self.verbose:
                print(f"  ❌ Could not find option '{option_text}' in {description}")
                if use_value:
                    print(f"  Available values: {[opt.get_attribute('value') for opt in select.options[:5]]}")
                else:
                    print(f"  Available options: {[opt.text for opt in select.options[:5]]}")
            return False
            
        except Exception as e:
            if self.verbose:
                print(f"  ❌ Error selecting from dropdown {description}: {e}")
            return False
    
    def navigate_to_provincial_nominee_form(self):
        """Navigate through the form to reach the Provincial Nominee section."""
        try:
            if self.verbose:
                print("🧭 Navigating to Provincial Nominee form...")
            
            # Step 1: Find and select "Economic immigration" from first dropdown
            first_select = self.wait_for_element(
                (By.CSS_SELECTOR, "select[name*='wb-fieldflow']"),
                timeout=15
            )
            if not first_select:
                if self.verbose:
                    print("❌ Could not find first dropdown")
                return False
            
            if not self.select_option_from_dropdown(first_select, "Economic immigration", "first dropdown"):
                return False
            
            time.sleep(3)  # Wait for next dropdown to appear
            
            # Step 2: Find and select "Provincial Nominees" from second dropdown
            second_select = self.wait_for_element(
                (By.XPATH, f"//select[contains(@name, 'wb-fieldflow') and not(@name='{first_select.get_attribute('name')}')] | //select[contains(@id, 'select')]"),
                timeout=10
            )
            
            if not second_select:
                # Try alternative selectors
                possible_selectors = [
                    "select:nth-of-type(2)",
                    "select[name*='wb-fieldflow']:nth-of-type(2)",
                    "div.wb-fieldflow select:last-child"
                ]
                
                for selector in possible_selectors:
                    try:
                        second_select = self.driver.find_element(By.CSS_SELECTOR, selector)
                        break
                    except:
                        continue
            
            if not second_select:
                if self.verbose:
                    print("❌ Could not find second dropdown")
                return False
            
            if not self.select_option_from_dropdown(second_select, "Provincial Nominees", "second dropdown"):
                return False
            
            time.sleep(3)
            
            # Step 3: Find and select "No" for Express Entry
            third_select = self.wait_for_element(
                (By.XPATH, f"//select[not(@name='{first_select.get_attribute('name')}') and not(@name='{second_select.get_attribute('name')}')]"),
                timeout=10
            )
            
            if not third_select:
                # Try to find any remaining select element
                all_selects = self.driver.find_elements(By.TAG_NAME, "select")
                for select_elem in all_selects:
                    if (select_elem != first_select and 
                        select_elem != second_select and 
                        select_elem.is_displayed()):
                        third_select = select_elem
                        break
            
            if third_select:
                if not self.select_option_from_dropdown(third_select, "No", "Express Entry question"):
                    # If "No" doesn't work, try "Non-Express Entry"
                    self.select_option_from_dropdown(third_select, "Non-Express Entry", "Express Entry question")
                
                time.sleep(3)
            
            # Step 4: Find and select from the fourth dropdown (might be "Provincial Nominees" again)
            all_selects = self.driver.find_elements(By.TAG_NAME, "select")
            fourth_select = None
            
            # Find a select element that's not one of the first three
            for select_elem in all_selects:
                if (select_elem != first_select and 
                    select_elem != second_select and 
                    select_elem != third_select and 
                    select_elem.is_displayed()):
                    fourth_select = select_elem
                    break
            
            if fourth_select:
                # Directly select "Yes" as it's the correct option.
                self.select_option_from_dropdown(fourth_select, "Yes", "fourth dropdown")
                time.sleep(3)
            
            if self.verbose:
                print("✅ Successfully navigated to Provincial Nominee form")
            
            return True
            
        except Exception as e:
            if self.verbose:
                print(f"❌ Error navigating to form: {e}")
            return False
    
    def submit_date_and_get_results(self, month, year):
        """Submit a date and extract the processing time results."""
        try:
            date_str = f"{month} {year}"
            if self.verbose:
                print(f"  📅 Processing date: {date_str}")
            
            # Find the month and year input fields
            month_select = None
            year_input = None
            
            try:
                month_select = self.driver.find_element(By.CSS_SELECTOR, "select[name='month']")
                if self.verbose:
                    print("  ✅ Found month dropdown")
            except:
                if self.verbose:
                    print("  ⚠️  Could not find month dropdown")
            
            try:
                year_input = self.driver.find_element(By.CSS_SELECTOR, "input[name='year']")
                if self.verbose:
                    print("  ✅ Found year input field")
            except:
                if self.verbose:
                    print("  ⚠️  Could not find year input field")
            
            if not month_select or not year_input:
                if self.verbose:
                    print("  ❌ Could not find month/year input fields")
                return None
            
            # Set month and year
            try:
                # Select month from dropdown using value (e.g., '01', '02', etc.)
                month_num = self.date_range[self.months.index((month, year))].strftime('%m')
                if not self.select_option_from_dropdown(month_select, month_num, "month selection", use_value=True):
                    if self.verbose:
                        print(f"  ❌ Could not select month {month} (value: {month_num})")
                    return None
                
                # Enter year
                year_input.clear()
                year_input.send_keys(str(year))
                
                if self.verbose:
                    print(f"  ✅ Entered date: {month} {year}")
                
                time.sleep(1)
                
                # Find and click the submit/calculate button
                submit_btn = self.wait_for_element(
                    (By.XPATH, "//button[contains(text(), 'processing time') or contains(text(), 'Get') or contains(text(), 'Calculate')]"),
                    timeout=5
                )
                
                if not submit_btn:
                    # Try alternative button selectors
                    button_selectors = [
                        "button[type='submit']",
                        "input[type='submit']",
                        "button"
                    ]
                    for selector in button_selectors:
                        try:
                            submit_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                            if submit_btn.is_displayed():
                                break
                        except:
                            continue
                
                if submit_btn and self.click_element_safe(submit_btn, "Get processing time button"):
                    time.sleep(4)  # Wait for results to load
                    
                    # Extract results
                    return self.extract_results(date_str)
                else:
                    if self.verbose:
                        print("  ❌ Could not find or click submit button")
                        
            except Exception as e:
                if self.verbose:
                    print(f"  ❌ Error setting date: {e}")
                return None
                    
        except Exception as e:
            if self.verbose:
                print(f"  ❌ Error submitting date {month} {year}: {e}")
        
        return None
    
    def extract_results(self, date_str):
        """Extract processing time results from the page."""
        try:
            # Wait for results to appear
            time.sleep(3)
            
            # Look for result elements with various possible selectors
            result_selectors = [
                "#result", ".result", ".processing-time", ".pt-result",
                "[data-result]", ".calculation-result", ".time-result",
                ".alert", ".alert-info", ".alert-success", ".mrgn-tp-md"
            ]
            
            result_container = None
            for selector in result_selectors:
                try:
                    containers = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for container in containers:
                        if container.is_displayed() and container.text.strip():
                            result_container = container
                            break
                    if result_container:
                        break
                except:
                    continue
            
            # If CSS selectors don't work, try XPath approaches
            if not result_container:
                xpath_selectors = [
                    "//div[contains(text(), 'month') or contains(text(), 'processing')]",
                    "//p[contains(text(), 'month') or contains(text(), 'processing')]",
                    "//span[contains(text(), 'month') or contains(text(), 'processing')]"
                ]
                
                for xpath in xpath_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        for element in elements:
                            if element.is_displayed() and element.text.strip():
                                result_container = element
                                break
                        if result_container:
                            break
                    except:
                        continue
            
            if not result_container:
                if self.verbose:
                    print("  ⚠️  Could not find result container")
                return None
            
            result_text = result_container.text
            if self.verbose:
                print(f"  📊 Found result text: {result_text[:100]}...")
            
            # Extract numerical values using regex
            results = {
                'date': date_str,
                'raw_text': result_text,
                'months_left': self.extract_months(result_text),
                'processing_months': self.extract_processing_months(result_text),
                'people_ahead': self.extract_number(result_text, r'(\d+,?\d*)\s+(?:people\s+ahead|ahead\s+of\s+you)'),
                'total_waiting': self.extract_number(result_text, r'(\d+,?\d*)\s+(?:people\s+waiting|in\s+queue)')
            }
            
            if self.verbose:
                months_info = results['months_left'] or results['processing_months'] or "N/A"
                print(f"  ✅ Extracted: {months_info} months, {results['people_ahead']} ahead")
            
            return results
            
        except Exception as e:
            if self.verbose:
                print(f"  ❌ Error extracting results: {e}")
            return None
    
    def extract_months(self, text):
        """Extract 'months left' from text using regex."""
        patterns = [
            r'(\d+)\s+months?\s+left',
            r'(\d+)\s+months?\s+remaining',
            r'remaining:\s*(\d+)\s+months?',
            r'left:\s*(\d+)\s+months?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                return int(match.group(1))
        return None
    
    def extract_processing_months(self, text):
        """Extract processing time from text using regex."""
        patterns = [
            r'(\d+)\s+months?',
            r'approximately\s+(\d+)\s+months?',
            r'about\s+(\d+)\s+months?',
            r'take\s+(\d+)\s+months?',
            r'processing\s+time:?\s*(\d+)\s+months?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                return int(match.group(1))
        return None
    
    def extract_number(self, text, pattern):
        """Extract number from text using given pattern."""
        try:
            match = re.search(pattern, text.lower())
            if match:
                number_str = match.group(1).replace(',', '')
                return int(number_str)
        except:
            pass
        return None
    
    def scrape_all_dates(self):
        """Main method to scrape processing times for all dates."""
        try:
            if self.verbose:
                print(f"\n🔍 Starting to scrape {len(self.months)} months of data...")
            
            successful_scrapes = 0
            failed_scrapes = 0
            
            for i, (month, year) in enumerate(self.months, 1):
                if self.verbose:
                    print(f"\n📅 [{i}/{len(self.months)}] Processing {month} {year}")
                
                # Navigate to the website for each request
                self.driver.get(self.url)
                time.sleep(2)
                
                # Navigate to the form
                if not self.navigate_to_provincial_nominee_form():
                    if self.verbose:
                        print(f"  ❌ Failed to navigate to form for {month} {year}")
                    failed_scrapes += 1
                    continue
                
                # Submit date and get results
                result = self.submit_date_and_get_results(month, year)
                
                if result and (result.get('months_left') or result.get('processing_months')):
                    self.results.append(result)
                    successful_scrapes += 1
                    if self.verbose:
                        print(f"  ✅ Successfully scraped {month} {year}")
                else:
                    failed_scrapes += 1
                    if self.verbose:
                        print(f"  ❌ Failed to scrape {month} {year}")
                
                # Add delay between requests
                if i < len(self.months):
                    time.sleep(2)
            
            if self.verbose:
                print(f"\n📊 Scraping completed:")
                print(f"  ✅ Successful: {successful_scrapes}")
                print(f"  ❌ Failed: {failed_scrapes}")
                print(f"  📈 Success rate: {(successful_scrapes / len(self.months) * 100):.1f}%")
            
            return successful_scrapes > 0
            
        except Exception as e:
            if self.verbose:
                print(f"❌ Error during scraping: {e}")
            return False
    
    def save_to_csv(self, filename="ircc_processing_times_data.csv"):
        """Save results to CSV file."""
        try:
            if not self.results:
                if self.verbose:
                    print("❌ No results to save")
                return False
            
            output_path = self.output_dir / filename
            
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Date", "Months_Left", "Processing_Months", "People_Ahead", 
                    "Total_Waiting", "Raw_Text"
                ])
                
                for result in self.results:
                    writer.writerow([
                        result['date'],
                        result.get('months_left', ''),
                        result.get('processing_months', ''),
                        result.get('people_ahead', ''),
                        result.get('total_waiting', ''),
                        result.get('raw_text', '')[:500]  # Truncate raw text
                    ])
            
            if self.verbose:
                print(f"✅ Results saved to: {output_path}")
                print(f"📁 Total records: {len(self.results)}")
            
            return True
            
        except Exception as e:
            if self.verbose:
                print(f"❌ Error saving to CSV: {e}")
            return False
    
    def create_line_plot(self, filename="months_left_line_plot.png"):
        """Create a line plot showing 'months left' over time."""
        try:
            if not self.results:
                if self.verbose:
                    print("❌ No data available for plotting")
                return False
            
            if self.verbose:
                print("📈 Creating line plot...")
            
            # Convert results to DataFrame
            df_data = []
            for result in self.results:
                months_left = result.get('months_left') or result.get('processing_months')
                if months_left:
                    df_data.append({
                        'Date': result['date'],
                        'Months_Left': months_left,
                        'People_Ahead': result.get('people_ahead', 0)
                    })
            
            if not df_data:
                if self.verbose:
                    print("❌ No valid data for plotting")
                return False
            
            df = pd.DataFrame(df_data)
            df['Date'] = pd.to_datetime(df['Date'], format='%B %Y')
            df = df.sort_values('Date')
            
            # Create figure and axis
            plt.figure(figsize=(12, 8))
            
            # Create the line plot
            plt.plot(df['Date'], df['Months_Left'], 
                    marker='o', linewidth=3, markersize=8, 
                    color='#2E86AB', markerfacecolor='#A23B72', 
                    markeredgecolor='white', markeredgewidth=2)
            
            # Customize the plot
            plt.title('IRCC Processing Times: Months Left Until Completion\n(August 2023 - August 2025)', 
                     fontsize=16, fontweight='bold', pad=20)
            plt.xlabel('Application Month', fontsize=12, fontweight='bold')
            plt.ylabel('Months Left Until Processing Complete', fontsize=12, fontweight='bold')
            
            # Format x-axis
            plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%B %Y'))
            plt.gca().xaxis.set_major_locator(mdates.MonthLocator())
            plt.xticks(rotation=45, ha='right')
            
            # Add grid
            plt.grid(True, alpha=0.3, linestyle='--')
            
            # Add value labels on points
            for i, (date, months_left) in enumerate(zip(df['Date'], df['Months_Left'])):
                plt.annotate(f'{int(months_left)}', 
                           (date, months_left), 
                           textcoords="offset points", 
                           xytext=(0,10), 
                           ha='center', 
                           fontsize=10, 
                           fontweight='bold',
                           bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7))
            
            # Set y-axis to start from 0
            plt.ylim(bottom=0)
            
            # Add some styling
            plt.tight_layout()
            
            # Save the plot
            output_path = self.output_dir / filename
            plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            
            if self.verbose:
                print(f"✅ Line plot saved to: {output_path}")
            
            # Close the plot
            plt.close()
            
            return True
            
        except Exception as e:
            if self.verbose:
                print(f"❌ Error creating line plot: {e}")
            return False
    
    def save_summary(self, filename="processing_times_summary.txt"):
        """Save a summary of the analysis to a text file."""
        try:
            if not self.results:
                if self.verbose:
                    print("❌ No data available for summary")
                return False
            
            # Process data for summary
            months_left_values = []
            for result in self.results:
                months_left = result.get('months_left') or result.get('processing_months')
                if months_left:
                    months_left_values.append(months_left)
            
            if not months_left_values:
                if self.verbose:
                    print("❌ No valid months left data for summary")
                return False
            
            summary_path = self.output_dir / filename
            
            with open(summary_path, 'w') as f:
                f.write("IRCC Processing Times: Months Left Analysis\n")
                f.write("=" * 50 + "\n")
                f.write(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Data Period: August 2023 - August 2025\n\n")
                
                f.write("Monthly Breakdown:\n")
                f.write("-" * 30 + "\n")
                for result in self.results:
                    months_left = result.get('months_left') or result.get('processing_months')
                    if months_left:
                        f.write(f"{result['date']:>15}: {int(months_left):>2} months left\n")
                
                f.write(f"\nSummary Statistics:\n")
                f.write("-" * 30 + "\n")
                f.write(f"Average months left: {sum(months_left_values) / len(months_left_values):.1f}\n")
                f.write(f"Minimum months left: {min(months_left_values):.0f}\n")
                f.write(f"Maximum months left: {max(months_left_values):.0f}\n")
                f.write(f"Total records analyzed: {len(months_left_values)}\n")
                
                f.write(f"\nData Source:\n")
                f.write("-" * 30 + "\n")
                f.write(f"Real-time data scraped from IRCC website\n")
                f.write(f"URL: {self.url}\n")
                f.write(f"Processing type: Provincial Nominees (Non-Express Entry)\n")
            
            if self.verbose:
                print(f"✅ Summary saved to: {summary_path}")
            
            return True
            
        except Exception as e:
            if self.verbose:
                print(f"❌ Error saving summary: {e}")
            return False
    
    def run_complete_process(self):
        """Run the complete process: scrape data, create plot, and generate summary."""
        try:
            if self.verbose:
                print("\n" + "=" * 60)
                print("🚀 IRCC COMPLETE PROCESSOR - SCRAPER & PLOTTER")
                print("=" * 60)
            
            # Setup driver
            if not self.setup_driver():
                return False
            
            try:
                # Load the initial page
                if self.verbose:
                    print(f"\n🌐 Loading IRCC website: {self.url}")
                self.driver.get(self.url)
                time.sleep(3)
                
                # Scrape all dates
                if not self.scrape_all_dates():
                    if self.verbose:
                        print("❌ Scraping failed")
                    return False
                
                # Save results to CSV
                if not self.save_to_csv():
                    if self.verbose:
                        print("❌ Failed to save CSV")
                    return False
                
                # Create line plot
                if not self.create_line_plot():
                    if self.verbose:
                        print("⚠️  Line plot creation failed")
                
                # Save summary
                if not self.save_summary():
                    if self.verbose:
                        print("⚠️  Summary creation failed")
                
                if self.verbose:
                    print("\n🎉 Complete processing finished successfully!")
                    print("\nOutput files:")
                    print("  📊 CSV data: ircc_processing_times_data.csv")
                    print("  📈 Line plot: months_left_line_plot.png")
                    print("  📝 Summary: processing_times_summary.txt")
                
                return True
                
            finally:
                # Always cleanup
                if self.driver:
                    self.driver.quit()
                    if self.verbose:
                        print("🔧 WebDriver cleaned up")
                        
        except KeyboardInterrupt:
            if self.verbose:
                print("\n⏹️  Process interrupted by user")
            return False
        except Exception as e:
            if self.verbose:
                print(f"❌ Unexpected error: {e}")
            return False


def main():
    """Main function to run the complete processor."""
    parser = argparse.ArgumentParser(description='IRCC Complete Processing Times Scraper & Plotter')
    parser.add_argument('--months', type=int, default=12,
                       help='Number of past months to scrape (default: 12)')
    parser.add_argument('--headless', action='store_true', default=True,
                       help='Run browser in headless mode (default: True)')
    parser.add_argument('--verbose', action='store_true', default=True,
                       help='Print detailed progress information (default: True)')
    parser.add_argument('--gui', action='store_true', 
                       help='Show browser GUI (overrides --headless)')
    
    args = parser.parse_args()
    
    # Override headless if GUI requested
    headless = args.headless and not args.gui
    
    # Create and run processor
    processor = IRCCCompleteProcessor(headless=headless, verbose=args.verbose, months_to_scrape=args.months)
    success = processor.run_complete_process()
    
    if success:
        print("\n✅ All processing completed successfully!")
        print("📁 Check the output files in the current directory:")
        print("   - ircc_processing_times_data.csv (scraped data)")
        print("   - months_left_line_plot.png (line plot visualization)")
        print("   - processing_times_summary.txt (analysis summary)")
        sys.exit(0)
    else:
        print("\n❌ Processing failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()