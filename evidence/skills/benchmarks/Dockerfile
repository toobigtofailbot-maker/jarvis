FROM jarvis-sandbox:dev
USER root
RUN python -m venv /venv && /venv/bin/pip install --no-cache-dir mcp==2.4.1 fastmcp==4.2.12 pydantic-ai-slim==2.85.0 huggingface_hub==2.9.0 textual==8.2.8 pandas==3.1.2
USER nobody
