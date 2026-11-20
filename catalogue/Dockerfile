FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Exécution sans les droits root (bonne pratique de sécurité)
RUN useradd --system --uid 1001 appuser
USER appuser

EXPOSE 5001

# Serveur WSGI de production (Gunicorn) à la place du serveur de développement Flask
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "2", "--access-logfile", "-", "app:app"]
