FROM node:20-alpine

WORKDIR /app

# Install pnpm globally (for compatibility)
RUN npm install -g pnpm

# Copy template with ALL packages pre-defined
COPY template/ /app/project/

# Install all packages during image build (caches all dependencies)
# Using npm to support package overrides
RUN cd /app/project && npm install

# Copy sync agent + entrypoint
COPY sync-agent.js /app/sync-agent.js
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 5173 3001

ENTRYPOINT ["/app/entrypoint.sh"]
