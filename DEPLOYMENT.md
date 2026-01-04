# AWS Lightsail Deployment Guide

## Prerequisites
- AWS Lightsail instance ($5/month, 1GB RAM minimum)
- Docker installed on Lightsail
- Logged in session on local machine (already completed)

## Step 1: Prepare Files Locally

### 1.1 Test locally first
```bash
# Make sure bot works on your machine
python -m src.main
# Press Ctrl+C after confirming it works
```

### 1.2 Important files to transfer:
- `src/` - All Python code
- `config/` - Product configuration
- `requirements.txt` - Dependencies
- `Dockerfile` - Container setup
- `docker-compose.yml` - Docker orchestration
- `.env` - Your environment variables (SMTP credentials)
- `browser_data/` - **CRITICAL** Your logged-in session

## Step 2: Transfer to Lightsail

### 2.1 Create tar archive (excluding unnecessary files)
```bash
cd ~/Desktop/syapeeh
tar -czf shopee-monitor.tar.gz \
  src/ \
  config/ \
  requirements.txt \
  Dockerfile \
  docker-compose.yml \
  .env \
  browser_data/
```

### 2.2 Upload to Lightsail
```bash
# Replace YOUR_LIGHTSAIL_IP with your instance IP
scp shopee-monitor.tar.gz ubuntu@YOUR_LIGHTSAIL_IP:~/
```

## Step 3: Setup on Lightsail

### 3.1 SSH into Lightsail
```bash
ssh ubuntu@YOUR_LIGHTSAIL_IP
```

### 3.2 Install Docker (if not installed)
```bash
sudo apt update
sudo apt install -y docker.io docker-compose
sudo usermod -aG docker $USER
# Logout and login again for group change
```

### 3.3 Extract and setup
```bash
mkdir -p ~/shopee-monitor
cd ~/shopee-monitor
tar -xzf ~/shopee-monitor.tar.gz
```

### 3.4 Verify browser_data exists
```bash
ls -la browser_data/
# Should show cookies.sqlite and other Firefox profile files
```

## Step 4: Build and Run Docker Container

### 4.1 Build image
```bash
cd ~/shopee-monitor
docker-compose build
```

### 4.2 Run container
```bash
docker-compose up -d
```

### 4.3 Check logs
```bash
docker-compose logs -f
```

You should see:
- ✅ Browser initialized
- Products being checked
- No login prompts (using saved session)

## Step 5: Monitoring

### Check status
```bash
docker-compose ps
```

### View logs
```bash
docker-compose logs --tail=100 -f
```

### Stop bot
```bash
docker-compose down
```

### Restart bot
```bash
docker-compose restart
```

## Troubleshooting

### If you get login prompts on Lightsail:
1. Verify `browser_data/` was transferred correctly
2. Check permissions: `sudo chown -R 1000:1000 browser_data/`

### If container crashes:
```bash
docker-compose logs --tail=50
```

### To update code:
```bash
# On local machine, create new tar
tar -czf shopee-monitor-update.tar.gz src/ config/

# Upload
scp shopee-monitor-update.tar.gz ubuntu@YOUR_LIGHTSAIL_IP:~/

# On Lightsail
cd ~/shopee-monitor
tar -xzf ~/shopee-monitor-update.tar.gz
docker-compose restart
```

## Security Notes

1. **Never commit .env to git** - Contains SMTP password
2. **Keep browser_data private** - Contains your session
3. **Use Lightsail firewall** - Only open port 22 (SSH)
4. **Rotate SMTP password** - Use app-specific password, not main Gmail password

## Cost Estimate
- Lightsail $5/month instance is sufficient
- No additional data transfer charges for this use case
- Total: ~$5/month

## Backup Strategy
```bash
# Backup state and session (run on Lightsail)
cd ~/shopee-monitor
tar -czf backup-$(date +%Y%m%d).tar.gz data/ browser_data/

# Download backup to local machine
scp ubuntu@YOUR_LIGHTSAIL_IP:~/shopee-monitor/backup-*.tar.gz ~/backups/
```
