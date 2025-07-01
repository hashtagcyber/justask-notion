#!/bin/bash

# JustAsk Security - Build and Push Script
# This script builds and pushes the JustAsk Security application to GitHub Container Registry

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
IMAGE_NAME=
TAG="latest"
PLATFORM="linux/amd64"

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
            print_warning "Please edit .env file with your actual configuration before building."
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

# Function to check if user is logged into GitHub Container Registry
check_ghcr_auth() {
    if ! docker info | grep -q "ghcr.io"; then
        print_warning "You may not be logged into GitHub Container Registry."
        print_warning "To login, run: echo \$GITHUB_TOKEN | docker login ghcr.io -u USERNAME --password-stdin"
        print_warning "Or use: docker login ghcr.io"
        echo ""
        read -p "Press Enter to continue, or Ctrl+C to login first..."
    fi
}

# Function to build the Docker image for AMD64
build_image() {
    print_status "Building Docker image for ${PLATFORM}..."
    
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
    
    # Build with environment variables as build args for AMD64 platform
    docker build \
        --no-cache \
        --platform ${PLATFORM} \
        --build-arg DESCOPE_PROJECT_ID="${DESCOPE_PROJECT_ID}" \
        --build-arg API_BASE_URL="${API_BASE_URL:-http://localhost:8000}" \
        -t ${IMAGE_NAME}:${TAG} .
    
    print_success "Docker image built successfully for ${PLATFORM}"
}

# Function to push the image to GitHub Container Registry
push_image() {
    print_status "Pushing image to GitHub Container Registry..."
    
    docker push ${IMAGE_NAME}:${TAG}
    
    print_success "Image pushed successfully to ${IMAGE_NAME}:${TAG}"
}

# Function to show build info
show_info() {
    echo ""
    print_success "JustAsk Security image has been built and pushed!"
    echo ""
    echo "🐳 Image: ${IMAGE_NAME}:${TAG}"
    echo "🏗️  Platform: ${PLATFORM}"
    echo ""
    echo "📋 Useful commands:"
    echo "  Pull image:    docker pull ${IMAGE_NAME}:${TAG}"
    echo "  Run image:     docker run -p 8000:8000 --env-file .env ${IMAGE_NAME}:${TAG}"
    echo "  View tags:     docker images ${IMAGE_NAME}"
    echo ""
}

# Function to handle cleanup on script exit
cleanup() {
    if [ $? -ne 0 ]; then
        print_error "Script failed."
    fi
}

# Set up cleanup trap
trap cleanup EXIT

# Main execution
main() {
    echo "🚀 JustAsk Security - Build and Push Script"
    echo "==========================================="
    echo ""
    
    # Check prerequisites
    check_docker
    check_env_file
    check_ghcr_auth
    
    # Build and push
    build_image
    push_image
    
    # Show info
    show_info
}

# Parse command line arguments
case "${1:-}" in
    "build")
        check_docker
        check_env_file
        build_image
        ;;
    "push")
        check_docker
        check_ghcr_auth
        push_image
        ;;
    "tag")
        if [ -z "$2" ]; then
            print_error "Please provide a tag: $0 tag <tag>"
            exit 1
        fi
        TAG="$2"
        print_status "Using tag: ${TAG}"
        main
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [command] [options]"
        echo ""
        echo "Commands:"
        echo "  (no args)  Build and push the application image"
        echo "  build      Build the Docker image only (AMD64)"
        echo "  push       Push the image to GitHub Container Registry"
        echo "  tag <tag>  Build and push with a specific tag"
        echo "  help       Show this help message"
        echo ""
        echo "Environment:"
        echo "  The script will use .env file for build arguments"
        echo "  Make sure you're logged into GitHub Container Registry"
        echo ""
        echo "Example:"
        echo "  $0 tag v1.0.0"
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