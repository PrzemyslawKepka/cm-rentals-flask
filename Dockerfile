FROM python:3.11-slim

WORKDIR /app

# Install system dependencies if needed
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose port 8500 for Flask/Gunicorn
EXPOSE 8500

# Run with Gunicorn for production
CMD ["gunicorn", "--bind", "0.0.0.0:8500", "--workers", "2", "--timeout", "60", "wsgi:app"]
