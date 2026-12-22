FROM python:3.11-alpine
WORKDIR /app

# Ensure leads and data directories exist
RUN mkdir -p /app/data/leads

# Copy server code
COPY api/ /app/api/

ENV PYTHONUNBUFFERED=1
ENV DATA_DIR=/app/data
ENV DASHBOARD_PORT=8096

EXPOSE 8096

CMD ["python", "api/dashboard_server.py"]
