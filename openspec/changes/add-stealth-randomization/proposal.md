# Proposal: Add Stealth Randomization

## Change ID
`add-stealth-randomization`

## Overview
Add multi-layered randomization to the Shopee monitoring bot to avoid detection as an automated scraper. The current implementation uses fixed timing intervals and predictable patterns that could trigger Shopee's anti-bot systems. This change introduces human-like variance in timing, ordering, and behavior.

## Problem Statement
The current bot exhibits robotic patterns that increase detection risk:
- Fixed 30-minute check intervals (clock-like precision)
- Products checked in same order every cycle
- Identical 8-second page load waits
- No variance in inter-product delays
- Predictable, repetitive behavior

These patterns become more visible at higher check frequencies (e.g., 5-10 minutes), making the bot vulnerable to blocking, session invalidation, or account restrictions.

## Goals
1. Reduce bot detection risk through human-like randomization
2. Enable faster check frequencies (10-15 min) without increased detection risk
3. Make all randomization parameters configurable for user tuning
4. Maintain core monitoring functionality and reliability
5. Preserve notification accuracy and state tracking

## Non-Goals
- Implementing CAPTCHA solving
- Adding proxy rotation or IP management
- Browser fingerprint randomization (Camoufox handles this)
- Changing the core scraping approach

## Proposed Solution

### Four-Layer Randomization Strategy

**Layer 1: Schedule Interval Jitter**
- Add ±40% variance to base check interval
- Example: 12-min base → random 7-17 minute intervals
- Breaks clock-like pattern visible to anti-bot systems

**Layer 2: Inter-Product Delays**
- Add 2-8 second random delays between checking products in same cycle
- Mimics human browsing speed variance
- Prevents machine-perfect timing between requests

**Layer 3: Product Order Shuffling**
- Randomly shuffle product check order each cycle
- Makes access patterns less predictable
- Optional toggle for users who need consistent ordering

**Layer 4: Page Load Wait Variance**
- Randomize JavaScript render wait time (6-12 seconds vs fixed 8)
- Simulates varying network/browser performance
- Maintains minimum safe wait for content loading

**Optional: Random Browsing**
- 15% probability of visiting 1-2 additional random products
- Makes behavior look more organic/exploratory
- Can be disabled for minimal cycles

## Implementation Approach

### New Components
- **Stealth Configuration Module**: Centralized config for all randomization parameters
- **Random Timing Utilities**: Helper functions for generating random delays
- **Adaptive Scheduler**: Modified scheduler supporting dynamic intervals

### Modified Components
- **Scheduler Service**: Switch from fixed IntervalTrigger to dynamic scheduling
- **Monitor Service**: Add product shuffling and inter-product delays
- **Browser Client**: Accept randomized page load wait times
- **Configuration**: Add stealth_randomization config section

### Configuration Schema
```python
class StealthConfig:
    enabled: bool = True
    base_interval_minutes: int = 20
    interval_jitter_percent: int = 40  # ±40%
    inter_product_delay_min: int = 2   # seconds
    inter_product_delay_max: int = 8   # seconds
    page_load_wait_min: int = 6        # seconds
    page_load_wait_max: int = 12       # seconds
    shuffle_product_order: bool = True
    random_browse_enabled: bool = False
    random_browse_probability: float = 0.15
```

## Affected Capabilities
- **monitoring-service**: Add shuffling and inter-product delays
- **scheduler-service**: Dynamic interval scheduling
- **browser-client**: Variable page load waits
- **configuration**: New stealth settings section

## Risks & Mitigation

### Risk: Too much delay reduces responsiveness
**Mitigation**: Conservative defaults (12-min base), allow aggressive tuning via config

### Risk: Randomization breaks state tracking
**Mitigation**: Product IDs remain stable, shuffling only affects check order not identity

### Risk: Insufficient randomization still gets detected
**Mitigation**: Multi-layered approach, user can increase variance if needed

### Risk: Configuration complexity
**Mitigation**: Sensible defaults work out-of-box, advanced users can tune

## Success Metrics
- Bot runs for 7+ days without session invalidation or blocking
- Products checked successfully with randomized timing
- No degradation in notification accuracy
- Configurable intervals from conservative (15-20 min) to aggressive (8-10 min)

## Open Questions
1. Should random browsing be enabled by default or opt-in?
2. What's the optimal default base interval for most users?
3. Should we add logging to show actual delays used for monitoring?

## Dependencies
- Existing monitoring, scheduler, and browser client modules
- No new external dependencies required

## Timeline Estimate
- Design & spec: 1 hour
- Implementation: 3-4 hours
- Testing & validation: 2 hours
- Total: ~6-7 hours
