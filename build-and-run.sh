#!/bin/bash

# JustAsk Security - Build and Run Script
# This script builds and runs the JustAsk Security application

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
IMAGE_NAME="justask-security"
CONTAINER_NAME="justask-security-app"
PORT=8000

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    print_success "Docker is running"
}

# Function to check if .env file exists
check_env_file() {
    if [ ! -f ".env" ]; then
        print_warning ".env file not found. Creating from .env.example..."
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_warning "Please edit .env file with your actual configuration before running."
            print_warning "Required variables:"
            print_warning "  - DESCOPE_PROJECT_ID"
            print_warning "  - SECRET_KEY"
            print_warning "  - DATABASE_URL"
            print_warning ""
            print_warning "Optional variables (for single-tenant deployments):"
            print_warning "  - NOTION_API_KEY"
            print_warning "  - OPENAI_API_KEY"
            print_warning "  - DEFAULT_REVIEW_PROMPT"
            echo ""
            read -p "Press Enter to continue after editing .env file, or Ctrl+C to cancel..."
        else
            print_error ".env.example file not found. Please create a .env file manually."
            exit 1
        fi
    fi
}

# Function to stop and remove existing container
cleanup_existing() {
    if docker ps -a --format "table {{.Names}}" | grep -q "^${CONTAINER_NAME}$"; then
        print_status "Stopping existing container..."
        docker stop ${CONTAINER_NAME} > /dev/null 2>&1 || true
        print_status "Removing existing container..."
        docker rm ${CONTAINER_NAME} > /dev/null 2>&1 || true
    fi
}

# Function to build the Docker image
build_image() {
    print_status "Building Docker image..."
    
    # Load environment variables for build args (safely)
    if [ -f ".env" ]; then
        # Export variables from .env file, excluding comments and empty lines
        while IFS= read -r line; do
            # Skip comments and empty lines
            if [[ ! "$line" =~ ^[[:space:]]*# ]] && [[ -n "$line" ]]; then
                export "$line"
            fi
        done < .env
    fi
    
    # Build with environment variables as build args
    docker build \
        --no-cache \
        --build-arg DESCOPE_PROJECT_ID="${DESCOPE_PROJECT_ID}" \
        --build-arg API_BASE_URL="${API_BASE_URL:-http://localhost:8000}" \
        -t ${IMAGE_NAME} .
    
    print_success "Docker image built successfully"
}

# Function to run the container
run_container() {
    print_status "Starting container..."
    
    # Create data directory if it doesn't exist
    mkdir -p ./data
    
    docker run -d \
        --name ${CONTAINER_NAME} \
        -p ${PORT}:8000 \
        --env-file .env \
        -v $(pwd)/data:/app/data \
        --restart unless-stopped \
        ${IMAGE_NAME}
    
    print_success "Container started successfully"
}

# Function to check if container is healthy
check_health() {
    print_status "Waiting for application to start..."
    
    # Wait for container to be ready
    for i in {1..30}; do
        if docker ps --format "table {{.Names}}" | grep -q "^${CONTAINER_NAME}$"; then
            if curl -f http://localhost:${PORT}/health > /dev/null 2>&1; then
                print_success "Application is healthy and ready!"
                return 0
            fi
        fi
        sleep 2
    done
    
    print_error "Application failed to start within 60 seconds"
    print_status "Container logs:"
    docker logs ${CONTAINER_NAME}
    return 1
}

# Function to show application info
show_info() {
    echo ""
    print_success "JustAsk Security is now running!"
    echo ""
    echo "🌐 Application URL: http://localhost:${PORT}"
    echo "📊 Health Check: http://localhost:${PORT}/health"
    echo "📝 API Docs: http://localhost:${PORT}/docs"
    echo ""
    echo "📋 Useful commands:"
    echo "  View logs:     docker logs -f ${CONTAINER_NAME}"
    echo "  Stop app:      docker stop ${CONTAINER_NAME}"
    echo "  Restart app:   docker restart ${CONTAINER_NAME}"
    echo "  Remove app:    docker rm -f ${CONTAINER_NAME}"
    echo ""
}

# Function to handle cleanup on script exit
cleanup() {
    if [ $? -ne 0 ]; then
        print_error "Script failed. Cleaning up..."
        docker stop ${CONTAINER_NAME} > /dev/null 2>&1 || true
        docker rm ${CONTAINER_NAME} > /dev/null 2>&1 || true
    fi
}

# Set up cleanup trap
trap cleanup EXIT

# Main execution
main() {
    echo "🚀 JustAsk Security - Build and Run Script"
    echo "=========================================="
    echo ""
    
    # Check prerequisites
    check_docker
    check_env_file
    
    # Clean up existing container
    cleanup_existing
    
    # Build and run
    build_image
    run_container
    
    # Check health
    if check_health; then
        show_info
    else
        exit 1
    fi
}

# Parse command line arguments
case "${1:-}" in
    "build")
        check_docker
        build_image
        ;;
    "run")
        check_docker
        check_env_file
        cleanup_existing
        run_container
        check_health && show_info
        ;;
    "stop")
        print_status "Stopping container..."
        docker stop ${CONTAINER_NAME} > /dev/null 2>&1 || true
        print_success "Container stopped"
        ;;
    "logs")
        docker logs -f ${CONTAINER_NAME}
        ;;
    "clean")
        print_status "Cleaning up containers and images..."
        docker stop ${CONTAINER_NAME} > /dev/null 2>&1 || true
        docker rm ${CONTAINER_NAME} > /dev/null 2>&1 || true
        docker rmi ${IMAGE_NAME} > /dev/null 2>&1 || true
        print_success "Cleanup completed"
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  (no args)  Build and run the application"
        echo "  build      Build the Docker image only"
        echo "  run        Run the container (assumes image exists)"
        echo "  stop       Stop the running container"
        echo "  logs       Show container logs"
        echo "  clean      Stop and remove container, remove image"
        echo "  help       Show this help message"
        ;;
    "")
        main
        ;;
    *)
        print_error "Unknown command: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac 