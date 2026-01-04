# Shopee Product Monitor 🛍️

Automated monitoring bot for tracking product availability on Shopee Philippines. Get instant email notifications when sold-out products come back in stock.

## Features

- 🔄 Periodic checks with intelligent randomization
- 🤖 **Anti-bot detection** with multi-layered stealth randomization
- 📧 Email notifications via Gmail SMTP  
- 🏪 Monitors products from feralde.ph shop
- 💾 Persistent state tracking to avoid duplicate notifications
- 🐳 Docker support for easy deployment
- ⚡ Lightweight and efficient browser automation

## Monitored Products

- **VERIFIED** - TPC Signature Scent
- **NARCISSUS** - TPC Casual Scent
- **ICONIC** - (Update item_id in config/products.json)
- **HERACLES** - (Update item_id in config/products.json)

## Quick Start

### Prerequisites

- Python 3.11+ (for local development)
- Docker & Docker Compose (for containerized deployment)
- Gmail account with app-specific password

### Local Development

1. **Clone and setup:**
   ```bash
   git clone <repository-url>
   cd syapeeh
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Update products (optional):**
   ```bash
   # Edit config/products.json to add/remove products
   ```

5. **Run the bot:**
   ```bash
   python -m src.main
   ```

### Docker Deployment

1. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your Gmail credentials
   ```

2. **Build and run:**
   ```bash
   docker-compose up --build -d
   ```

3. **View logs:**
   ```bash
   docker-compose logs -f
   ```

4. **Stop the bot:**
   ```bash
   docker-compose down
   ```

## Configuration

### Environment Variables (.env)

```env
# Monitoring
CHECK_INTERVAL_MINUTES=30          # Check frequency
SHOP_ID=41735247                   # feralde.ph shop ID

# Gmail SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password    # Get from Google Account settings
NOTIFICATION_EMAIL=recipient@gmail.com

# Paths
STATE_FILE_PATH=./data/state.json
PRODUCTS_CONFIG_PATH=./config/products.json

# Logging
LOG_LEVEL=INFO

# Stealth Randomization (recommended for avoiding bot detection)
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=20   # Base interval (randomized)
STEALTH_INTERVAL_JITTER_PERCENT=40 # ±40% variance
```

### Stealth Randomization

The bot includes multi-layered randomization to avoid detection:

**Configuration Tiers:**

**Conservative (default):**
```env
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=20
STEALTH_INTERVAL_JITTER_PERCENT=40
# Results in 12-28 minute check intervals
```

**Moderate (faster response):**
```env
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=15
STEALTH_INTERVAL_JITTER_PERCENT=40
# Results in 9-21 minute check intervals
```

**Aggressive (fastest, higher risk):**
```env
STEALTH_ENABLED=true
STEALTH_BASE_INTERVAL_MINUTES=10
STEALTH_INTERVAL_JITTER_PERCENT=40
# Results in 6-14 minute check intervals
```

**Disable stealth (not recommended):**
```env
STEALTH_ENABLED=false
CHECK_INTERVAL_MINUTES=30  # Fixed interval
```

**Advanced Stealth Options:**
```env
# Inter-product delays (seconds)
STEALTH_INTER_PRODUCT_DELAY_MIN=2.0
STEALTH_INTER_PRODUCT_DELAY_MAX=8.0

# Page load wait times (seconds)
STEALTH_PAGE_LOAD_WAIT_MIN=6.0
STEALTH_PAGE_LOAD_WAIT_MAX=12.0

# Randomize product check order
STEALTH_SHUFFLE_PRODUCT_ORDER=true
```

### Gmail App-Specific Password

1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable 2-Factor Authentication
3. Generate App Password: Security → 2-Step Verification → App passwords
4. Select "Mail" and "Other (Custom name)"
5. Copy the 16-character password to `.env` as `SMTP_PASSWORD`

### Products Configuration

Edit `config/products.json`:

```json
{
  "products": [
    {
      "item_id": "40603676194",
      "name": "VERIFIED",
      "slug": "VERIFIED-TPC-SIGNATURE-SCENT-BY-FERALDE-PERFUME"
    }
  ]
}
```

To find item IDs:
- Visit product page: `https://shopee.ph/[product-slug]-i.[shop_id].[item_id]`
- Extract the `item_id` from the URL

## AWS Lightsail Deployment

1. **Create Lightsail instance:**
   - OS: Ubuntu 20.04+
   - Plan: $5/month (512MB RAM is sufficient)

2. **Install Docker:**
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   sudo usermod -aG docker $USER
   ```

3. **Install Docker Compose:**
   ```bash
   sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

4. **Deploy application:**
   ```bash
   git clone <repository-url>
   cd syapeeh
   cp .env.example .env
   nano .env  # Configure credentials
   docker-compose up -d
   ```

5. **Monitor:**
   ```bash
   docker-compose logs -f
   ```

## Project Structure

```
syapeeh/
├── src/
│   ├── __init__.py           # Package initialization
│   ├── main.py               # Application entry point
│   ├── config.py             # Configuration management
│   ├── shopee_client.py      # Shopee API client
│   ├── state_store.py        # State persistence
│   ├── notification.py       # Email notifications
│   ├── monitor.py            # Monitoring logic
│   └── scheduler.py          # Job scheduling
├── config/
│   └── products.json         # Product configurations
├── data/
│   └── state.json            # Runtime state (auto-generated)
├── tests/                    # Unit tests
├── openspec/                 # OpenSpec documentation
├── Dockerfile                # Docker image definition
├── docker-compose.yml        # Docker Compose config
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## How It Works

1. **Scheduler** triggers checks every 30 minutes
2. **Monitor Service** orchestrates the workflow:
   - Loads product configurations
   - For each product:
     - Fetches current data from Shopee API
     - Compares with previous state
     - Detects "sold_out" → "available" transitions
3. **Notification Service** sends email alerts for restocked items
4. **State Store** persists product states to prevent duplicate notifications

## Troubleshooting

### No notifications received

- Check SMTP credentials in `.env`
- Verify Gmail app-specific password is correct
- Check spam folder
- Review logs: `docker-compose logs`

### API errors (403/429)

- Bot detection or rate limiting
- Wait a few hours and retry
- Consider adding delays between checks

### Product not found errors

- Verify item_id is correct
- Product may have been delisted
- Check product URL still works

### State file corruption

```bash
rm data/state.json
# Will be recreated on next run
```

## Development

### Running Tests

```bash
pytest tests/ -v --cov=src
```

### Code Structure

- **src/config.py** - Pydantic models for configuration
- **src/shopee_client.py** - HTTP client with retry logic
- **src/state_store.py** - JSON-based state persistence
- **src/notification.py** - SMTP email service
- **src/monitor.py** - Business logic orchestration
- **src/scheduler.py** - APScheduler integration
- **src/main.py** - Dependency injection and startup

## Contributing

See [openspec/changes/add-shopee-monitor/](openspec/changes/add-shopee-monitor/) for detailed specifications.

## License

MIT License - See LICENSE file for details

## Support

For issues or questions:
1. Check logs: `docker-compose logs -f`
2. Review configuration in `.env`
3. Verify product IDs in `config/products.json`
4. Check Shopee website accessibility

## Roadmap

- [ ] Web dashboard for managing products
- [ ] Telegram/Discord notifications
- [ ] Price change alerts
- [ ] Historical stock tracking
- [ ] Multi-shop support
