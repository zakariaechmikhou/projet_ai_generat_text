# Image du frontend (phase 18) : construction avec Node, puis service des fichiers statiques par nginx.
# Contexte de construction : le dossier frontend/.

# --- Étape 1 : construction (npm run build → dist/) ---
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# L'API est servie par le MÊME nginx sous /api : même origine → pas de CORS, pas d'URL en dur.
ENV VITE_API_URL=/api
RUN npm run build

# --- Étape 2 : image finale légère (nginx + fichiers statiques, sans Node ni node_modules) ---
FROM nginx:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
