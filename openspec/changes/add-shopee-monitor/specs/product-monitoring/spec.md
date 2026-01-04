# Capability: Product Monitoring

**Change:** `add-shopee-monitor`  
**Type:** New Capability

## ADDED Requirements

### Requirement: Scheduled Product Availability Checks SHALL be performed

The system SHALL perform automated checks of configured Shopee products at regular intervals to detect availability changes.

#### Scenario: Periodic monitoring execution
**Given** the monitoring bot is running  
**And** the check interval is configured to 30 minutes  
**When** the scheduler triggers a monitoring cycle  
**Then** the system shall check all configured products sequentially  
**And** complete the cycle within 5 minutes for up to 20 products

#### Scenario: Graceful startup
**Given** the monitoring bot has been offline  
**When** the bot starts up  
**Then** the system shall perform an immediate check of all products  
**And** detect any state changes that occurred during downtime  
**And** send notifications for products that became available

#### Scenario: Graceful shutdown
**Given** the monitoring bot is running  
**And** a shutdown signal is received  
**When** a product check is in progress  
**Then** the system shall allow the current check to complete  
**And** save the final state before terminating

---

### Requirement: Stock Status Detection SHALL be accurate

The system SHALL accurately determine product availability by analyzing Shopee product data.

#### Scenario: Single variant product in stock
**Given** a product has no model variants  
**And** the product `stock` field is greater than 0  
**When** the system checks availability  
**Then** the product status shall be "available"

#### Scenario: Single variant product sold out
**Given** a product has no model variants  
**And** the product `stock` field equals 0  
**When** the system checks availability  
**Then** the product status shall be "sold_out"

#### Scenario: Multi-variant product with available stock
**Given** a product has multiple model variants  
**And** at least one variant has `stock` greater than 0  
**When** the system checks availability  
**Then** the product status shall be "available"

#### Scenario: Multi-variant product completely sold out
**Given** a product has multiple model variants  
**And** all variants have `stock` equal to 0  
**And** the main product `stock` field equals 0  
**When** the system checks availability  
**Then** the product status shall be "sold_out"

---

### Requirement: State Change Detection SHALL identify availability transitions

The system SHALL track product availability states over time and identify when products transition from sold out to available.

#### Scenario: Detect restocking
**Given** a product was previously "sold_out"  
**And** the state is persisted in the state store  
**When** the system performs a check  
**And** the product is now "available"  
**Then** the system shall detect a state change  
**And** trigger a notification  
**And** update the state store with the new status

#### Scenario: Ignore unchanged status
**Given** a product was previously "sold_out"  
**When** the system performs a check  
**And** the product is still "sold_out"  
**Then** the system shall not trigger a notification  
**And** update only the `last_check` timestamp

#### Scenario: Handle new product configuration
**Given** a product is added to the configuration  
**And** no previous state exists for this product  
**When** the system performs the first check  
**Then** the system shall create an initial state entry  
**And** not send a notification (avoid false positives on startup)

---

### Requirement: Product Configuration Management SHALL load from JSON

The system SHALL load product configurations from an external JSON file to determine which products to monitor.

#### Scenario: Load valid configuration
**Given** a products.json file exists  
**And** contains valid product entries with `item_id`, `name`, and `slug`  
**When** the system starts up  
**Then** all configured products shall be loaded into memory  
**And** monitoring shall begin for each product

#### Scenario: Handle missing configuration file
**Given** the products.json file does not exist  
**When** the system starts up  
**Then** the system shall log an error  
**And** terminate with a non-zero exit code

#### Scenario: Validate configuration schema
**Given** a products.json file exists  
**And** a product entry is missing the required `item_id` field  
**When** the system starts up  
**Then** the system shall log a validation error  
**And** skip the invalid product  
**And** continue monitoring valid products

---

### Requirement: Error Handling and Resilience SHALL continue monitoring

The system SHALL handle errors gracefully and continue monitoring despite individual product check failures.

#### Scenario: Continue monitoring after API failure
**Given** monitoring is checking 5 products  
**And** the API request for product 2 fails with a network error  
**When** the monitoring cycle continues  
**Then** the system shall log the error for product 2  
**And** continue checking products 3, 4, and 5  
**And** not send error notifications to the user

#### Scenario: Retry transient failures
**Given** an API request fails with a timeout error  
**When** the retry logic is triggered  
**Then** the system shall retry up to 3 times  
**And** use exponential backoff (2s, 4s, 8s)  
**And** proceed to the next product if all retries fail

#### Scenario: Handle rate limiting
**Given** Shopee API returns a 429 (Too Many Requests) response  
**When** the system receives this response  
**Then** the system shall wait for the time specified in `Retry-After` header  
**Or** wait 60 seconds if no header is present  
**And** retry the request once  
**And** skip the product if rate limit persists

---

### Requirement: Monitoring Observability SHALL provide structured logging

The system SHALL provide structured logging to enable debugging and monitoring of bot operations.

#### Scenario: Log monitoring cycle start
**Given** the scheduler triggers a monitoring cycle  
**When** the cycle begins  
**Then** the system shall log an INFO message with timestamp and product count

#### Scenario: Log state transitions
**Given** a product changes from "sold_out" to "available"  
**When** the state change is detected  
**Then** the system shall log an INFO message with product details  
**And** include previous status, new status, and timestamp

#### Scenario: Log errors with context
**Given** an API request fails  
**When** the error is caught  
**Then** the system shall log an ERROR message  
**And** include product identifier, error type, and error message  
**And** not include sensitive information like API keys
