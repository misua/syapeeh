#!/bin/bash
# Deploy browser fix to remote machine

echo "=== Deploying browser lifecycle fixes ==="
scp /home/hn/Desktop/syapeeh/src/monitor.py \
    /home/hn/Desktop/syapeeh/src/shopee_browser.py \
    sab@192.168.1.101:/home/sab/Desktop/syapeeh/src/

echo ""
echo "✅ Files deployed. Now SSH to remote and restart the bot:"
echo "   ssh sab@192.168.1.101"
echo "   killall -9 python firefox camoufox 2>/dev/null"  
echo "   cd /home/sab/Desktop/syapeeh"
echo "   source venv/bin/activate"
echo "   python -m src.main"
