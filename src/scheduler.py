"""Scheduler service for periodic monitoring."""
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.blocking import BlockingScheduler
from typing import Callable, Optional
import signal
import sys

from .config import StealthConfig
from .stealth import get_random_interval


logger = logging.getLogger(__name__)


class SchedulerService:
    """Service for scheduling periodic product checks."""
    
    def __init__(self, check_interval_minutes: int, check_callback: Callable, stealth_config: Optional[StealthConfig] = None):
        self.base_interval_minutes = check_interval_minutes
        self.check_callback = check_callback
        self.stealth_config = stealth_config
        self.scheduler = BlockingScheduler()
        self._setup_signal_handlers()
        
    def _setup_signal_handlers(self):
        """Setup graceful shutdown handlers."""
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        
    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()
        sys.exit(0)
    
    def _calculate_next_interval(self) -> float:
        """Calculate the next check interval with optional randomization."""
        if self.stealth_config and self.stealth_config.enabled:
            interval = get_random_interval(
                self.stealth_config.base_interval_minutes,
                self.stealth_config.interval_jitter_percent
            )
            logger.debug(f"Randomized interval: {interval} minutes")
            return interval
        else:
            return self.base_interval_minutes
    
    def _schedule_next_run(self):
        """Schedule the next monitoring run with randomized interval."""
        interval_minutes = self._calculate_next_interval()
        next_run = datetime.now() + timedelta(minutes=interval_minutes)
        
        logger.info(f"Next check scheduled in {interval_minutes} minutes at {next_run.strftime('%H:%M:%S')}")
        
        self.scheduler.add_job(
            self._job_wrapper,
            'date',
            run_date=next_run,
            id="monitor_job",
            name="Product Availability Check",
            replace_existing=True
        )
    
    def _job_wrapper(self):
        """Wrapper for the monitoring job with error handling."""
        try:
            logger.debug("Executing scheduled monitoring check")
            self.check_callback()
        except Exception as e:
            logger.error(f"Error in scheduled job: {e}", exc_info=True)
        finally:
            # Schedule next run after this one completes
            self._schedule_next_run()
    
    def start(self):
        """Start the scheduler."""
        if self.stealth_config and self.stealth_config.enabled:
            logger.info(
                f"Starting scheduler with randomization (base: {self.stealth_config.base_interval_minutes} min, "
                f"jitter: ±{self.stealth_config.interval_jitter_percent}%)"
            )
        else:
            logger.info(
                f"Starting scheduler with fixed {self.base_interval_minutes} minute interval"
            )
        
        # Run immediately on startup
        logger.info("Running initial check on startup...")
        self.check_callback()
        
        # Schedule next run
        self._schedule_next_run()
        
        # Start scheduler (blocking)
        try:
            logger.info("Scheduler started, waiting for next interval...")
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Scheduler stopped by user")
    
    def stop(self):
        """Stop the scheduler gracefully."""
        if self.scheduler.running:
            logger.info("Stopping scheduler...")
            self.scheduler.shutdown(wait=True)
            logger.info("Scheduler stopped")
