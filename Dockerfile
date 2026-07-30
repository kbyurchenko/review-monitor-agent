FROM python:3.12-slim
RUN pip install --no-cache-dir requests==2.32.3
WORKDIR /app
# code is bind-mounted at runtime (compose) — keeps image generic
CMD ["python", "main.py"]
