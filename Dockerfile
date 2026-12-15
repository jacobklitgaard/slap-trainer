FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

# Dependencies first, so Docker can cache this layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY .streamlit ./.streamlit

EXPOSE 8501
CMD ["uv", "run", "--no-sync", "streamlit", "run", "src/bassgen/app.py", \
     "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]