#!/bin/bash

# Medical RAG Chat - Development Script
# Script untuk development dengan hot reload

echo "🏥 Starting Medical RAG Chat - Development Mode"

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

# Build and start services
echo "🔨 Building and starting services..."
docker-compose up --build

echo "✅ Medical RAG Chat is running!"
echo "🌐 Streamlit App: http://localhost:8501"
echo "📡 Webhook Server: http://localhost:8502"
echo "🔄 Redis: localhost:6717"