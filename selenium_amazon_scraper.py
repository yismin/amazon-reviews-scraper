#!/usr/bin/env python3
"""
Selenium-based Amazon Review Scraper

This uses a real browser (Chrome) to bypass Amazon's bot detection.
Selenium is harder to detect because it uses an actual browser instance.
"""

import time
import random
import json
import csv
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import argparse
from pathlib import Path

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    from webdriver_manager.chrome import ChromeDriverManager
    from selenium.webdriver.chrome.service import Service
except ImportError:
    print("❌ Selenium not installed. Install with: pip install selenium webdriver-manager")
    exit(1)

@dataclass
class Review:
    """Review data structure."""
    asin: str = ""
    rating: Optional[int] = None
    title: str = ""
    content: str = ""
    reviewer_name: str = ""
    review_date: str = ""
    verified_purchase: bool = False
    helpful_votes: str = ""
    review_id: str = ""

class SeleniumAmazonScraper:
    """Amazon scraper using Selenium WebDriver."""
    
    def __init__(self, email: str = "", password: str = "", domain: str = "com", headless: bool = False):
        self.email = email
        self.password = password
        self.domain = domain
        self.base_url = f"https://www.amazon.{domain}"
        self.driver = None
        self.logged_in = False
        self.headless = headless
        self.debug_mode = not headless  # Enable debug mode when not headless
        
    def _setup_driver(self):
        """Set up Chrome WebDriver. Uses undetected_chromedriver + selenium_stealth if available."""
        print("🔧 Setting up Chrome WebDriver...")

        # Try undetected_chromedriver first — patches the binary so Amazon can't fingerprint it
        try:
            import undetected_chromedriver as uc

            options = uc.ChromeOptions()
            if self.headless:
                options.add_argument("--headless=new")
                print("Running in headless mode")
            else:
                print("Running with visible browser window")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--lang=en-US,en")

            self.driver = uc.Chrome(options=options, version_main=146)

            try:
                from selenium_stealth import stealth
                stealth(
                    self.driver,
                    languages=["en-US", "en"],
                    vendor="Google Inc.",
                    platform="Win32",
                    webgl_vendor="Intel Inc.",
                    renderer="Intel Iris OpenGL Engine",
                    fix_hairline=True,
                )
                print("Stealth mode active")
            except ImportError:
                pass

            print("Chrome WebDriver initialized (undetected mode)")
            return True

        except ImportError:
            print("undetected_chromedriver not found — falling back to standard ChromeDriver")
            print("Run: pip install undetected-chromedriver selenium-stealth  for better results")

        # Standard ChromeDriver fallback
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless")
                print("Running in headless mode")
            else:
                print("Running with visible browser window")

            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--disable-extensions")

            print(" Setting up ChromeDriver...")
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)

            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.execute_script("""
                Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
                Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
            """)

            print("Chrome WebDriver initialized successfully")
            return True

        except Exception as e:
            print(f" Failed to initialize Chrome WebDriver: {e}")
            return False
    
    def _human_delay(self, min_seconds=1, max_seconds=3):
        """Add realistic human-like delays."""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
    
    def _human_type(self, element, text, delay_range=(0.05, 0.15)):
        """Type text with human-like delays between keystrokes."""
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(*delay_range))
    
    def login(self) -> bool:
        """Attempt to log into Amazon using Selenium."""
        if not self.email or not self.password:
            print(" Email and password required for login")
            return False
        
        if not self._setup_driver():
            return False
        
        try:
            print(f" Starting login process for Amazon.{self.domain}...")
            
            # Step 1: Navigate to Amazon homepage
            print(" Navigating to Amazon homepage...")
            self.driver.get(self.base_url)
            self._human_delay(2, 4)
            
            # Step 2: Find and click sign-in link
            print(" Looking for sign-in link...")
            
            # Try multiple selectors for sign-in link
            signin_selectors = [
                "#nav-link-accountList",
                "a[data-nav-role='signin']",
                "//a[contains(@href, 'signin') or contains(@href, 'sign-in')]",
                "//span[contains(text(), 'Sign in')]/parent::a",
            ]
            
            signin_link = None
            for selector in signin_selectors:
                try:
                    if selector.startswith("//"):
                        signin_link = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                    else:
                        signin_link = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                    print(f" Found sign-in link with selector: {selector}")
                    break
                except TimeoutException:
                    continue
            
            if not signin_link:
                print(" Could not find sign-in link")
                return False
            
            # Click sign-in link
            print(" Clicking sign-in link...")
            ActionChains(self.driver).move_to_element(signin_link).pause(0.5).click().perform()
            self._human_delay(2, 4)
            
            # Step 3: Fill in email
            print("📧 Entering email...")
            
            email_selectors = [
                "#ap_email",
                "input[name='email']",
                "input[type='email']",
            ]
            
            email_field = None
            for selector in email_selectors:
                try:
                    email_field = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    break
                except TimeoutException:
                    continue
            
            if not email_field:
                print(" Could not find email field")
                return False
            
            # Clear and type email with human-like behavior
            email_field.clear()
            self._human_type(email_field, self.email)
            self._human_delay(1, 2)
            
            # Step 4: Click Continue (if needed)
            try:
                continue_button = self.driver.find_element(By.ID, "continue")
                if continue_button.is_displayed():
                    print(" Clicking Continue...")
                    continue_button.click()
                    self._human_delay(2, 3)
            except NoSuchElementException:
                pass  # No continue button, proceed to password
            
            # Step 5: Fill in password
            print("🔒 Entering password...")
            
            password_selectors = [
                "#ap_password",
                "input[name='password']",
                "input[type='password']"
            ]
            
            password_field = None
            for selector in password_selectors:
                try:
                    password_field = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    break
                except TimeoutException:
                    continue
            
            if not password_field:
                print(" Could not find password field")
                return False
            
            password_field.clear()
            self._human_type(password_field, self.password)
            self._human_delay(1, 2)
            
            # Step 6: Submit login form
            print(" Submitting login form...")
            
            submit_selectors = [
                "#signInSubmit",
                "input[type='submit']",
                "#auth-signin-button",
                "button[type='submit']"
            ]
            
            submit_button = None
            for selector in submit_selectors:
                try:
                    submit_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if submit_button.is_displayed():
                        break
                except NoSuchElementException:
                    continue
            
            if submit_button:
                ActionChains(self.driver).move_to_element(submit_button).pause(0.5).click().perform()
            else:
                # Fallback: press Enter
                password_field.send_keys(Keys.RETURN)
            
            self._human_delay(3, 6)
            
            # Step 7: Check for successful login
            print(" Checking login status...")
            
            current_url = self.driver.current_url
            page_source = self.driver.page_source.lower()
            
            # Check for success indicators
            success_indicators = [
                'your account', 'sign out', 'hello,', 'your orders', 
                'account & lists', 'your amazon'
            ]
            
            failure_indicators = [
                'enter the characters', 'captcha', 'there was a problem',
                'incorrect password', 'we cannot find an account'
            ]
            
            success_found = any(indicator in page_source for indicator in success_indicators)
            failure_found = any(indicator in page_source for indicator in failure_indicators)
            
            if success_found and not failure_found:
                print(" Login successful!")
                self.logged_in = True
                return True
            elif 'captcha' in page_source or 'characters' in page_source:
                print(" CAPTCHA detected")
                print("💡 You may need to solve the CAPTCHA manually")
                if not self.headless:
                    input("Press Enter after solving CAPTCHA...")
                    # Check again after CAPTCHA
                    page_source = self.driver.page_source.lower()
                    success_found = any(indicator in page_source for indicator in success_indicators)
                    if success_found:
                        print("✅ Login successful after CAPTCHA!")
                        self.logged_in = True
                        return True
                return False
            else:
                print(" Login failed")
                print(f"Current URL: {current_url}")
                
                # Save screenshot for debugging
                if not self.headless:
                    self.driver.save_screenshot("login_failure.png")
                    print("💾 Saved screenshot to login_failure.png")
                
                return False
                
        except Exception as e:
            print(f" Login error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def scrape_reviews(self, asin: str, max_pages: int = 3) -> List[Review]:
        """Scrape reviews using Selenium with more human-like behavior."""
        if not self.driver:
            print("  WebDriver not initialized")
            return []
        
        print(f" Scraping reviews for ASIN: {asin}")
        reviews = []
        
        try:
            # Step 1: First visit the product page (like a real user would)
            print(" Visiting product page first...")
            product_url = f"{self.base_url}/dp/{asin}"
            self.driver.get(product_url)
            self._human_delay(3, 6)
            
            # Scroll down a bit (human behavior)
            self.driver.execute_script("window.scrollTo(0, 500);")
            self._human_delay(2, 4)
            
            # Step 2: Look for "See all reviews" link
            print(" Looking for reviews link...")
            
            review_link_selectors = [
                "a[data-hook='see-all-reviews-link-foot']",
                "a[href*='product-reviews']",
                "//a[contains(text(), 'See all') and contains(text(), 'reviews')]",
                "//a[contains(@href, 'product-reviews')]"
            ]
            
            review_link = None
            for selector in review_link_selectors:
                try:
                    if selector.startswith("//"):
                        review_link = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                    else:
                        review_link = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                    print(f" Found reviews link with selector: {selector}")
                    break
                except TimeoutException:
                    continue
            
            if review_link:
                print(" Clicking reviews link...")
                ActionChains(self.driver).move_to_element(review_link).pause(1).click().perform()
                self._human_delay(3, 6)
            else:
                print(" No reviews link found, navigating directly...")
                review_url = f"{self.base_url}/product-reviews/{asin}"
                self.driver.get(review_url)
                self._human_delay(3, 6)
            
            # Step 3: Process pages
            for page in range(1, max_pages + 1):
                print(f" Processing page {page}...")
                
                if page > 1:
                    # Navigate to specific page
                    review_url = f"{self.base_url}/product-reviews/{asin}?pageNumber={page}&sortBy=recent"
                    self.driver.get(review_url)
                    self._human_delay(4, 8)
                
                # Check if login is required
                page_source = self.driver.page_source.lower()
                if 'sign in' in page_source and ('to see' in page_source or 'to view' in page_source):
                    print(" Login required to view reviews")
                    break
                
                # Check for blocking with very specific detection to avoid false positives
                blocking_patterns = [
                    # Only detect actual blocking messages, not internal JS code
                    ('we detected unusual traffic' in page_source),
                    ('solve the puzzle' in page_source and 'captcha' in page_source),
                    ('access to this page has been denied' in page_source),
                    ('automated requests from your computer network' in page_source),
                    ('sorry, something went wrong on our end' in page_source and 'try again' in page_source),
                    ('enter the characters you see below' in page_source)
                ]
                
                if any(blocking_patterns):
                    print(" Detected blocking")
                    
                    # Try to handle CAPTCHA if not headless
                    if not self.headless and 'captcha' in page_source:
                        print("💡 CAPTCHA detected. Please solve it manually.")
                        input("Press Enter after solving CAPTCHA...")
                        continue
                    else:
                        break
                
                # Add some random scrolling (human behavior)
                self.driver.execute_script("window.scrollTo(0, Math.floor(Math.random() * 1000));")
                self._human_delay(1, 3)
                
                # Parse reviews from current page
                page_reviews = self._parse_reviews_selenium(asin)
                reviews.extend(page_reviews)
                
                print(f" Found {len(page_reviews)} reviews on page {page}")
                
                if len(page_reviews) == 0:
                    print(" No reviews found on this page, might be blocked")
                    break
                
                # Check if there's a next page
                try:
                    next_button = self.driver.find_element(By.CSS_SELECTOR, "li.a-last a")
                    if not next_button.is_enabled() or 'a-disabled' in next_button.get_attribute('class'):
                        print(" No more pages available")
                        break
                except NoSuchElementException:
                    print(" No more pages available")
                    break
                
        except Exception as e:
            print(f" Error during scraping: {e}")
            import traceback
            traceback.print_exc()
        
        print(f"Total reviews scraped: {len(reviews)}")
        return reviews
    
    def _parse_reviews_selenium(self, asin: str) -> List[Review]:
        """Parse reviews from current page using Selenium."""
        reviews = []
        
        try:
            # Wait for reviews to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-hook='review']"))
            )
            
            # Find all review containers
            review_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-hook='review']")
            print(f" Found {len(review_elements)} review elements")
            
            for i, review_elem in enumerate(review_elements):
                try:
                    review = Review(asin=asin, review_id=f"{asin}_{i}")
                    
                    # Extract rating
                    try:
                        rating_elem = review_elem.find_element(By.CSS_SELECTOR, "[data-hook='review-star-rating'] .a-icon-alt")
                        rating_text = rating_elem.get_attribute("textContent") or rating_elem.get_attribute("alt")
                        if rating_text:
                            rating_match = rating_text.split()[0]
                            review.rating = int(float(rating_match))
                    except (NoSuchElementException, ValueError):
                        pass
                    
                    # Extract title
                    try:
                        title_elem = review_elem.find_element(By.CSS_SELECTOR, "[data-hook='review-title'] span")
                        review.title = title_elem.text.strip()
                    except NoSuchElementException:
                        pass
                    
                    # Extract content
                    try:
                        content_elem = review_elem.find_element(By.CSS_SELECTOR, "[data-hook='review-body'] span")
                        review.content = content_elem.text.strip()
                    except NoSuchElementException:
                        pass
                    
                    # Extract reviewer name
                    try:
                        name_elem = review_elem.find_element(By.CSS_SELECTOR, ".a-profile-name")
                        review.reviewer_name = name_elem.text.strip()
                    except NoSuchElementException:
                        pass
                    
                    # Extract date
                    try:
                        date_elem = review_elem.find_element(By.CSS_SELECTOR, "[data-hook='review-date']")
                        review.review_date = date_elem.text.strip()
                    except NoSuchElementException:
                        pass
                    
                    # Check verified purchase
                    try:
                        review_elem.find_element(By.CSS_SELECTOR, "[data-hook='avp-badge']")
                        review.verified_purchase = True
                    except NoSuchElementException:
                        review.verified_purchase = False
                    
                    # Extract helpful votes
                    try:
                        helpful_elem = review_elem.find_element(By.CSS_SELECTOR, "[data-hook='helpful-vote-statement']")
                        helpful_text = helpful_elem.text
                        if 'people found this helpful' in helpful_text:
                            review.helpful_votes = helpful_text.split()[0]
                        elif 'One person found this helpful' in helpful_text:
                            review.helpful_votes = "1"
                    except NoSuchElementException:
                        pass
                    
                    # Only add if we have meaningful content
                    if review.content and len(review.content) > 10:
                        reviews.append(review)
                        
                except Exception as e:
                    print(f" Error parsing review {i}: {e}")
                    continue
                    
        except TimeoutException:
            print(" Timeout waiting for reviews to load")
        except Exception as e:
            print(f" Error parsing reviews: {e}")
        
        return reviews
    
    def export_to_csv(self, reviews: List[Review], filename: str) -> None:
        """Export reviews to CSV."""
        if not reviews:
            print(" No reviews to export")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['asin', 'rating', 'title', 'content', 'reviewer_name', 
                         'review_date', 'verified_purchase', 'helpful_votes', 'review_id']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for review in reviews:
                writer.writerow(asdict(review))
        
        print(f" Exported {len(reviews)} reviews to {filename}")
    
    def close(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
            print(" Browser closed")

def main():
    """Command line interface."""
    print(" Starting Selenium Amazon Review Scraper...")
    
    parser = argparse.ArgumentParser(description='Selenium Amazon Review Scraper')
    parser.add_argument('asin', help='Amazon ASIN to scrape')
    parser.add_argument('--email', help='Amazon account email')
    parser.add_argument('--password', help='Amazon account password')
    parser.add_argument('--domain', default='com', help='Amazon domain (default: com)')
    parser.add_argument('--max-pages', type=int, default=3, help='Maximum pages to scrape')
    parser.add_argument('--output-csv', help='Output CSV filename')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode with pauses and detailed output')
    parser.add_argument('--no-login', action='store_true', help='Skip login attempt')
    
    args = parser.parse_args()
    print(f"  Arguments: ASIN={args.asin}, Email={args.email}, Domain={args.domain}")
    
    # Create scraper
    print("  Creating scraper instance...")
    
    # If debug mode is enabled, force non-headless
    headless_mode = args.headless and not args.debug
    
    scraper = SeleniumAmazonScraper(
        email=args.email or "",
        password=args.password or "",
        domain=args.domain,
        headless=headless_mode
    )
    
    # Enable debug mode if requested
    if args.debug:
        scraper.debug_mode = True
        print(" DEBUG MODE ENABLED - Browser will be visible with pauses")
    
    try:
        # Attempt login if credentials provided
        login_success = False
        if not args.no_login and args.email and args.password:
            print(" Attempting login...")
            login_success = scraper.login()
            if not login_success:
                print("   Login failed, continuing without login...")
        elif not args.no_login:
            print(" No credentials provided, scraping without login...")
        
        # Scrape reviews
        print(" Starting review scraping...")
        reviews = scraper.scrape_reviews(args.asin, args.max_pages)
        
        if not reviews:
            print(" No reviews found")
            if not login_success:
                print(" This might be because Amazon requires login to view reviews")
            return
        
        # Export results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = args.output_csv or f"selenium_reviews_{args.asin}_{timestamp}.csv"
        
        scraper.export_to_csv(reviews, csv_filename)
        
        print(f"\n Scraping completed!")
        print(f" Found {len(reviews)} reviews")
        print(f" File: {csv_filename}")
        
        if login_success:
            print(" Login was successful")
        else:
            print(" Login failed or was skipped")
    
    except Exception as e:
        print(f" Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print(" Closing browser...")
        scraper.close()

if __name__ == "__main__":
    main()