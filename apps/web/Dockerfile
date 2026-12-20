FROM nginxinc/nginx-unprivileged:1.29-alpine

USER root
RUN apk add --no-cache curl

COPY --chown=101:101 index.html app.js styles.css /usr/share/nginx/html/
COPY --chown=101:101 nginx.conf /etc/nginx/conf.d/default.conf

USER 101
