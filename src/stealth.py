"""Stealth randomization utilities for avoiding bot detection."""
import random
import logging

logger = logging.getLogger(__name__)


def get_random_interval(base_minutes: int, jitter_percent: int) -> int:
    """
    Calculate a randomized check interval with jitter.
    
    Applies percentage-based variance to the base interval to create
    unpredictable timing patterns that mimic human behavior.
    
    Args:
        base_minutes: Base interval in minutes (e.g., 20)
        jitter_percent: Percentage variance to apply (e.g., 40 for ±40%)
    
    Returns:
        Randomized interval in minutes within the jitter range
        
    Examples:
        >>> get_random_interval(20, 40)  # Returns value between 12-28 minutes
        >>> get_random_interval(15, 30)  # Returns value between 10.5-19.5 minutes
    """
    if jitter_percent < 0 or jitter_percent > 100:
        logger.warning(f"Invalid jitter_percent {jitter_percent}, using 0")
        jitter_percent = 0
    
    # Calculate jitter range
    jitter_amount = base_minutes * (jitter_percent / 100.0)
    min_interval = base_minutes - jitter_amount
    max_interval = base_minutes + jitter_amount
    
    # Generate random value with uniform distribution
    interval = random.uniform(min_interval, max_interval)
    
    # Round to 1 decimal place for readability
    return round(interval, 1)


def get_random_delay(min_seconds: float, max_seconds: float) -> float:
    """
    Generate a random delay between min and max seconds.
    
    Used for inter-product delays and page load wait times to simulate
    varying human browsing speeds and network conditions.
    
    Args:
        min_seconds: Minimum delay in seconds (e.g., 2.0)
        max_seconds: Maximum delay in seconds (e.g., 8.0)
    
    Returns:
        Random delay in seconds within the specified range
        
    Examples:
        >>> get_random_delay(2.0, 8.0)  # Returns value between 2-8 seconds
        >>> get_random_delay(6.0, 12.0)  # Returns value between 6-12 seconds
    """
    if min_seconds > max_seconds:
        logger.warning(f"min_seconds ({min_seconds}) > max_seconds ({max_seconds}), swapping")
        min_seconds, max_seconds = max_seconds, min_seconds
    
    if min_seconds < 0:
        logger.warning(f"Negative min_seconds {min_seconds}, using 0")
        min_seconds = 0
    
    # Generate random value with uniform distribution
    delay = random.uniform(min_seconds, max_seconds)
    
    # Round to 1 decimal place for readability
    return round(delay, 1)


def should_random_browse(probability: float) -> bool:
    """
    Determine if random browsing should occur based on probability.
    
    Makes a weighted random decision to trigger random browsing behavior,
    simulating occasional human exploration beyond the monitored products.
    
    Args:
        probability: Probability of random browsing (0.0-1.0, e.g., 0.15 for 15%)
    
    Returns:
        True if random browsing should occur, False otherwise
        
    Examples:
        >>> should_random_browse(0.15)  # 15% chance of returning True
        >>> should_random_browse(0.0)   # Always returns False
        >>> should_random_browse(1.0)   # Always returns True
    """
    if probability < 0.0 or probability > 1.0:
        logger.warning(f"Invalid probability {probability}, must be between 0.0 and 1.0")
        probability = max(0.0, min(1.0, probability))
    
    return random.random() < probability
