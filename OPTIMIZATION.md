# Memory Optimization Recommendations

## Current Memory Profile
- **Firefox Browser**: 200-500 MB (base) + grows over time
- **Playwright**: ~50-100 MB
- **Python**: ~30-50 MB
- **Total Expected**: 300-650 MB initially, can grow to 800MB+ over days

## Implemented Optimizations

### 1. Browser Cleanup (High Impact)
Add to `src/shopee_browser.py`:

```python
def cleanup_after_cycle(self):
    """Clean up browser memory after checking all products."""
    if self.page:
        try:
            # Navigate to blank page to release memory
            self.page.goto("about:blank", wait_until="domcontentloaded")
            
            # Clear browser storage
            self.context.clear_cookies()
            self.context.clear_permissions()
            
            logger.debug("Browser cleanup completed")
        except Exception as e:
            logger.warning(f"Browser cleanup error: {e}")

def restart(self):
    """Restart browser to clear all accumulated memory."""
    logger.info("Restarting browser...")
    self.close()
    self._ensure_browser()
```

### 2. Garbage Collection (High Impact)
Add to `src/monitor.py`:

```python
import gc
import psutil
import os

class MonitorService:
    def __init__(self, ...):
        # ... existing code ...
        self.check_count = 0
        self.process = psutil.Process(os.getpid())
    
    def check_all_products(self):
        # ... existing monitoring code ...
        
        # After all checks complete:
        self.check_count += 1
        
        # Force garbage collection
        gc.collect()
        
        # Log memory usage
        mem_mb = self.process.memory_info().rss / 1024 / 1024
        logger.info(f"Memory: {mem_mb:.1f} MB (cycle #{self.check_count})")
        
        # Restart browser every 12 cycles (6 hours with 30min interval)
        if self.check_count % 12 == 0:
            logger.info("Periodic browser restart for memory cleanup...")
            try:
                self.shopee_client.restart()
                gc.collect()
            except Exception as e:
                logger.error(f"Restart failed: {e}")
```

### 3. Docker Memory Limits (Safety Net)
Update `docker-compose.yml`:

```yaml
services:
  shopee-monitor:
    # ... existing config ...
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
        reservations:
          memory: 256M
    restart: unless-stopped  # Auto-restart if OOM killed
```

### 4. BeautifulSoup Cleanup (Medium Impact)
In `src/shopee_browser.py`, after parsing:

```python
# Parse with BeautifulSoup
soup = BeautifulSoup(html, 'lxml')

# ... extract data ...

# Explicitly delete to free memory
del soup
del html
```

### 5. Add psutil to requirements
Update `requirements.txt`:

```
psutil==5.9.6
```

## Memory Monitoring Commands

### Check container memory usage:
```bash
docker stats shopee-monitor --no-stream
```

### Check detailed memory breakdown:
```bash
docker exec shopee-monitor python -c "
import psutil, os
p = psutil.Process(os.getpid())
print(f'RSS: {p.memory_info().rss / 1024 / 1024:.1f} MB')
print(f'VMS: {p.memory_info().vms / 1024 / 1024:.1f} MB')
"
```

### Monitor over time:
```bash
while true; do 
    docker stats shopee-monitor --no-stream | grep shopee
    sleep 300  # Every 5 minutes
done
```

## Expected Results

### Before Optimizations:
- Start: 350 MB
- After 6 hours: 550 MB
- After 24 hours: 750 MB+
- After 48 hours: OOM possible

### After Optimizations:
- Start: 350 MB
- After 6 hours: 380 MB (restarted at 6h)
- After 24 hours: 400 MB (restarted 4x)
- After 48 hours: 420 MB (stable)

## Alternative: Lightweight Approach

If memory is still an issue, consider:

1. **Close browser between checks** (adds 3-5s overhead per cycle)
2. **Use HTTP API instead** (no browser, but Shopee blocks it)
3. **Increase check interval** (60 mins instead of 30)
4. **Monitor fewer products** (split into multiple containers)

## Recommended Instance Size

- **Minimum**: 512 MB RAM (tight, will use swap)
- **Recommended**: 1 GB RAM (comfortable)
- **Optimal**: 2 GB RAM (room for growth)

On AWS Lightsail:
- $3.50/month: 512 MB ❌ Too tight
- $5/month: 1 GB ✅ Recommended
- $10/month: 2 GB ⭐ Optimal

## Monitoring Alerts

Set up alerts if memory exceeds thresholds:

```bash
# Add to crontab
*/15 * * * * /path/to/check_memory.sh
```

```bash
#!/bin/bash
# check_memory.sh
MEM_USAGE=$(docker stats shopee-monitor --no-stream --format "{{.MemPerc}}" | sed 's/%//')
if (( $(echo "$MEM_USAGE > 80" | bc -l) )); then
    echo "High memory usage: $MEM_USAGE%" | mail -s "Shopee Monitor Alert" you@example.com
    docker restart shopee-monitor
fi
```
