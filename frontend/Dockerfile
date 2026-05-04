FROM node:18-alpine

WORKDIR /app

# Install deps before copying source so this layer is cached between code-only changes.
# package-lock.json is included so you get the exact same versions every time.
COPY package*.json ./
RUN npm install

# Copy everything except what's in .dockerignore (node_modules stays out).
COPY . .

EXPOSE 3000

# CRA dev server — hot reload works because the src/ folder is volume-mounted.
CMD ["npm", "start"]
