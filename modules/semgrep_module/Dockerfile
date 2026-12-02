FROM python:3.12-slim AS rules
ARG RULES_VERSION=v0.2.0
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && git clone --branch $RULES_VERSION --depth 1 \
       https://github.com/Stormtrooperroman/MobSec-Semgrep-Mobile-Rules /tmp/semgrep_rules

FROM python:3.12-slim
WORKDIR /module
COPY requirements.txt ./
RUN pip3 install --no-cache-dir -r requirements.txt
COPY semgrep_scan.py config.yaml ./
COPY --from=rules /tmp/semgrep_rules/rules ./rules
CMD ["python3", "semgrep_scan.py"]