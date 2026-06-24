FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py .
ENV PORT=8080
CMD exec gunicorn --bind :$PORT --workers 2 --timeout 180 server:app
