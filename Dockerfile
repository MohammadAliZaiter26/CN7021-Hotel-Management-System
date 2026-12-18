FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m hotel && mkdir -p /app/instance && chown -R hotel:hotel /app
USER hotel
EXPOSE 5000
CMD ["python", "run.py"]
