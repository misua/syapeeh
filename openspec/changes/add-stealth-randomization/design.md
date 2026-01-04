# Design: Stealth Randomization

## Architecture Overview

The stealth randomization system introduces human-like variance across four layers of the monitoring bot's behavior. The design prioritizes configurability, maintainability, and minimal disruption to existing monitoring logic.

## Component Design

### 1. Stealth Utilities Module (`src/stealth.py`)

**Purpose**: Centralized randomization logic

**Key Functions**:
```python
def get_random_interval(base_minutes: int, jitter_percent: int) -> int:
    """Calculate next check interval with jitter"""
    
def get_random_delay(min_seconds: float, max_seconds: float) -> float:
    """Generate random delay between bounds"""
    
def should_random_browse(probability: float) -> bool:
    """Decide if random browsing should occur"""
```

**Design Rationale**: 
- Separates randomization concerns from business logic
- Easy to test in isolation
- Single source of truth for random timing calculations

### 2. Enhanced Configuration (`src/config.py`)

**New Config Section**:
```python
class StealthConfig(BaseSettings):
    enabled: bool = True
    base_interval_minutes: int = Field(default=20, ge=5, le=60)
    interval_jitter_percent: int = Field(default=40, ge=0, le=100)
    inter_product_delay_min: float = Field(default=2.0, ge=0.5)
    inter_product_delay_max: float = Field(default=8.0, le=30.0)
    page_load_wait_min: float = Field(default=6.0, ge=3.0)
    page_load_wait_max: float = Field(default=12.0, le=30.0)
    shuffle_product_order: bool = True
    random_browse_enabled: bool = False
    random_browse_probability: float = Field(default=0.15, ge=0.0, le=1.0)
    
    model_config = SettingsConfigDict(
        env_prefix="STEALTH_",
        extra="ignore"
    )
```

**Environment Variables**:
- `STEALTH_ENABLED=true`
- `STEALTH_BASE_INTERVAL_MINUTES=12`
- `STEALTH_INTERVAL_JITTER_PERCENT=40`
- etc.

**Design Rationale**:
- Follows existing config pattern (Pydantic BaseSettings)
- Validates ranges at startup
- Backward compatible (stealth can be disabled entirely)

### 3. Adaptive Scheduler (`src/scheduler.py`)

**Current Approach**: Fixed `IntervalTrigger(minutes=N)`

**New Approach**: Dynamic scheduling after each job completion

```python
def _job_wrapper(self):
    """Execute job and schedule next run with random interval"""
    try:
        self.check_callback()
    except Exception as e:
        logger.error(f"Error in scheduled job: {e}", exc_info=True)
    finally:
        # Schedule next run with randomized delay
        if self.stealth_config.enabled:
            next_interval = get_random_interval(
                self.stealth_config.base_interval_minutes,
                self.stealth_config.interval_jitter_percent
            )
        else:
            next_interval = self.base_interval_minutes
            
        next_run = datetime.now() + timedelta(minutes=next_interval)
        logger.info(f"Next check scheduled in {next_interval} minutes at {next_run:%H:%M}")
        
        self.scheduler.add_job(
            self._job_wrapper,
            'date',
            run_date=next_run,
            id='monitor_job',
            replace_existing=True
        )
```

**Design Rationale**:
- Each job schedules its successor with fresh random interval
- Maintains blocking scheduler pattern (no architectural change)
- Logs actual next interval for transparency
- Graceful fallback if stealth disabled

### 4. Enhanced Monitor Service (`src/monitor.py`)

**Product Shuffling**:
```python
def check_all_products(self):
    products = list(self.products.values())
    
    if self.stealth_config and self.stealth_config.shuffle_product_order:
        random.shuffle(products)
        logger.debug("Product check order shuffled")
    
    for i, product in enumerate(products):
        # ... existing check logic ...
        
        # Add inter-product delay (except after last product)
        if i < len(products) - 1 and self.stealth_config:
            delay = get_random_delay(
                self.stealth_config.inter_product_delay_min,
                self.stealth_config.inter_product_delay_max
            )
            logger.debug(f"Waiting {delay:.1f}s before next product")
            time.sleep(delay)
```

**Random Browsing** (optional):
```python
def _maybe_random_browse(self):
    """Occasionally visit random products to appear human"""
    if not self.stealth_config or not self.stealth_config.random_browse_enabled:
        return
        
    if should_random_browse(self.stealth_config.random_browse_probability):
        # Visit 1-2 random products from same shop
        # Don't save state, just browse
        pass
```

**Design Rationale**:
- Product identity unchanged (state tracking unaffected)
- Delays only between products (not before first/after last)
- Random browsing is isolated, doesn't affect monitoring flow
- Can be completely disabled via config

### 5. Browser Client Updates (`src/shopee_browser.py`)

**Variable Page Wait**:
```python
def get_product_details(self, shop_id: str, item_id: str, 
                       wait_time_seconds: Optional[float] = None) -> ProductData:
    # ... navigation code ...
    
    # Use provided wait time or default
    if wait_time_seconds is None:
        wait_time_seconds = 8.0  # fallback default
        
    wait_time_ms = int(wait_time_seconds * 1000)
    self._local.page.wait_for_timeout(wait_time_ms)
    
    # ... rest of scraping logic ...
```

**Monitor passes randomized wait**:
```python
if self.stealth_config:
    wait_time = get_random_delay(
        self.stealth_config.page_load_wait_min,
        self.stealth_config.page_load_wait_max
    )
else:
    wait_time = 8.0

result = self.browser_client.get_product_details(
    shop_id, item_id, wait_time_seconds=wait_time
)
```

**Design Rationale**:
- Browser client remains agnostic to stealth logic
- Wait time injection point allows testing with fixed values
- Backward compatible (defaults to 8s if not provided)

## Data Flow

```
1. Scheduler: Calculate random interval (7-17 min)
   ↓
2. Monitor: Shuffle products, start checking
   ↓
3. For each product:
   a. Monitor: Calculate random page wait (6-12s)
   b. Browser: Navigate, wait randomized time, scrape
   c. Monitor: Calculate random inter-product delay (2-8s)
   d. Monitor: Sleep before next product
   ↓
4. Monitor: Check if random browse triggered (15% chance)
   ↓
5. Scheduler: Schedule next run with new random interval
```

## Configuration Examples

**Conservative (default)**:
```env
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=20
STEALTH_INTERVAL_JITTER_PERCENT=40
# Results in 12-28 minute intervals
```

**Moderate**:
```env
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=15
STEALTH_INTERVAL_JITTER_PERCENT=40
# Results in 9-21 minute intervals
```

**Aggressive**:
```env
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=10
STEALTH_INTERVAL_JITTER_PERCENT=40
STEALTH_INTER_PRODUCT_DELAY_MIN=1.5
STEALTH_INTER_PRODUCT_DELAY_MAX=5.0
# Results in 6-14 minute intervals, faster product checks
```

**Disabled (backward compatible)**:
```env
STEALTH_ENABLED=false
CHECK_INTERVAL_MINUTES=30
# Falls back to original fixed-interval behavior
```

## Trade-offs

### Randomization vs. Responsiveness
- **Trade-off**: More randomization = slower average response to restocks
- **Mitigation**: Configurable, users can tune to their risk tolerance
- **Recommendation**: Start conservative, tighten if no issues after 7 days

### Complexity vs. Maintainability
- **Trade-off**: More config options = more complexity
- **Mitigation**: Sensible defaults, stealth can be completely disabled
- **Documentation**: Clear examples in README for common scenarios

### Predictability vs. Stealth
- **Trade-off**: Random behavior makes debugging harder
- **Mitigation**: Log actual delays used, deterministic when stealth disabled
- **Testing**: Unit tests use fixed random seeds for reproducibility

## Testing Strategy

### Unit Tests
- `test_stealth.py`: Random delay bounds, interval calculations
- `test_config.py`: Validate stealth config constraints
- `test_scheduler.py`: Dynamic scheduling logic
- `test_monitor.py`: Product shuffling doesn't break state

### Integration Tests
- Run monitoring cycle with stealth enabled
- Verify delays are within configured ranges
- Ensure products all get checked despite shuffling
- Confirm notifications still fire correctly

### Manual Validation
- Run bot for 24 hours with logging
- Verify intervals vary as expected (grep logs for "Next check scheduled")
- Monitor Shopee account for security alerts
- Check no degradation in product check success rate

## Migration Path

1. Deploy with `STEALTH_ENABLED=false` (no behavior change)
2. Monitor existing functionality
3. Enable stealth with conservative defaults
4. Monitor for 7 days
5. Gradually tune to more aggressive settings if desired

## Future Enhancements (Out of Scope)
- Mouse movement simulation within pages
- Scroll behavior randomization
- Occasional "idle" periods (no checks for random duration)
- Time-of-day awareness (less active at night)
