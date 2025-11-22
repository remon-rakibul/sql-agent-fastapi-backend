#!/bin/bash
set -e

echo "🚀 Starting SQL Agent FastAPI Backend..."

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL..."
until pg_isready -h ${DATABASE_URL#*@} -U langchain 2>/dev/null; do
  sleep 1
done
echo "✅ PostgreSQL is ready!"

# Run database migrations
echo "🔄 Running database migrations..."
alembic upgrade head || {
  echo "⚠️  Migration failed or no migrations to run"
}

# Start the application
echo "🎯 Starting FastAPI application..."
exec python run.py

