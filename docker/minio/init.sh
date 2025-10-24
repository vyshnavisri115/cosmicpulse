#!/bin/bash
# MinIO Initialization Script
# Creates default buckets for CosmicPulse

set -e

echo "Waiting for MinIO to be ready..."
until curl -s http://localhost:9000/minio/health/live > /dev/null 2>&1; do
  sleep 1
done

echo "MinIO is ready. Creating buckets..."

# Install MinIO client if not present
if ! command -v mc &> /dev/null; then
    echo "MinIO client (mc) not found. Please install it:"
    echo "  macOS: brew install minio/stable/mc"
    echo "  Linux: wget https://dl.min.io/client/mc/release/linux-amd64/mc && chmod +x mc"
    exit 1
fi

# Configure MinIO client alias
mc alias set local http://localhost:9000 cosmic cosmic123

# Create buckets
echo "Creating bucket: skymaps"
mc mb local/skymaps --ignore-existing

echo "Creating bucket: fits-files"
mc mb local/fits-files --ignore-existing

echo "Creating bucket: notebooks"
mc mb local/notebooks --ignore-existing

echo "Creating bucket: archives"
mc mb local/archives --ignore-existing

# Set bucket policies (public read for development)
echo "Setting bucket policies..."
mc anonymous set download local/skymaps
mc anonymous set download local/fits-files

# Set bucket versioning for important data
echo "Enabling versioning..."
mc version enable local/skymaps
mc version enable local/fits-files

echo "✓ MinIO initialization complete!"
echo ""
echo "Available buckets:"
mc ls local

