# Next.js web container.
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json ./
# Use npm here instead of yarn because the lockfile isn't committed in this MVP.
RUN npm install --legacy-peer-deps

FROM node:20-alpine AS runner
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .

ENV NEXT_TELEMETRY_DISABLED=1 \
    NODE_ENV=production

RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
