#!/bin/bash
# removes the micro-cache from every site (keeps the cache files), tests and reloads nginx
sed -i 's# include snippets/bl-microcache.conf;##' /etc/nginx/sites-enabled/*.conf
nginx -t && systemctl reload nginx && echo MICROCACHE-OFF
