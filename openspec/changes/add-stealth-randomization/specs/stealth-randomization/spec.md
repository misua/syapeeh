# Capability: Stealth Randomization

## Overview
The stealth randomization capability adds human-like variance to bot behavior across multiple layers to avoid detection by Shopee's anti-bot systems. This includes randomized scheduling, inter-action delays, order shuffling, and optional random browsing patterns.

## ADDED Requirements

### Requirement: The system SHALL provide configurable randomization parameters
The system SHALL allow users to configure all randomization behavior through environment variables, enabling tuning based on risk tolerance and monitoring urgency.

#### Scenario: User configures conservative stealth settings
**Given** the user sets environment variables:
```
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=20
STEALTH_INTERVAL_JITTER_PERCENT=40
```
**When** the configuration is loaded
**Then** the system SHALL apply these values to randomization calculations
**And** the effective interval range SHALL be 12-28 minutes

#### Scenario: User disables stealth randomization
**Given** the user sets `STEALTH_ENABLED=false`
**When** the bot runs
**Then** the system SHALL use fixed intervals from `CHECK_INTERVAL_MINUTES`
**And** no randomization SHALL be applied to any timing

#### Scenario: User provides invalid configuration values
**Given** the user sets `STEALTH_BASE_INTERVAL_MINUTES=200`
**When** configuration validation runs
**Then** the system SHALL reject the configuration
**And** SHALL provide a clear error message indicating the valid range

### Requirement: The system SHALL randomize check intervals with configurable jitter
The scheduler SHALL vary the time between monitoring cycles to break predictable patterns, using a configurable base interval and jitter percentage.

#### Scenario: Scheduler calculates random interval with 40% jitter
**Given** base interval is 20 minutes
**And** jitter percent is 40
**When** the next check interval is calculated
**Then** the interval SHALL be between 12 and 28 minutes (inclusive)
**And** SHALL use uniform random distribution

#### Scenario: Scheduler logs the actual next run time
**Given** the next interval is calculated as 17.5 minutes
**When** the job completes
**Then** the system SHALL log "Next check scheduled in 17.5 minutes at HH:MM"
**And** SHALL schedule the job for exactly that time

#### Scenario: Multiple consecutive intervals vary
**Given** the bot runs 10 monitoring cycles
**When** intervals are recorded
**Then** no two consecutive intervals SHALL be identical
**And** all intervals SHALL fall within the configured range

### Requirement: The system SHALL add random delays between product checks
When checking multiple products in a single cycle, the system SHALL introduce random pauses between each check to simulate human browsing speed variance.

#### Scenario: Bot adds delay between product checks
**Given** inter-product delay range is 2-8 seconds
**And** the bot is checking 5 products
**When** the first product check completes
**Then** the system SHALL wait a random duration between 2-8 seconds
**And** SHALL log the delay duration at debug level

#### Scenario: No delay added after last product
**Given** the bot is checking 5 products
**When** the 5th product check completes
**Then** no delay SHALL be added
**And** the monitoring cycle SHALL complete immediately

#### Scenario: Delays are skipped when stealth disabled
**Given** `STEALTH_ENABLED=false`
**When** checking multiple products
**Then** no inter-product delays SHALL be added
**And** products SHALL be checked immediately in sequence

### Requirement: The system SHALL optionally shuffle product check order
The system SHALL be able to randomize the order in which products are checked to avoid predictable access patterns, while maintaining product identity for state tracking.

#### Scenario: Products checked in random order
**Given** products are configured as [A, B, C, D, E]
**And** `STEALTH_SHUFFLE_PRODUCT_ORDER=true`
**When** a monitoring cycle starts
**Then** products SHALL be checked in a randomized order
**And** all products SHALL still be checked exactly once

#### Scenario: Product state tracking unaffected by shuffle
**Given** product A was previously unavailable
**And** product order is shuffled
**When** product A is checked (in new position)
**Then** the system SHALL correctly retrieve A's previous state
**And** SHALL detect if availability changed

#### Scenario: Shuffling disabled preserves original order
**Given** `STEALTH_SHUFFLE_PRODUCT_ORDER=false`
**When** a monitoring cycle starts
**Then** products SHALL be checked in configuration file order
**And** order SHALL be identical across all cycles

### Requirement: The system SHALL randomize page load wait times
To simulate varying network and browser performance, the system SHALL use randomized wait times for JavaScript rendering instead of fixed delays.

#### Scenario: Browser waits random duration for page load
**Given** page load wait range is 6-12 seconds
**When** navigating to a product page
**Then** the system SHALL wait between 6-12 seconds for rendering
**And** SHALL use a different duration for each page

#### Scenario: Minimum wait time ensures content loads
**Given** page load wait range is 6-12 seconds
**When** a product page is requested
**Then** the system SHALL wait at least 6 seconds
**And** SHALL NOT fail due to premature scraping

#### Scenario: Wait time is logged for debugging
**Given** page load wait is calculated as 9.2 seconds
**When** fetching product details
**Then** the system SHALL log "Waiting 9.2s for page rendering" at debug level

### Requirement: The system SHALL optionally perform random browsing behavior
To further mimic human behavior, the system SHALL occasionally visit additional random product pages beyond the monitored set, without affecting monitoring state or notifications.

#### Scenario: Random browsing triggered based on probability
**Given** `STEALTH_RANDOM_BROWSE_ENABLED=true`
**And** `STEALTH_RANDOM_BROWSE_PROBABILITY=0.15`
**When** 100 monitoring cycles complete
**Then** approximately 15 cycles SHALL include random browsing
**And** the actual count SHALL be within ±5 of expected (10-20)

#### Scenario: Random browsing does not affect monitoring
**Given** random browsing is triggered
**When** additional products are visited
**Then** these products SHALL NOT be added to monitoring state
**And** SHALL NOT generate availability notifications
**And** SHALL NOT count toward monitoring cycle statistics

#### Scenario: Random browsing is disabled by default
**Given** no stealth configuration is provided
**When** the bot runs
**Then** random browsing SHALL NOT occur
**And** only configured products SHALL be visited

### Requirement: The system SHALL maintain backward compatibility with fixed-interval operation
Users who prefer predictable timing or want to disable stealth features SHALL be able to do so without code changes, falling back to original behavior.

#### Scenario: Bot operates with fixed intervals when stealth disabled
**Given** `STEALTH_ENABLED=false`
**And** `CHECK_INTERVAL_MINUTES=30`
**When** the bot runs
**Then** checks SHALL occur exactly every 30 minutes
**And** no randomization SHALL be applied

#### Scenario: Missing stealth configuration uses safe defaults
**Given** no `STEALTH_*` environment variables are set
**When** configuration loads
**Then** stealth SHALL be enabled with conservative defaults
**And** the system SHALL log the active configuration

### Requirement: The system SHALL log randomization behavior for monitoring and debugging
All randomized timing decisions SHALL be logged to allow users to verify behavior, diagnose issues, and tune configuration.

#### Scenario: Actual delays are logged
**Given** randomization is active
**When** any delay is applied
**Then** the system SHALL log the actual duration used
**And** SHALL include context (interval, inter-product, page load)

#### Scenario: Configuration is logged at startup
**Given** stealth configuration is loaded
**When** the bot initializes
**Then** the system SHALL log all active stealth parameters
**And** SHALL indicate if stealth is enabled or disabled

## Relationships
- **Depends on**: `monitoring-service` (for product checking orchestration)
- **Depends on**: `scheduler-service` (for timing control)
- **Depends on**: `browser-client` (for page interaction timing)
- **Enhances**: `product-monitoring` (reduces detection risk)

## Success Criteria
- All randomization parameters configurable via environment variables
- Delays stay within configured bounds (100% of samples)
- Product check success rate ≥ 95% (unchanged from baseline)
- No Shopee security alerts during 7-day test period
- Backward compatible (fixed-interval mode works when disabled)
- Logs show varying intervals and delays as expected
