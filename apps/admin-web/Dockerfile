FROM node:22-alpine AS build

WORKDIR /workspace

COPY package.json package-lock.json ./
COPY apps/admin-web/package.json apps/admin-web/package.json
COPY packages/ui-kit/package.json packages/ui-kit/package.json
COPY packages/api-client/package.json packages/api-client/package.json

RUN npm ci

COPY apps/admin-web ./apps/admin-web
COPY packages/ui-kit ./packages/ui-kit
COPY packages/api-client ./packages/api-client

ARG VITE_API_BASE_URL=http://localhost:8000/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
ARG NODE_OPTIONS=--max-old-space-size=768
ENV NODE_OPTIONS=${NODE_OPTIONS}

RUN npm run build:docker --workspace @xg-one/admin-web

FROM nginx:1.27-alpine AS runtime

COPY apps/admin-web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/apps/admin-web/dist /usr/share/nginx/html

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
