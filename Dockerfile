FROM python:3.13-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e ".[server]" && useradd -m app
USER app
ENV LANGRULES_BIND=0.0.0.0 PORT=8000
EXPOSE 8000
CMD ["langrules", "serve", "--http"]
