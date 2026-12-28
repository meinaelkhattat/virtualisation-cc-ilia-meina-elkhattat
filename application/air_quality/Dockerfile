FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Aucun port exposé : le service consomme des messages RabbitMQ
CMD ["python", "app.py"]
