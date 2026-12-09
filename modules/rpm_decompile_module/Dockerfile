# ---- Stage 1: build zword (Rust 1.98+ required) ----
FROM rust:1.98-bookworm AS zword-build

ARG ZWORD_REF=24029b7d2c623d146787175b11e796810cbe82f4

RUN git clone https://github.com/sai2fast/zword.git /src && \
    git -C /src checkout "${ZWORD_REF}"

WORKDIR /src
RUN cargo install --locked --path . --bin zword --root /out


# ---- Stage 2: module runtime ----
FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        rpm \
        rpm2cpio \
        cpio \
        file \
    && rm -rf /var/lib/apt/lists/*

COPY --from=zword-build /out/bin/zword /usr/local/bin/zword

WORKDIR /module

COPY requirements.txt ./
RUN pip3 install --no-cache-dir -r requirements.txt

COPY decompile.py /module/
COPY config.yaml /module/

ENV REDIS_URL=redis://redis:6379
ENV ZWORD_WORKERS=4 \
    ZWORD_ELF_TIMEOUT=900 \
    ZWORD_MAX_ELF_MB=128 \
    ZWORD_MAX_ELFS=500

CMD ["python3", "decompile.py"]