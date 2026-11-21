FROM nginx:1.27-alpine

# Certificat auto-signé généré à la construction (démonstration uniquement).
# En production : certificat Let's Encrypt ou fourni par le fournisseur Cloud.
RUN apk add --no-cache openssl \
 && mkdir -p /etc/nginx/certs \
 && openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
      -keyout /etc/nginx/certs/selfsigned.key \
      -out /etc/nginx/certs/selfsigned.crt \
      -subj "/C=TN/O=PME/CN=localhost"

COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80 443
