# Image de base Python
FROM python:3.11-slim

# Répertoire de travail dans le conteneur
WORKDIR /app

# Copier le fichier des dépendances
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code de l'API
COPY app.py .

# Copier la documentation OpenAPI
COPY openapi.yaml .

# Déclarer le port utilisé par Flask
EXPOSE 5000

# Démarrer l'application
CMD ["python", "app.py"]