# backend/Dockerfile
FROM python:3.11

WORKDIR /app
# Build context is ./backend, so copy everything into /app
COPY . /app/

# Install backend requirements
RUN pip install --upgrade pip && pip install -r requirements.txt

# Start the server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
