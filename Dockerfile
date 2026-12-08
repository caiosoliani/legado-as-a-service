FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Dependências primeiro: só são reinstaladas quando o requirements.txt muda.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY src ./src
RUN pip install --no-cache-dir --no-deps .

RUN useradd --system --no-create-home scionforge
USER scionforge

# Exige banco e senha para ligar. As migrações rodam no GitHub Actions, não aqui.
ENV AMBIENTE=prod
# O Render informa a porta em PORT.
CMD ["sh", "-c", "exec uvicorn legacyaas.adapters.inbound.api.app:app --host 0.0.0.0 --port ${PORT:-10000}"]
