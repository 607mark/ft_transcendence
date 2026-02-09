FROM alpine:3.21

RUN apk add --no-cache nginx openssl

RUN mkdir -p /run/nginx /etc/nginx/ssl

COPY default.conf /etc/nginx/http.d/default.conf

COPY entrypoint.sh /entrypoint.sh

RUN chmod +x /entrypoint.sh

EXPOSE 443

ENTRYPOINT ["/entrypoint.sh"]

CMD ["nginx", "-g", "daemon off;"]
