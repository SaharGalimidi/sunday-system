FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY operator.py .
RUN useradd -m kopfuser
USER kopfuser
CMD ["kopf", "run", "/app/operator.py", "--verbose"]
