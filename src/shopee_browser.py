"""Browser-based Shopee client using Camoufox to evade detection."""
import logging
import re
import threading
from typing import Optional, List
from dataclasses import dataclass
from playwright.sync_api import sync_playwright, BrowserContext
from camoufox import launch_options
from bs4 import BeautifulSoup


logger = logging.getLogger(__name__)


@dataclass
class ProductModel:
    """Product variant/model information."""
    model_id: int
    name: str
    stock: int


@dataclass
class ProductData:
    """Product data from Shopee."""
    item_id: str
    shop_id: str
    name: str
    stock: int
    models: List[ProductModel]
    
    @property
    def total_stock(self) -> int:
        """Calculate total available stock across all variants."""
        if self.models:
            return self.stock + sum(model.stock for model in self.models)
        return self.stock
    
    @property
    def is_available(self) -> bool:
        """Check if product has any stock available."""
        return self.total_stock > 0


class ProductNotFoundError(Exception):
    """Product not found in Shopee."""
    pass


class ShopeeAPIError(Exception):
    """General Shopee API error."""
    pass


class ShopeeBrowserClient:
    """Browser-based client for Shopee using Camoufox."""
    
    def __init__(self, base_url: str = "https://shopee.ph", timeout: int = 30, user_data_dir: str = "./browser_data"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout * 1000  # Convert to milliseconds
        self.user_data_dir = user_data_dir
        self._local = threading.local()
        
    def _ensure_browser(self):
        """Ensure browser is initialized (thread-local)."""
        if not hasattr(self._local, 'playwright') or self._local.playwright is None:
            logger.info("Starting Camoufox browser with persistent session...")
            logger.info("Browser will stay open to avoid security alerts from Shopee")
            
            # Get Camoufox launch options
            options = launch_options(
                headless=True,  # Run in background
                humanize=True,
                geoip=True,
            )
            
            # Start Playwright and launch persistent context
            self._local.playwright = sync_playwright().start()
            self._local.context = self._local.playwright.firefox.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                **options
            )
            self._local.page = self._local.context.pages[0] if self._local.context.pages else self._local.context.new_page()
            self._local.page.set_default_timeout(self.timeout)
            logger.info("Browser initialized - will remain open until bot stops")
    
    def get_product_details(self, shop_id: str, item_id: str, page_load_wait_seconds: float = None) -> ProductData:
        """
        Fetch product details using browser automation.
        
        Args:
            shop_id: Shopee shop ID
            item_id: Product item ID
            page_load_wait_seconds: Optional custom wait time for page load (seconds)
            
        Returns:
            ProductData with stock information
            
        Raises:
            ProductNotFoundError: Product doesn't exist
            ShopeeAPIError: Failed to fetch product
        """
        self._ensure_browser()
        
        # Use provided wait time or default
        if page_load_wait_seconds is None:
            page_load_wait_seconds = 8.0
        
        # Build product URL - Shopee format: /product-name-i.shopid.itemid
        product_url = f"{self.base_url}/product-i.{shop_id}.{item_id}"
        
        try:
            logger.debug(f"Navigating to {product_url}")
            
            # Navigate to product page
            response = self._local.page.goto(product_url, wait_until="domcontentloaded")
            
            if response.status == 404:
                raise ProductNotFoundError(f"Product not found: {item_id}")
            
            if response.status >= 400:
                raise ShopeeAPIError(f"HTTP {response.status}")
            
            # Wait for JavaScript to render the page (Shopee is client-side heavy)
            wait_ms = int(page_load_wait_seconds * 1000)
            logger.debug(f"Waiting {page_load_wait_seconds}s for page rendering")
            self._local.page.wait_for_timeout(wait_ms)
            
            # Try multiple selectors - Shopee might have changed their structure
            product_title_selector = None
            for selector in [
                '[data-testid="pdp-product-title"]',
                'h1.product-name',
                '.page-product__header h1',
                'h1[class*="title"]',
                'h1'
            ]:
                try:
                    self._local.page.wait_for_selector(selector, timeout=2000)
                    product_title_selector = selector
                    logger.info(f"Found product title using selector: {selector}")
                    break
                except:
                    continue
            
            if not product_title_selector:
                logger.error("Could not find product title with any known selector")
                raise ShopeeAPIError("Product page structure unrecognized")
            
            # Get page content
            html = self._local.page.content()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(html, 'lxml')
            
            # Extract product name using the found selector
            name_elem = soup.select_one(product_title_selector)
            product_name = name_elem.get_text(strip=True) if name_elem else "Unknown"
            
            # Check if sold out (look for "Sold Out" button or out of stock message)
            sold_out = False
            
            # Method 1: Check add to cart button
            add_button = soup.find('button', attrs={'class': re.compile(r'add-to-cart|btn-solid-primary')})
            if add_button and ('sold out' in add_button.get_text(strip=True).lower() or 
                               'disabled' in str(add_button.get('class', ''))):
                sold_out = True
            
            # Method 2: Check for explicit sold out message
            if not sold_out:
                sold_out_text = soup.find(string=re.compile(r'sold out|out of stock', re.IGNORECASE))
                if sold_out_text:
                    sold_out = True
            
            # Method 3: Check stock in page data (JSON-LD or script tags)
            stock = 0 if sold_out else 1  # Simplified: 0 = sold out, 1 = available
            
            # Try to find actual stock from page scripts
            scripts = soup.find_all('script')
            for script in scripts:
                script_text = script.string
                if script_text and 'stock' in script_text.lower():
                    # Try to extract stock number
                    stock_match = re.search(r'"stock"\s*:\s*(\d+)', script_text)
                    if stock_match:
                        stock = int(stock_match.group(1))
                        break
            
            logger.info(
                f"Product {product_name}: "
                f"{'SOLD OUT' if sold_out or stock == 0 else 'AVAILABLE'} "
                f"(stock: {stock})"
            )
            
            return ProductData(
                item_id=item_id,
                shop_id=shop_id,
                name=product_name,
                stock=stock,
                models=[]  # Simplified for now
            )
            
        except ProductNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error fetching product {item_id}: {e}")
            raise ShopeeAPIError(f"Failed to fetch product: {e}") from e
    
    def cleanup_after_cycle(self):
        """Clean up browser memory after checking all products."""
        if hasattr(self._local, 'page') and self._local.page:
            try:
                # Navigate to blank page to release memory
                self._local.page.goto("about:blank", wait_until="domcontentloaded")
                logger.debug("Browser cleanup: navigated to blank page")
            except Exception as e:
                logger.warning(f"Browser cleanup error: {e}")
    
    def restart(self):
        """Restart browser to clear all accumulated memory."""
        logger.info("Restarting browser for memory cleanup...")
        had_playwright = hasattr(self._local, 'playwright') and self._local.playwright is not None
        try:
            self.close()
            self._ensure_browser()
            logger.info("Browser restarted successfully")
        except Exception as e:
            logger.error(f"Browser restart failed: {e}")
            # Try to restore if restart failed
            if had_playwright and (not hasattr(self._local, 'playwright') or self._local.playwright is None):
                self._ensure_browser()
    
    def close(self):
        """Close browser and release profile lock."""
        if hasattr(self._local, 'context') and self._local.context:
            logger.info("Closing browser and releasing profile lock...")
            try:
                # Close context first (this also closes the browser for persistent contexts)
                self._local.context.close()
                # Stop playwright
                if hasattr(self._local, 'playwright') and self._local.playwright:
                    self._local.playwright.stop()
            except Exception as e:
                logger.error(f"Error closing browser: {e}")
            finally:
                # Always clear references to allow re-initialization
                self._local.page = None
                self._local.context = None
                self._local.playwright = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
