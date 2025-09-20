# frontend/Dockerfile
FROM node:22

# Prefer WASM fallback to avoid missing native lightningcss in containers
ENV LIGHTNINGCSS_IGNORE_NATIVE=1

WORKDIR /app
# Build context is ./frontend, so copy everything into /app
COPY . /app/

RUN npm install

EXPOSE 3000
CMD ["npm", "run", "dev"]
