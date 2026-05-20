FROM python:3.10-slim

WORKDIR /app

COPY . .

RUN pip install fastapi uvicorn

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "3_run_api:app", "--host", "0.0.0.0", "--port", "8000"]