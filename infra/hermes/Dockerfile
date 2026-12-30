# Pinned native Hermes v1.1.2 + the JARVIS gateway. Every remote input is digest-checked.
# Debian ships SQLite 3.46.1, which has the upstream WAL-reset corruption bug, so the
# same pinned SQLite that Hermes' own Dockerfile builds is built here.
FROM python:3.14-slim@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f AS build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:0e9483900e92cd5de8fd48d16bf9200145a61f7fd5be542a5ac81d8a9516eb9c \
    https://sqlite.org/2026/sqlite-autoconf-3530400.tar.gz /tmp/sqlite.tar.gz
RUN mkdir /tmp/sqlite && tar xzf /tmp/sqlite.tar.gz -C /tmp/sqlite --strip-components=1 && cd /tmp/sqlite && \
    CFLAGS="-O2 -DSQLITE_ENABLE_FTS3 -DSQLITE_ENABLE_FTS4 -DSQLITE_ENABLE_FTS5 -DSQLITE_ENABLE_RTREE" \
    ./configure --prefix=/opt/sqlite --disable-static >/dev/null && make -j4 >/dev/null && make install >/dev/null
ADD --checksum=sha256:edc01b99b4df89efab73c3e91d63f94e868a0cd0489844ebe51d9565f420a8c2 \
    https://codeload.github.com/NousResearch/hermes-agent/tar.gz/d8778557d325ba4ad5c7da02ec9717c7e7b72e66 /tmp/hermes.tar.gz
RUN mkdir -p /opt/hermes && tar xzf /tmp/hermes.tar.gz -C /opt/hermes --strip-components=1 && \
    rm -rf /opt/hermes/website /opt/hermes/apps /opt/hermes/assets /opt/hermes/ui-tui
COPY infra/hermes/requirements.lock /tmp/requirements.lock
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir --require-hashes --only-binary :all: -r /tmp/requirements.lock

FROM python:3.14-slim@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f
COPY --from=build /opt/sqlite/lib /opt/sqlite/lib
COPY --from=build /opt/venv /opt/venv
COPY --from=build /opt/hermes /opt/hermes
# One identity per trust domain. Only `control` ever owns Hermes state.
RUN groupadd -g 10001 control && useradd -u 10001 -g 10001 -M -s /usr/sbin/nologin control && \
    groupadd -g 11001 proja && useradd -u 11001 -g 11001 -M -s /usr/sbin/nologin proja && \
    install -d -o 10001 -g 10001 -m 0700 /state
COPY jarvis /opt/jarvis/jarvis
ENV LD_LIBRARY_PATH=/opt/sqlite/lib PATH=/opt/venv/bin:/usr/local/bin:/usr/bin:/bin \
    PYTHONPATH=/opt/jarvis:/opt/hermes PYTHONDONTWRITEBYTECODE=1 HOME=/state HERMES_HOME=/state/hermes
WORKDIR /opt/jarvis
USER 10001:10001
CMD ["python", "-m", "jarvis.gateway", "--state", "/state", "--principals", "/run/secrets/principals", "--host", "0.0.0.0"]
