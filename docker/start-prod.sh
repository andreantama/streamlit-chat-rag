#!/bin/bash

# Medical RAG Chat - Production Script
# Script untuk production deployment

echo "🏥 Starting Medical RAG Chat - Production Mode"

# Check if Docker and Docker Compose are installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Stop existing containers
echo "🛑 Stopping existing containers..."
docker-compose down

# Remove old images (optional)
read -p "🗑️ Remove old Docker images? (y/N): " remove_images
if [[ $remove_images =~ ^[Yy]$ ]]; then
    docker system prune -f
fi

# Build and start services in detached mode
echo "🔨 Building and starting services in production mode..."
docker-compose up --build -d

# Show status
echo "📊 Checking service status..."
docker-compose ps

echo ""
echo "✅ Medical RAG Chat is running in production mode!"
echo "🌐 Streamlit App: http://localhost:8501"
echo "📡 Webhook Server: http://localhost:8502"
echo "🔄 Redis: localhost:6717"
echo ""
echo "📋 Useful commands:"
echo "  docker-compose logs -f          # View logs"
echo "  docker-compose down             # Stop services"
echo "  docker-compose restart          # Restart services"
echo "  docker-compose exec app bash    # Access app container"