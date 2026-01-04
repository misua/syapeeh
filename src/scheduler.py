"""Scheduler service for periodic monitoring."""
import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from typing import Callable
import signal
import sys


logger = logging.getLogger(__name__)


class SchedulerService:
    """Service for scheduling periodic product checks."""
    
    def __init__(self, check_interval_minutes: int, check_callback: Callable):
        self.check_interval_minutes = check_interval_minutes
        self.check_callback = check_callback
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
    
    def _job_wrapper(self):
        """Wrapper for the monitoring job with error handling."""
        try:
            logger.debug("Executing scheduled monitoring check")
            self.check_callback()
        except Exception as e:
            logger.error(f"Error in scheduled job: {e}", exc_info=True)
    
    def start(self):
        """Start the scheduler."""
        logger.info(
            f"Starting scheduler with {self.check_interval_minutes} minute interval"
        )
        
        # Add the monitoring job
        self.scheduler.add_job(
            self._job_wrapper,
            trigger=IntervalTrigger(minutes=self.check_interval_minutes),
            id="monitor_job",
            name="Product Availability Check",
            replace_existing=True
        )
        
        # Run immediately on startup
        logger.info("Running initial check on startup...")
        self._job_wrapper()
        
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
