FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Le conteneur envoie une mesure puis s'arrête
CMD ["python", "app.py"]
