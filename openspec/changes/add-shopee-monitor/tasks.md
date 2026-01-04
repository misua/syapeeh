# Implementation Tasks

**Change ID:** `add-shopee-monitor`  
**Status:** Not Started

## Task Checklist

### Phase 1: Project Setup & Infrastructure
- [ ] Initialize Python project structure with src/, config/, data/, tests/ directories
- [ ] Create requirements.txt with core dependencies (httpx, APScheduler, pydantic, python-dotenv)
- [ ] Create .env.example with all required environment variables documented
- [ ] Create .gitignore to exclude .env, data/, __pycache__, *.pyc
- [ ] Create Dockerfile for Python 3.11 Alpine base image
- [ ] Create docker-compose.yml with volume mounts for config and data
- [ ] Create .dockerignore to exclude unnecessary files from image

### Phase 2: Configuration Management
- [ ] Implement config.py with Pydantic models for settings validation
- [ ] Add MonitoringConfig model (check_interval, shop_id, paths)
- [ ] Add SMTPConfig model (host, port, user, password, recipient)
- [ ] Add ProductConfig model (item_id, name, slug)
- [ ] Create config/products.json with VERIFIED and NARCISSUS entries (ICONIC and HERACLES marked TBD)
- [ ] Implement environment variable loading with python-dotenv
- [ ] Add configuration validation on startup with clear error messages

### Phase 3: Shopee API Client
- [ ] Create shopee_client.py with ShopeeClient class
- [ ] Implement get_product_details(shop_id, item_id) method
- [ ] Build product detail API URL: `https://shopee.ph/api/v4/item/get`
- [ ] Set browser-like headers (User-Agent, Accept, Accept-Language, Referer)
- [ ] Implement JSON response parsing with error handling
- [ ] Create ProductData model (item_id, shop_id, name, stock, models)
- [ ] Implement stock calculation logic (handle single product + variants)
- [ ] Add retry logic with exponential backoff (2s, 4s, 8s, max 3 retries)
- [ ] Handle 429 rate limiting with Retry-After header
- [ ] Add request timeout (30 seconds)
- [ ] Implement error classification (transient vs permanent)
- [ ] Add comprehensive logging (DEBUG for success, ERROR for failures)
- [ ] Write unit tests for client with mocked HTTP responses

### Phase 4: State Management
- [ ] Create state_store.py with StateStore class
- [ ] Define ProductState model (item_id, shop_id, name, status, last_check, last_available)
- [ ] Implement load_state() to read from JSON file
- [ ] Implement save_state() with atomic writes (write to temp, then rename)
- [ ] Add get_product_state(product_key) method
- [ ] Add update_product_state(product_key, status) method
- [ ] Handle missing state file gracefully (create empty state)
- [ ] Implement state file schema validation
- [ ] Add file locking to prevent concurrent write corruption
- [ ] Write unit tests for state persistence

### Phase 5: Notification Service
- [ ] Create notification.py with EmailNotificationService class
- [ ] Implement send_availability_notification(product_name, shop_id, item_id) method
- [ ] Format email subject: "🛍️ [Shopee Alert] {product_name} is now available!"
- [ ] Build email body with product details and purchase link
- [ ] Generate Shopee product URL: `https://shopee.ph/product/{shop_id}/{item_id}`
- [ ] Implement Gmail SMTP connection with TLS (port 587)
- [ ] Add SMTP authentication using credentials from config
- [ ] Implement retry logic for failed email sends (2 retries, 5s delay)
- [ ] Add timeout for SMTP operations (30 seconds)
- [ ] Support multiple recipients (comma-separated email list)
- [ ] Mask credentials in log output (user***@gmail.com)
- [ ] Handle SMTP errors gracefully without crashing
- [ ] Write unit tests for notification formatting and sending (with mocked SMTP)

### Phase 6: Monitor Service
- [ ] Create monitor.py with MonitorService class
- [ ] Implement check_all_products() orchestration method
- [ ] Load products from configuration on initialization
- [ ] For each product: fetch data, compare state, trigger notification if needed
- [ ] Implement state change detection (sold_out → available)
- [ ] Skip notification for unchanged states
- [ ] Handle new products (create initial state without notification)
- [ ] Isolate errors per product (one failure doesn't stop others)
- [ ] Update state store after each product check
- [ ] Add structured logging for monitoring cycle start/end
- [ ] Log all state transitions with product details
- [ ] Calculate and log cycle completion time
- [ ] Write integration tests for monitor service

### Phase 7: Scheduler
- [ ] Create scheduler.py with SchedulerService class
- [ ] Implement APScheduler with IntervalTrigger
- [ ] Configure interval from environment variable (default 30 minutes)
- [ ] Trigger monitor service on schedule
- [ ] Implement immediate check on startup
- [ ] Add graceful shutdown handler (allow current check to complete)
- [ ] Add exception handling in scheduled job
- [ ] Log scheduler start, each trigger, and shutdown
- [ ] Write tests for scheduler behavior

### Phase 8: Application Entry Point
- [ ] Create main.py as application entry point
- [ ] Initialize configuration with validation
- [ ] Initialize all services (API client, state store, notification, monitor, scheduler)
- [ ] Wire dependencies (dependency injection)
- [ ] Start scheduler in main thread
- [ ] Add signal handlers for SIGTERM/SIGINT
- [ ] Implement graceful shutdown sequence
- [ ] Add startup checks (verify config file exists, SMTP credentials set)
- [ ] Set up root logger with configured log level
- [ ] Add version and startup info logging

### Phase 9: Docker & Deployment
- [ ] Build Dockerfile with multi-stage build (if needed)
- [ ] Set working directory to /app
- [ ] Copy requirements.txt and install dependencies
- [ ] Copy source code to /app/src
- [ ] Create volumes for /app/config and /app/data
- [ ] Set environment variable defaults in Dockerfile
- [ ] Expose health check endpoint (optional future enhancement)
- [ ] Test docker build locally
- [ ] Test docker-compose up with sample .env
- [ ] Document Lightsail deployment process in README

### Phase 10: Testing & Documentation
- [ ] Write unit tests for all modules (target 80%+ coverage)
- [ ] Write integration test for full monitoring cycle
- [ ] Create test fixtures for Shopee API responses
- [ ] Test error scenarios (API down, rate limiting, SMTP failure)
- [ ] Test state persistence across restarts
- [ ] Run full test suite with pytest
- [ ] Create comprehensive README.md with setup instructions
- [ ] Document environment variables in README
- [ ] Add example products.json with all four products
- [ ] Document how to obtain Gmail app-specific password
- [ ] Add troubleshooting section to README
- [ ] Document how to add/remove monitored products
- [ ] Add example .env configuration
- [ ] Create CONTRIBUTING.md (if open source)

### Phase 11: Validation & Launch
- [ ] Manually test full workflow with real Shopee products
- [ ] Verify email notifications are received and formatted correctly
- [ ] Test with intentionally sold-out product (wait for restock or simulate)
- [ ] Verify no duplicate notifications sent for same availability
- [ ] Test Docker container restart (state persists correctly)
- [ ] Verify scheduler triggers at correct intervals
- [ ] Test graceful shutdown (SIGTERM while check in progress)
- [ ] Load test with 10-20 products to verify performance
- [ ] Deploy to AWS Lightsail test instance
- [ ] Monitor logs for 24 hours to catch any issues
- [ ] Verify monitoring survives container restarts
- [ ] Document any deployment-specific configuration
- [ ] Mark all tasks as complete ✅

## Dependencies & Sequencing

**Parallel-safe tasks** (can be done simultaneously):
- Phase 1 (infrastructure) can be done first
- Phase 2-5 can be done in parallel once Phase 1 is complete
- Phase 10 (documentation) can progress alongside implementation

**Sequential dependencies:**
- Phase 6 (Monitor) depends on Phases 3, 4, 5 (API client, state, notifications)
- Phase 7 (Scheduler) depends on Phase 6 (Monitor)
- Phase 8 (Main) depends on all service phases (2-7)
- Phase 9 (Docker) depends on Phase 8 (working application)
- Phase 11 (Validation) depends on Phase 9 (deployment capability)

## Estimated Timeline

- **Phase 1-2:** 2-3 hours (setup + config)
- **Phase 3-5:** 6-8 hours (core services)
- **Phase 6-8:** 4-5 hours (orchestration)
- **Phase 9:** 2-3 hours (Docker)
- **Phase 10:** 3-4 hours (testing + docs)
- **Phase 11:** 2-3 hours (validation)

**Total:** 19-26 hours (~2-3 days of focused work)

## Success Criteria

- ✅ All unit tests pass
- ✅ Integration tests pass
- ✅ Docker container builds and runs successfully
- ✅ Email notifications received for stock changes
- ✅ No crashes or unhandled exceptions in 24-hour test run
- ✅ State persists correctly across restarts
- ✅ README is complete and accurate
- ✅ Deployed to Lightsail and monitoring real products

## Notes

- Get item_ids for ICONIC and HERACLES products before Phase 10
- Test with Gmail app-specific password, not main account password
- Consider adding health check endpoint in future iteration
- Monitor Shopee API for any changes in response format during testing
