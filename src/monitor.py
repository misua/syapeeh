"""Monitor service for orchestrating product availability checks."""
import logging
import json
import random
import time
from pathlib import Path
from typing import List, Optional, Dict

from .config import ProductConfig, StealthConfig
from .shopee_browser import ShopeeBrowserClient, ProductNotFoundError, ShopeeAPIError
from .state_store import StateStore
from .notification import EmailNotificationService
from .stealth import get_random_delay


logger = logging.getLogger(__name__)


class MonitorService:
    """Service for monitoring product availability."""
    
    def __init__(
        self,
        shopee_client: ShopeeBrowserClient,
        state_store: StateStore,
        notification_service: EmailNotificationService,
        shop_id: str,
        products_config_path: str,
        stealth_config: Optional[StealthConfig] = None
    ):
        self.shopee_client = shopee_client
        self.state_store = state_store
        self.notification_service = notification_service
        self.shop_id = shop_id
        self.stealth_config = stealth_config
        self.products = self._load_products(products_config_path)
        self.consecutive_failures = 0
        self.alert_sent = False
        
    def _load_products(self, config_path: str) -> List[ProductConfig]:
        """Load product configurations from JSON file."""
        config_file = Path(config_path)
        
        if not config_file.exists():
            logger.error(f"Products configuration file not found: {config_path}")
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        try:
            with open(config_file, 'r') as f:
                data = json.load(f)
            
            products = []
            for product_data in data.get("products", []):
                product = ProductConfig(
                    item_id=product_data["item_id"],
                    name=product_data["name"],
                    slug=product_data.get("slug", "")
                )
                
                if product.is_valid():
                    products.append(product)
                    logger.info(f"Loaded product: {product.name} (ID: {product.item_id})")
                else:
                    logger.warning(f"Skipping invalid product: {product.name} (ID: {product.item_id})")
            
            if not products:
                logger.error("No valid products found in configuration")
                raise ValueError("No valid products to monitor")
            
            return products
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
        except KeyError as e:
            logger.error(f"Missing required field in configuration: {e}")
            raise
    
    def check_all_products(self):
        """Check availability for all configured products."""
        logger.info(f"Starting monitoring cycle for {len(self.products)} products")
        
        # Shuffle products if stealth enabled
        products_to_check = list(self.products)
        if self.stealth_config and self.stealth_config.enabled and self.stealth_config.shuffle_product_order:
            random.shuffle(products_to_check)
            logger.debug("Product check order shuffled for stealth")
        
        checked = 0
        errors = 0
        notifications_sent = 0
        login_errors = 0
        
        for i, product in enumerate(products_to_check):
            try:
                # Calculate randomized page wait if stealth enabled
                page_wait = None
                if self.stealth_config and self.stealth_config.enabled:
                    page_wait = get_random_delay(
                        self.stealth_config.page_load_wait_min,
                        self.stealth_config.page_load_wait_max
                    )
                
                if self._check_product(product, page_wait_seconds=page_wait):
                    notifications_sent += 1
                checked += 1
                
                # Add inter-product delay (except after last product)
                if i < len(products_to_check) - 1 and self.stealth_config and self.stealth_config.enabled:
                    delay = get_random_delay(
                        self.stealth_config.inter_product_delay_min,
                        self.stealth_config.inter_product_delay_max
                    )
                    logger.debug(f"Waiting {delay}s before next product")
                    time.sleep(delay)
                    
            except Exception as e:
                error_msg = str(e).lower()
                
                # Detect login/session issues
                if any(keyword in error_msg for keyword in ['login', 'session', 'unauthorized', 'forbidden', '403']):
                    login_errors += 1
                    logger.error(f"Possible login issue for {product.name}: {e}")
                else:
                    logger.error(f"Error checking product {product.name}: {e}")
                
                errors += 1
        
        # Check for critical failures
        if checked == 0 and errors == len(self.products):
            # All products failed - critical issue
            self.consecutive_failures += 1
            logger.error(f"⚠️ All products failed to check (failure #{self.consecutive_failures})")
            
            if self.consecutive_failures >= 3 and not self.alert_sent:
                # Send alert after 3 consecutive full failures
                self._send_critical_failure_alert(errors, login_errors)
                self.alert_sent = True
        elif login_errors >= len(self.products) / 2 and not self.alert_sent:
            # More than half failed with login issues
            self._send_login_failure_alert(login_errors)
            self.alert_sent = True
        else:
            # At least some products checked successfully
            if self.consecutive_failures > 0:
                logger.info("✅ Monitoring recovered from previous failures")
                if self.alert_sent:
                    self._send_recovery_notification()
            
            self.consecutive_failures = 0
            self.alert_sent = False
        
        # Close browser after each cycle to prevent profile lock issues
        try:
            self.shopee_client.close()
            logger.debug("Browser closed successfully after monitoring cycle")
        except Exception as e:
            logger.warning(f"Failed to close browser: {e}")
        
        logger.info(
            f"Monitoring cycle complete: {checked} checked, "
            f"{notifications_sent} notifications sent, {errors} errors"
        )
    
    def _check_product(self, product: ProductConfig, page_wait_seconds: Optional[float] = None) -> bool:
        """
        Check a single product and send notification if needed.
        
        Args:
            product: Product configuration to check
            page_wait_seconds: Optional randomized page load wait time
        
        Returns:
            True if notification was sent, False otherwise
        """
        try:
            # Fetch current product data
            logger.debug(f"Checking product: {product.name}")
            product_data = self.shopee_client.get_product_details(
                self.shop_id,
                product.item_id,
                page_load_wait_seconds=page_wait_seconds
            )
            
            # Determine current status
            current_status = "available" if product_data.is_available else "sold_out"
            
            logger.debug(
                f"{product.name}: {current_status} "
                f"(stock: {product_data.total_stock})"
            )
            
            # Update state and check if notification needed
            state_changed = self.state_store.update_product_state(
                shop_id=self.shop_id,
                item_id=product.item_id,
                name=product.name,
                status=current_status
            )
            
            # Send notification if product became available
            if state_changed:
                logger.info(f"🎉 {product.name} is now available! Sending notification...")
                success = self.notification_service.send_availability_notification(
                    product_name=product.name,
                    shop_id=self.shop_id,
                    item_id=product.item_id
                )
                
                if success:
                    logger.info(f"✅ Notification sent for {product.name}")
                    return True
                else:
                    logger.error(f"❌ Failed to send notification for {product.name}")
            
            return False
            
        except ProductNotFoundError:
            logger.error(f"Product not found: {product.name} (ID: {product.item_id})")
            return False
        except ShopeeAPIError as e:
            logger.error(f"API error for {product.name}: {e}")
            return False
    
    def _send_critical_failure_alert(self, total_errors: int, login_errors: int):
        """Send alert for critical monitoring failure."""
        logger.warning("📧 Sending critical failure alert...")
        
        details = f"""The monitoring bot has failed to check ANY products for 3 consecutive cycles.

Total products: {len(self.products)}
Failed checks: {total_errors}
Possible login issues: {login_errors}

This may indicate:
- Shopee session has expired (need to re-login)
- Network connectivity issues
- Shopee API/website changes
- Browser crash or memory issues

Please check the bot immediately!"""
        
        self.notification_service.send_error_notification(
            error_type="Critical Monitoring Failure",
            error_message=f"Failed to check all {len(self.products)} products for 3 consecutive cycles",
            details=details
        )
    
    def _send_login_failure_alert(self, login_errors: int):
        """Send alert for suspected login/session issues."""
        logger.warning("📧 Sending login failure alert...")
        
        details = f"""Multiple products are failing with login/authentication errors.

Products affected: {login_errors}/{len(self.products)}

This usually means your Shopee session has expired.

Action required:
1. Stop the bot
2. Delete the browser_data/ folder
3. Run the bot locally to login again
4. Transfer the new browser_data/ to the server

The bot will continue trying, but notifications may be delayed."""
        
        self.notification_service.send_error_notification(
            error_type="Shopee Login Required",
            error_message=f"{login_errors} products failing with authentication errors",
            details=details
        )
    
    def _send_recovery_notification(self):
        """Send notification that monitoring has recovered."""
        logger.info("📧 Sending recovery notification...")
        
        details = f"""The monitoring bot has recovered from previous failures.

All systems are now operational.
Monitoring will continue normally."""
        
        self.notification_service.send_error_notification(
            error_type="Monitoring Recovered",
            error_message="Bot is now working normally",
            details=details
        )

