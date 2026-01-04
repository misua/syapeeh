# Capability: Shopee API Client

**Change:** `add-shopee-monitor`  
**Type:** New Capability

## ADDED Requirements

### Requirement: Product Data Retrieval SHALL fetch from Shopee API

The system SHALL fetch product information from Shopee's public API endpoints to determine stock availability.

#### Scenario: Successful product data fetch
**Given** a valid shop ID (41735247) and item ID (40603676194)  
**When** the client requests product data from Shopee API  
**Then** the system shall make a GET request to `https://shopee.ph/api/v4/item/get`  
**And** include query parameters `shopid` and `itemid`  
**And** receive a JSON response with product details  
**And** parse the response successfully

#### Scenario: Handle product not found
**Given** an item ID that does not exist  
**When** the client requests product data  
**And** Shopee API returns a 404 or error response  
**Then** the system shall raise a `ProductNotFoundError`  
**And** include the item ID and shop ID in the error message

#### Scenario: Parse product with no variants
**Given** a product has no model variants  
**And** the API response contains `item.stock` field  
**When** the client parses the response  
**Then** the system shall extract the main stock value  
**And** return a product model with total stock

#### Scenario: Parse product with multiple variants
**Given** a product has model variants  
**And** the API response contains `item.models` array  
**When** the client parses the response  
**Then** the system shall extract stock for each variant  
**And** calculate total available stock across all variants  
**And** return variant details in the product model

---

### Requirement: HTTP Client Configuration SHALL mimic browser traffic

The system SHALL configure HTTP requests to mimic legitimate browser traffic and handle rate limiting.

#### Scenario: Set browser-like headers
**Given** the HTTP client is initialized  
**When** making any API request  
**Then** the system shall include a realistic `User-Agent` header  
**And** include `Accept`, `Accept-Language`, and `Referer` headers  
**And** use HTTPS for all requests

#### Scenario: Request timeout handling
**Given** an API request is in progress  
**When** 30 seconds elapse without a response  
**Then** the system shall cancel the request  
**And** raise a `TimeoutError`

#### Scenario: Connection pooling
**Given** multiple product checks are performed sequentially  
**When** making HTTP requests  
**Then** the system shall reuse HTTP connections  
**And** maintain a connection pool to improve performance

---

### Requirement: Rate Limiting and Backoff SHALL avoid bot blocking

The system SHALL implement strategies to avoid being blocked by Shopee's anti-bot protections.

#### Scenario: Exponential backoff on transient errors
**Given** an API request fails with a network error  
**When** the retry mechanism is triggered  
**Then** the system shall wait 2 seconds before first retry  
**And** wait 4 seconds before second retry  
**And** wait 8 seconds before third retry  
**And** fail permanently after 3 retries

#### Scenario: Respect rate limit headers
**Given** Shopee API returns a 429 status code  
**And** includes a `Retry-After` header with value "60"  
**When** the client processes the response  
**Then** the system shall wait 60 seconds  
**And** retry the request once  
**And** log a warning about rate limiting

#### Scenario: Default rate limit wait
**Given** Shopee API returns a 429 status code  
**And** no `Retry-After` header is present  
**When** the client processes the response  
**Then** the system shall wait 60 seconds by default  
**And** retry the request once

---

### Requirement: Error Handling and Classification SHALL enable intelligent retry

The system SHALL classify API errors appropriately to enable intelligent retry and reporting logic.

#### Scenario: Classify network errors as transient
**Given** a request fails with a connection timeout  
**Or** a request fails with a DNS resolution error  
**Or** a request fails with a connection refused error  
**When** the error is classified  
**Then** the system shall mark it as "transient"  
**And** eligible for retry

#### Scenario: Classify 5xx errors as transient
**Given** Shopee API returns a 500, 502, or 503 status code  
**When** the error is classified  
**Then** the system shall mark it as "transient"  
**And** eligible for retry

#### Scenario: Classify 4xx errors as permanent
**Given** Shopee API returns a 400 or 404 status code  
**When** the error is classified  
**Then** the system shall mark it as "permanent"  
**And** not retry the request  
**And** log an error with details

#### Scenario: Classify parsing errors as permanent
**Given** the API response is received successfully  
**And** the JSON structure is invalid or unexpected  
**When** parsing fails  
**Then** the system shall mark it as "permanent"  
**And** log the raw response for debugging  
**And** not retry

---

### Requirement: Data Model Validation SHALL ensure data integrity

The system SHALL validate parsed API responses using structured data models to ensure data integrity.

#### Scenario: Validate required fields present
**Given** a JSON response from Shopee API  
**When** parsing the response  
**Then** the system shall verify `item.itemid` exists  
**And** verify `item.shopid` exists  
**And** verify `item.name` exists  
**And** verify `item.stock` exists  
**And** raise a validation error if any required field is missing

#### Scenario: Validate stock values are non-negative
**Given** a parsed product data model  
**When** validating stock values  
**Then** the system shall ensure `item.stock` >= 0  
**And** ensure all `model.stock` values >= 0  
**And** raise a validation error for negative values

#### Scenario: Handle missing optional fields
**Given** a product has no model variants  
**And** the API response does not include `item.models`  
**When** parsing the response  
**Then** the system shall set `models` to an empty list  
**And** not raise an error

---

### Requirement: Client Configuration SHALL load from environment variables

The system SHALL load client configuration from environment variables to enable deployment flexibility.

#### Scenario: Load base URL from environment
**Given** an environment variable `SHOPEE_BASE_URL` is set to "https://shopee.ph"  
**When** the client is initialized  
**Then** the system shall use this base URL for all API requests

#### Scenario: Default to shopee.ph
**Given** no `SHOPEE_BASE_URL` environment variable is set  
**When** the client is initialized  
**Then** the system shall default to "https://shopee.ph"

#### Scenario: Configure request timeout
**Given** an environment variable `API_TIMEOUT_SECONDS` is set to "30"  
**When** the client is initialized  
**Then** the system shall use a 30-second timeout for all requests

---

### Requirement: Logging and Observability SHALL enable debugging

The system SHALL log API interactions to enable debugging and monitoring.

#### Scenario: Log successful requests
**Given** an API request completes successfully  
**When** the response is received  
**Then** the system shall log a DEBUG message  
**And** include shop ID, item ID, and response status code

#### Scenario: Log failed requests with details
**Given** an API request fails  
**When** the error is caught  
**Then** the system shall log an ERROR message  
**And** include shop ID, item ID, error type, and status code  
**And** not log sensitive headers or authentication tokens

#### Scenario: Log retry attempts
**Given** a transient error triggers a retry  
**When** the retry logic executes  
**Then** the system shall log a WARNING message  
**And** include retry attempt number and wait duration
