FROM python:3.12-slim

ARG JADX_VERSION=1.5.7

# Install required system packages
RUN apt-get update && \
    apt-get install -y \
    wget \
    unzip \
    procps \
    openjdk-21-jdk \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /module

# Copy and install Python requirements
COPY requirements.txt ./
RUN pip3 install --no-cache-dir -r requirements.txt

# Download and setup JADX
RUN wget https://github.com/skylot/jadx/releases/download/v${JADX_VERSION}/jadx-${JADX_VERSION}.zip && \
    mkdir -p /opt/jadx && \
    unzip jadx-${JADX_VERSION}.zip -d /opt/jadx && \
    rm jadx-${JADX_VERSION}.zip && \
    chmod +x /opt/jadx/bin/jadx

# Add JADX to PATH
ENV PATH=$PATH:/opt/jadx/bin

# Copy application files
COPY decompile.py /module/
COPY config.yaml /module/


# Set environment variables
ENV REDIS_URL=redis://redis:6379

# Run the module
CMD ["python3", "decompile.py"]