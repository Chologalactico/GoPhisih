FROM debian:bookworm-slim

ARG GOPHISH_VERSION=0.12.1

RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/gophish

RUN wget -q \
    "https://github.com/gophish/gophish/releases/download/v${GOPHISH_VERSION}/gophish-v${GOPHISH_VERSION}-linux-64bit.zip" \
    -O gophish.zip \
    && unzip gophish.zip \
    && rm gophish.zip \
    && chmod +x gophish

COPY config/config.json config.json

RUN mkdir -p data

# Admin panel (HTTPS) and phishing server (HTTP)
EXPOSE 3333 8080

CMD ["./gophish"]
