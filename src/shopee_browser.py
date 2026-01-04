"""Browser-based Shopee client using Camoufox to evade detection."""
import logging
import re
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
        self.playwright = None
        self.context = None
        self.page = None
        
    def _ensure_browser(self):
        """Ensure browser is initialized."""
        if self.playwright is None:
            logger.info("Starting Camoufox browser with persistent session...")
            logger.info("Browser will stay open to avoid security alerts from Shopee")
            
            # Get Camoufox launch options
            options = launch_options(
                headless=True,  # Run in background
                humanize=True,
                geoip=True,
            )
            
            # Start Playwright and launch persistent context
            self.playwright = sync_playwright().start()
            self.context = self.playwright.firefox.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                **options
            )
            self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
            self.page.set_default_timeout(self.timeout)
            logger.info("Browser initialized - will remain open until bot stops")
    
    def get_product_details(self, shop_id: str, item_id: str) -> ProductData:
        """
        Fetch product details using browser automation.
        
        Args:
            shop_id: Shopee shop ID
            item_id: Product item ID
            
        Returns:
            ProductData with stock information
            
        Raises:
            ProductNotFoundError: Product doesn't exist
            ShopeeAPIError: Failed to fetch product
        """
        self._ensure_browser()
        
        # Build product URL - Shopee format: /product-name-i.shopid.itemid
        product_url = f"{self.base_url}/product-i.{shop_id}.{item_id}"
        
        try:
            logger.debug(f"Navigating to {product_url}")
            
            # Navigate to product page
            response = self.page.goto(product_url, wait_until="networkidle")
            
            if response.status == 404:
                raise ProductNotFoundError(f"Product not found: {item_id}")
            
            if response.status >= 400:
                raise ShopeeAPIError(f"HTTP {response.status}")
            
            # Wait for product content to load
            self.page.wait_for_selector('[data-testid="pdp-product-title"]', timeout=10000)
            
            # Get page content
            html = self.page.content()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(html, 'lxml')
            
            # Extract product name
            name_elem = soup.find(attrs={'data-testid': 'pdp-product-title'})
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
        if self.page:
            try:
                # Navigate to blank page to release memory
                self.page.goto("about:blank", wait_until="domcontentloaded")
                logger.debug("Browser cleanup: navigated to blank page")
            except Exception as e:
                logger.warning(f"Browser cleanup error: {e}")
    
    def restart(self):
        """Restart browser to clear all accumulated memory."""
        logger.info("Restarting browser for memory cleanup...")
        old_playwright = self.playwright
        try:
            self.close()
            self._ensure_browser()
            logger.info("Browser restarted successfully")
        except Exception as e:
            logger.error(f"Browser restart failed: {e}")
            # Try to restore if restart failed
            if old_playwright is None and self.playwright is None:
                self._ensure_browser()
    
    def close(self):
        """Close browser."""
        if self.context:
            logger.info("Closing browser...")
            try:
                self.context.close()
                self.playwright.stop()
            except Exception as e:
                logger.error(f"Error closing browser: {e}")
            finally:
                self.context = None
                self.playwright = None
                self.page = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
