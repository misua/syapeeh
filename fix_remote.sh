#!/bin/bash
# Fix script for remote machine issues

echo "=== Step 1: Kill existing Firefox processes ==="
ssh sab@192.168.1.101 "pkill -9 -f camoufox; pkill -9 -f firefox; sleep 2"

echo ""
echo "=== Step 2: Deploy updated code with stealth randomization ==="
rsync -av --exclude='venv/' --exclude='browser_data/' --exclude='.git/' \
    /home/hn/Desktop/syapeeh/ sab@192.168.1.101:/home/sab/Desktop/syapeeh/

echo ""
echo "=== Step 3: Verify deployment ==="
ssh sab@192.168.1.101 "cd /home/sab/Desktop/syapeeh && ls -la src/*.py | grep -E '(stealth|scheduler)'"

echo ""
echo "=== Done! Now manually restart the bot on remote machine ==="
echo "Run: ssh sab@192.168.1.101"
echo "Then: cd /home/sab/Desktop/syapeeh && source venv/bin/activate && python -m src.main"
