# Sandbox for project workers and the verifier. No Hermes code, no credentials, no state.
FROM python:3.14-slim@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* && \
    for u in 11001 11002 12001; do groupadd -g $u u$u && useradd -u $u -g $u -M -s /usr/sbin/nologin u$u; done && \
    install -d -o 11001 -g 11001 -m 0700 /work/a && install -d -o 11002 -g 11002 -m 0700 /work/b
COPY jarvis /opt/jarvis/jarvis
ENV PYTHONPATH=/opt/jarvis PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
USER 12001:12001
CMD ["sleep", "infinity"]
