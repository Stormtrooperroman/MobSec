FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        rpm \
        rpm2cpio \
        cpio \
        file \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /module

COPY requirements.txt ./
RUN pip3 install --no-cache-dir -r requirements.txt

COPY decompile.py /module/
COPY config.yaml /module/

ENV REDIS_URL=redis://redis:6379

CMD ["python3", "decompile.py"]
