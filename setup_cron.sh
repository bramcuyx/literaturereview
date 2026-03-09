#!/bin/bash
#
# Setup script to install the cron job for biweekly literature reviews
#

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_PATH=$(which python3)

echo "Setting up biweekly literature review cron job..."
echo "Script directory: $SCRIPT_DIR"
echo "Python path: $PYTHON_PATH"

# Create the cron command
# Runs every 14 days at 9:00 AM
CRON_CMD="0 9 */14 * * cd $SCRIPT_DIR && $PYTHON_PATH main.py >> $SCRIPT_DIR/cron.log 2>&1"

# Check if cron job already exists
if crontab -l 2>/dev/null | grep -q "main.py"; then
    echo "Cron job already exists. Removing old entry..."
    crontab -l 2>/dev/null | grep -v "main.py" | crontab -
fi

# Add the new cron job
(crontab -l 2>/dev/null; echo "$CRON_CMD") | crontab -

echo ""
echo "✓ Cron job installed successfully!"
echo ""
echo "The literature review will run:"
echo "  - Every 14 days at 9:00 AM"
echo "  - Logs will be saved to: $SCRIPT_DIR/cron.log"
echo ""
echo "To view current cron jobs:"
echo "  crontab -l"
echo ""
echo "To remove the cron job:"
echo "  crontab -e"
echo "  (then delete the line containing 'main.py')"
echo ""
echo "To run manually:"
echo "  cd $SCRIPT_DIR && python3 main.py"
echo ""
