"""Main application entry point."""
import logging
import sys
from pathlib import Path

from .config import AppConfig
from .shopee_browser import ShopeeBrowserClient
from .state_store import StateStore
from .notification import EmailNotificationService
from .monitor import MonitorService
from .scheduler import SchedulerService
from . import __version__


def setup_logging(log_level: str):
    """Configure logging."""
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def validate_configuration(config: AppConfig):
    """Validate critical configuration."""
    logger = logging.getLogger(__name__)
    
    # Check products config file exists
    if not Path(config.monitoring.products_config_path).exists():
        logger.error(f"Products configuration file not found: {config.monitoring.products_config_path}")
        sys.exit(1)
    
    # Validate SMTP credentials are set
    if not config.smtp.smtp_user or not config.smtp.smtp_password:
        logger.error("SMTP credentials not configured. Please set SMTP_USER and SMTP_PASSWORD")
        sys.exit(1)
    
    if not config.smtp.notification_email:
        logger.error("Notification email not configured. Please set NOTIFICATION_EMAIL")
        sys.exit(1)


def main():
    """Main application entry point."""
    # Load configuration
    try:
        config = AppConfig.load()
    except Exception as e:
        print(f"Failed to load configuration: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Setup logging
    setup_logging(config.monitoring.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info(f"Shopee Product Monitor v{__version__}")
    logger.info("=" * 60)
    logger.info(f"Shop ID: {config.monitoring.shop_id}")
    logger.info(f"Check interval: {config.monitoring.check_interval_minutes} minutes")
    logger.info(f"Products config: {config.monitoring.products_config_path}")
    logger.info(f"State file: {config.monitoring.state_file_path}")
    
    # Log stealth configuration
    if config.stealth.enabled:
        logger.info(f"Stealth mode: ENABLED (base: {config.stealth.base_interval_minutes}min, jitter: ±{config.stealth.interval_jitter_percent}%)")
    else:
        logger.info("Stealth mode: DISABLED (fixed intervals)")
    
    logger.info("=" * 60)
    
    # Validate configuration
    validate_configuration(config)
    
    try:
        # Initialize services
        logger.info("Initializing services...")
        
        shopee_client = ShopeeBrowserClient(
            base_url=config.api.shopee_base_url,
            timeout=config.api.api_timeout_seconds
        )
        
        state_store = StateStore(config.monitoring.state_file_path)
        
        notification_service = EmailNotificationService(
            smtp_host=config.smtp.smtp_host,
            smtp_port=config.smtp.smtp_port,
            smtp_user=config.smtp.smtp_user,
            smtp_password=config.smtp.smtp_password,
            notification_email=config.smtp.notification_email
        )
        
        monitor_service = MonitorService(
            shopee_client=shopee_client,
            state_store=state_store,
            notification_service=notification_service,
            shop_id=config.monitoring.shop_id,
            products_config_path=config.monitoring.products_config_path,
            stealth_config=config.stealth
        )
        
        scheduler_service = SchedulerService(
            check_interval_minutes=config.monitoring.check_interval_minutes,
            check_callback=monitor_service.check_all_products,
            stealth_config=config.stealth
        )
        
        logger.info("✅ All services initialized successfully")
        logger.info("")
        
        # Start scheduler (blocking)
        scheduler_service.start()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        if 'shopee_client' in locals():
            shopee_client.close()
        logger.info("Application stopped")


if __name__ == "__main__":
    main()
