#!/bin/bash
# Deploy Shopee Monitor to AWS Lightsail
# Usage: ./deploy.sh YOUR_LIGHTSAIL_IP

set -e

if [ -z "$1" ]; then
    echo "Usage: ./deploy.sh YOUR_LIGHTSAIL_IP"
    echo "Example: ./deploy.sh 54.123.456.789"
    exit 1
fi

LIGHTSAIL_IP=$1
LIGHTSAIL_USER=${2:-ubuntu}

echo "🚀 Deploying Shopee Monitor to $LIGHTSAIL_IP"
echo ""

# Check if browser_data exists
if [ ! -d "browser_data" ]; then
    echo "❌ Error: browser_data folder not found!"
    echo "Please run the bot locally first to login to Shopee."
    exit 1
fi

# Create deployment package
echo "📦 Creating deployment package..."
tar -czf shopee-monitor.tar.gz \
    src/ \
    config/ \
    requirements.txt \
    Dockerfile \
    docker-compose.yml \
    .dockerignore \
    .env \
    browser_data/ \
    README.md

echo "✅ Package created: shopee-monitor.tar.gz"
echo ""

# Upload to Lightsail
echo "📤 Uploading to Lightsail..."
scp shopee-monitor.tar.gz $LIGHTSAIL_USER@$LIGHTSAIL_IP:~/

echo "✅ Upload complete"
echo ""

# Setup on Lightsail
echo "🔧 Setting up on Lightsail..."
ssh $LIGHTSAIL_USER@$LIGHTSAIL_IP << 'EOF'
    set -e
    
    # Create directory
    mkdir -p ~/shopee-monitor
    cd ~/shopee-monitor
    
    # Extract files
    echo "Extracting files..."
    tar -xzf ~/shopee-monitor.tar.gz
    
    # Verify browser_data
    if [ -d "browser_data" ]; then
        echo "✅ Browser session data found"
    else
        echo "❌ Warning: browser_data not found!"
    fi
    
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        echo "Installing Docker..."
        sudo apt update
        sudo apt install -y docker.io docker-compose
        sudo usermod -aG docker $USER
        echo "⚠️  Docker installed. Please logout and login again, then run:"
        echo "   cd ~/shopee-monitor && docker-compose up -d"
        exit 0
    fi
    
    # Build and run
    echo "Building Docker image..."
    docker-compose build
    
    echo "Starting container..."
    docker-compose up -d
    
    echo ""
    echo "✅ Deployment complete!"
    echo ""
    echo "Check status with:"
    echo "  docker-compose ps"
    echo ""
    echo "View logs with:"
    echo "  docker-compose logs -f"
EOF

echo ""
echo "🎉 Deployment finished!"
echo ""
echo "SSH into your server:"
echo "  ssh $LIGHTSAIL_USER@$LIGHTSAIL_IP"
echo ""
echo "Then check logs:"
echo "  cd ~/shopee-monitor"
echo "  docker-compose logs -f"
