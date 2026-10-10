#!/usr/bin/env bash
# Deploy Gemini Safari Agent to Google Cloud Run
set -e

# Configuration (override with environment variables or set defaults)
PROJECT_ID="${PROJECT_ID:-your-gcp-project-id}"
REGION="${LOCATION:-europe-west1}"
SERVICE_NAME="${AGENT_SERVICE_NAME:-gemini-safari-agent}"
IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/agents-repo/${SERVICE_NAME}:latest"

echo "=== Building Agent Container Image ==="
gcloud builds submit --tag "${IMAGE_URI}" .

echo "=== Deploying to Cloud Run ==="
gcloud run deploy "${SERVICE_NAME}" \
    --image "${IMAGE_URI}" \
    --platform managed \
    --region "${REGION}" \
    --allow-unauthenticated \
    --no-cpu-throttling \
    --set-env-vars="FIRESTORE_ID=${FIRESTORE_ID:-gemini-safari-db},PROJECT_ID=${PROJECT_ID},GOOGLE_GENAI_USE_ENTERPRISE=false,GEMINI_API_KEY=${GEMINI_API_KEY}" \
    --session-affinity \
    --min-instances=1 \
    --timeout=300 \
    --port=8080

echo "=== Deployment Complete ==="
