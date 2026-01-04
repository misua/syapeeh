# Change: Add Shopee Product Availability Monitor

## Why

Specific products from the Shopee shop "feralde.ph" (VERIFIED, NARCISSUS, ICONIC, HERACLES) frequently sell out and require constant manual checking. An automated monitoring bot with email notifications will eliminate manual effort and ensure immediate purchase opportunities when products restock.

## What Changes

- Python bot with APScheduler for 30-minute interval product checks
- Shopee API client using public product endpoints (web scraping approach)
- Gmail SMTP notification service for availability alerts
- JSON-based state persistence to track stock status changes
- Docker containerization for local testing and AWS Lightsail deployment
- Configuration via environment variables and JSON product list
- Comprehensive error handling and retry logic for API/SMTP failures

## Impact

**Affected specs:**
- `product-monitoring` (NEW) - Core monitoring logic and scheduler
- `shopee-api-client` (NEW) - Shopee public API integration
- `notification-service` (NEW) - Email notification system

**Affected code:**
- New Python project in workspace root
- No existing code affected (greenfield project)

**Breaking changes:**
- None (new project)

---

## Additional Context

### Problem Statement (Detailed)

The user needs to monitor specific products from the Shopee shop "feralde.ph" that are frequently sold out. Currently, there's no automated way to track when these products come back in stock, requiring manual checking of the website. The user wants to be notified via email as soon as any of the monitored products (VERIFIED, NARCISSUS, ICONIC, HERACLES) become available for purchase.

### Proposed Solution (Detailed)
1. Periodically checks product availability on Shopee (every 30 minutes)
2. Scrapes Shopee's public product API to retrieve real-time stock information
3. Tracks state changes (sold out → in stock)
4. Sends email notifications via Gmail SMTP when products become available
5. Runs as a Dockerized application for easy deployment on AWS Lightsail

## Scope

### In Scope
- Python bot with scheduled product availability checks (30-minute intervals)
- Integration with Shopee's public product detail API (web scraping approach)
- Gmail SMTP notification system with configurable recipients
- Product configuration via environment variables and JSON config file
- State persistence to track previous availability and prevent duplicate notifications
- Docker containerization with docker-compose for local testing
- Support for monitoring multiple products from feralde.ph shop (shop_id: 41735247)
- Basic error handling and retry logic for API requests
- Logging for debugging and monitoring

### Out of Scope
- Shopee Open Platform API integration (requires partner credentials user doesn't have)
- Web UI or dashboard for managing monitored products
- Multiple shop support (only feralde.ph for now)
- Advanced notification channels (SMS, Slack, Discord)
- Database backend (using JSON file for simplicity)
- Auto-purchase functionality
- Historical data analytics or stock trend analysis
- Multi-region Shopee support (focusing on shopee.ph)

## Success Criteria

1. Bot successfully checks product availability every 30 minutes
2. Accurate detection of stock status changes (sold out to in-stock)
3. Email notifications sent within 1 minute of detecting availability
4. No duplicate notifications for the same availability event
5. Bot runs reliably in Docker container locally and on AWS Lightsail
6. Configuration is externalized and easy to update without code changes
7. Graceful handling of API errors, rate limits, and network issues

## Affected Capabilities

### New Capabilities
1. **product-monitoring** - Core monitoring logic and scheduler
2. **shopee-api-client** - Shopee public API client with web scraping
3. **notification-service** - Email notification system via Gmail SMTP

## Dependencies

- No dependencies on other active changes (this is a new project)
- External dependencies: Shopee public API availability, Gmail SMTP access

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Shopee API changes breaking scraper | High | Implement robust error handling, version API client separately, add monitoring/alerts |
| Rate limiting from Shopee | Medium | Implement exponential backoff, respect rate limits, add configurable delays |
| Gmail blocking SMTP access | Medium | Use app-specific passwords, document alternative SMTP providers, implement retry logic |
| Product item_id changes | Low | Document process for updating product IDs, make config easily editable |
| Missed notifications during downtime | Medium | Add startup check to catch any changes during offline period |

## Open Questions

None - all clarifying questions have been answered by the user.

## Timeline Estimate

- Initial implementation: 1-2 days
- Testing and refinement: 0.5 day
- Docker setup and documentation: 0.5 day
- **Total:** 2-3 days

## Alternatives Considered

1. **Selenium-based scraping** - Rejected due to higher resource usage and complexity
2. **Shopee Open Platform API** - Not viable (user lacks partner credentials)
3. **Browser extension** - Rejected due to requirement for always-on monitoring
4. **Third-party monitoring services** - Rejected for cost and customization limitations
