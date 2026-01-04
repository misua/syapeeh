# Design Document: Shopee Product Availability Monitor

**Change ID:** `add-shopee-monitor`  
**Last Updated:** 2026-01-04

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Monitoring Bot                        │
│                                                          │
│  ┌──────────────┐    ┌──────────────┐    ┌───────────┐ │
│  │   Scheduler  │───▶│   Monitor    │───▶│   State   │ │
│  │ (APScheduler)│    │   Service    │    │   Store   │ │
│  └──────────────┘    └──────┬───────┘    └───────────┘ │
│                             │                           │
│                             ▼                           │
│                      ┌──────────────┐                   │
│                      │ Shopee API   │                   │
│                      │   Client     │                   │
│                      └──────┬───────┘                   │
│                             │                           │
│                             ▼                           │
│                      ┌──────────────┐                   │
│                      │ Notification │                   │
│                      │   Service    │                   │
│                      └──────┬───────┘                   │
└────────────────────────────┼─────────────────────────────┘
                             │
                             ▼
                      ┌──────────────┐
                      │ Gmail SMTP   │
                      └──────────────┘
```

## Component Design

### 1. Scheduler Component
**Responsibility:** Trigger periodic product checks

**Technology:** APScheduler (IntervalTrigger)

**Key Decisions:**
- Use interval-based scheduling (every 30 minutes) rather than cron for simplicity
- Run checks sequentially to avoid concurrent API calls
- Implement graceful shutdown to allow in-progress checks to complete

**Configuration:**
```python
CHECK_INTERVAL_MINUTES = 30  # Configurable via env var
```

### 2. Monitor Service
**Responsibility:** Orchestrate the monitoring workflow

**Flow:**
1. Load product configurations
2. For each product:
   - Call Shopee API Client to get current stock status
   - Compare with previous state from State Store
   - If state changed from "sold_out" to "available", trigger notification
   - Update State Store with new status
3. Handle errors and log results

**Error Handling:**
- Individual product failures don't stop monitoring of other products
- Failed checks are logged but don't send error notifications
- Retry logic for transient network errors

### 3. Shopee API Client
**Responsibility:** Interact with Shopee's public product API

**Approach:** HTTP-based scraping of Shopee's internal API endpoints

**Key Endpoint:**
```
GET https://shopee.ph/api/v4/item/get?shopid={shop_id}&itemid={item_id}
```

**Response Parsing:**
```json
{
  "item": {
    "itemid": 40603676194,
    "shopid": 41735247,
    "name": "VERIFIED TPC SIGNATURE SCENT",
    "stock": 0,  // 0 = sold out
    "models": [
      {
        "modelid": 285307505218,
        "name": "50ml",
        "stock": 0
      }
    ]
  }
}
```

**Stock Detection Logic:**
- Check `item.stock` field
- If product has models/variants, check each `model.stock`
- Product is "available" if total stock > 0 OR any model has stock > 0
- Product is "sold_out" if all stock fields = 0

**Resilience:**
- Set user-agent headers to mimic browser requests
- Implement exponential backoff for rate limiting (429 responses)
- Timeout requests after 30 seconds
- Retry transient failures up to 3 times

### 4. State Store
**Responsibility:** Persist product availability state

**Technology:** JSON file (simple, no DB needed)

**Schema:**
```json
{
  "last_updated": "2026-01-04T10:30:00Z",
  "products": {
    "41735247_40603676194": {
      "item_id": "40603676194",
      "shop_id": "41735247",
      "name": "VERIFIED",
      "status": "sold_out",
      "last_check": "2026-01-04T10:30:00Z",
      "last_available": null
    }
  }
}
```

**Key:** `{shop_id}_{item_id}`

**Operations:**
- Load on startup
- Update after each check
- Atomic writes to prevent corruption

### 5. Notification Service
**Responsibility:** Send email alerts via Gmail SMTP

**Technology:** Python's `smtplib` + `email` modules

**Configuration:**
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=user@gmail.com
SMTP_PASSWORD=app_specific_password
NOTIFICATION_EMAIL=recipient@gmail.com
```

**Email Template:**
```
Subject: 🛍️ [Shopee Alert] {PRODUCT_NAME} is now available!

{PRODUCT_NAME} is back in stock!

Shop: feralde.ph
Product: {PRODUCT_NAME}
Link: https://shopee.ph/product/{shop_id}/{item_id}

Purchase now before it sells out again!

---
Monitored by Shopee Product Monitor
Checked at: {TIMESTAMP}
```

**Error Handling:**
- Log SMTP failures but don't crash the bot
- Implement retry logic (up to 2 retries with 5-second delay)
- Fall back gracefully if email fails

## Configuration Management

**Environment Variables (.env file):**
```env
# Monitoring
CHECK_INTERVAL_MINUTES=30
SHOP_ID=41735247

# Gmail SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
NOTIFICATION_EMAIL=your-email@gmail.com

# Paths
STATE_FILE_PATH=/app/data/state.json
PRODUCTS_CONFIG_PATH=/app/config/products.json
LOG_LEVEL=INFO
```

**Products Configuration (products.json):**
```json
{
  "products": [
    {
      "item_id": "40603676194",
      "name": "VERIFIED",
      "slug": "VERIFIED-TPC-SIGNATURE-SCENT-BY-FERALDE-PERFUME"
    },
    {
      "item_id": "26779542094",
      "name": "NARCISSUS",
      "slug": "NARCISSUS-TPC-CASUAL-SCENT-BY-FERALDE-PERFUME"
    },
    {
      "item_id": "TBD",
      "name": "ICONIC",
      "slug": "TBD"
    },
    {
      "item_id": "TBD",
      "name": "HERACLES",
      "slug": "TBD"
    }
  ]
}
```

## Technology Stack

**Core:**
- Python 3.11+
- APScheduler 3.10+ (scheduling)
- httpx 0.26+ (async HTTP client)
- pydantic 2.5+ (configuration validation)

**Infrastructure:**
- Docker 24+
- Docker Compose 2.20+

**Project Structure:**
```
syapeeh/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Entry point
│   ├── scheduler.py            # Scheduling logic
│   ├── monitor.py              # Monitor service
│   ├── shopee_client.py        # Shopee API client
│   ├── notification.py         # Email notifications
│   ├── state_store.py          # State persistence
│   └── config.py               # Configuration models
├── config/
│   └── products.json           # Product configurations
├── data/
│   └── state.json              # Runtime state (gitignored)
├── tests/
│   ├── test_shopee_client.py
│   ├── test_monitor.py
│   └── test_notification.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

## Deployment Strategy

### Local Development
```bash
# Copy example env
cp .env.example .env
# Edit .env with credentials

# Run with docker-compose
docker-compose up --build
```

### AWS Lightsail
```bash
# Build and push image
docker build -t shopee-monitor:latest .
docker save shopee-monitor:latest | gzip > shopee-monitor.tar.gz

# On Lightsail instance
docker load < shopee-monitor.tar.gz
docker run -d \
  --name shopee-monitor \
  --restart unless-stopped \
  -v $(pwd)/config:/app/config \
  -v $(pwd)/data:/app/data \
  --env-file .env \
  shopee-monitor:latest
```

## Security Considerations

1. **Credentials:**
   - Use Gmail app-specific passwords (not main account password)
   - Store credentials in .env file, never commit to git
   - Use environment variables in production

2. **API Access:**
   - Respect Shopee's rate limits
   - Implement exponential backoff
   - Don't hammer the API unnecessarily

3. **Data Privacy:**
   - No PII collected or stored
   - State file only contains product metadata
   - Logs don't include sensitive information

## Performance Considerations

- **Memory:** ~50-100MB for Python runtime + dependencies
- **Network:** ~1-2 KB per product check (minimal bandwidth)
- **CPU:** Negligible (mostly I/O-bound waiting for API responses)
- **Storage:** ~1-10 MB (state file, logs, code)

**Scalability:** Current design supports monitoring 10-50 products comfortably. For 100+ products, consider:
- Async/concurrent API calls
- Rate limiting with semaphores
- Batch notification emails

## Monitoring & Observability

**Logging:**
- Structured JSON logging
- Log levels: DEBUG, INFO, WARNING, ERROR
- Rotate logs daily, keep 7 days

**Key Metrics to Log:**
- Check completion time
- API success/failure rates
- State transitions detected
- Notifications sent
- Errors encountered

**Health Checks:**
- Expose `/health` endpoint (future enhancement)
- Monitor container status
- Set up CloudWatch alarms on Lightsail

## Future Enhancements (Out of Scope)

1. Web dashboard for managing products
2. Telegram/Discord notification channels
3. Historical stock availability tracking
4. Price change notifications
5. Multiple shop support
6. Auto-purchase integration
7. Mobile app notifications
