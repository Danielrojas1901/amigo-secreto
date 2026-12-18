FROM python:3.12-alpine

WORKDIR /app
COPY app.py /app/app.py

# curl para el healthcheck (la imagen alpine no lo trae)
RUN apk add --no-cache curl

# usuario sin privilegios + carpeta de datos
RUN adduser -D -u 10001 duende \
    && mkdir -p /data \
    && chown -R duende:duende /data /app

USER duende

ENV PORT=8080 \
    DB_PATH=/data/amigo.db

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1:8080/salud || exit 1

CMD ["python", "-u", "/app/app.py"]
