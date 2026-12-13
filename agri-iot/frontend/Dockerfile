# Étape 1 : construction de l'application React (fichiers statiques dans /app/dist)
FROM node:20-alpine AS construction
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund && test -x node_modules/.bin/vite
COPY . .
RUN npm run build

# Étape 2 : serveur web nginx qui sert le site et relaie /api vers la gateway.
# Tout vient de l'étape 1 (rien n'est relu depuis le dossier) : build plus fiable sous Windows.
FROM nginx:1.27-alpine
COPY --from=construction /app/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=construction /app/dist /usr/share/nginx/html
EXPOSE 80
