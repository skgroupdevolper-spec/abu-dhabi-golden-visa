#!/bin/bash
# Headless browser for page checks, kept in /opt/blscan (remove later with: rm -rf /opt/blscan /root/.cache/ms-playwright)
set -e
export DEBIAN_FRONTEND=noninteractive
mkdir -p /opt/blscan
rm -rf /opt/blscan/venv
nice -n 19 apt-get install -y -q python3-venv > /opt/blscan/apt.log 2>&1 || nice -n 19 apt-get install -y -q python3.12-venv >> /opt/blscan/apt.log 2>&1
cd /opt/blscan
nice -n 19 python3 -m venv /opt/blscan/venv
nice -n 19 /opt/blscan/venv/bin/pip install -q playwright
nice -n 19 /opt/blscan/venv/bin/playwright install-deps chromium > /opt/blscan/deps.log 2>&1
nice -n 19 /opt/blscan/venv/bin/playwright install chromium > /opt/blscan/browser.log 2>&1
/opt/blscan/venv/bin/python -c "from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.goto('https://brightlinkconsulting.ae/en/'); print('TEST OK', pg.title()[:40]); b.close()"
du -sh /opt/blscan /root/.cache/ms-playwright
echo INSTALL-DONE
