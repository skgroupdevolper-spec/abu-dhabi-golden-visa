// PM2 process file for xCloud (or any Node.js server).
// Usage on the server: npm ci && npm run build && pm2 start ecosystem.config.js
// Same code can run more than one site on the server: each site folder gets its own process name
// (the Abu Dhabi site keeps its original name).
const dir = require('path').basename(__dirname);
const name = process.env.PM2_NAME || (dir === 'www.abudhabigoldenvisa.com' || !dir.includes('.') ? 'abu-dhabi-golden-visa' : `site-${dir}`);

module.exports = {
  apps: [
    {
      name,
      script: 'node_modules/next/dist/bin/next',
      args: 'start',
      env: { NODE_ENV: 'production', PORT: process.env.PORT || 3000 },
      // The site holds 20 languages in memory and reaches about 1.1 GB; at 600M pm2 restarted it 2-3 times an hour
      // and Google got 502 errors during each restart. The server has 32 GB.
      // Image resizing memory sits outside the Node heap, so the whole process reached 2.17 GB on 22 Dec 2026 and the
      // restart left the site down (the old process did not stop in 1.6 s). Higher limit, and 8 s to stop cleanly.
      node_args: '--max-old-space-size=2560',
      max_memory_restart: '3500M',
      kill_timeout: 8000,
    },
  ],
};
