#!/usr/bin/env bash
set -euo pipefail

STACK_NAME="${STACK_NAME:-missedcall-cloud}"
REGION="${AWS_REGION:-ap-south-1}"

echo "==> [1/4] Building & deploying AWS SAM stack ($STACK_NAME in $REGION)..."
sam build
sam deploy --stack-name "$STACK_NAME" --region "$REGION" --no-confirm-changeset --resolve-s3 --capabilities CAPABILITY_IAM

get_output() {
  aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" \
    --output text
}

API_URL=$(get_output "ApiEndpoint")
BUCKET_NAME=$(get_output "FrontendBucketName")
CF_DIST_ID=$(get_output "CloudFrontDistributionId")
CF_URL=$(get_output "CloudFrontURL")

echo "==> API Endpoint: $API_URL"
echo "==> S3 Bucket:    $BUCKET_NAME"
echo "==> CloudFront:   $CF_URL"

echo "==> [2/4] Building React + Vite frontend with VITE_API_URL=$API_URL..."
pushd frontend >/dev/null
npm ci
VITE_API_URL="$API_URL" npm run build
popd >/dev/null

echo "==> [3/4] Syncing dist/ to s3://$BUCKET_NAME..."
aws s3 sync frontend/dist/ "s3://$BUCKET_NAME/" --delete --region "$REGION"

echo "==> [4/4] Invalidating CloudFront cache ($CF_DIST_ID)..."
aws cloudfront create-invalidation --distribution-id "$CF_DIST_ID" --paths "/*" >/dev/null

echo ""
echo "Deployment complete!"
echo "Live CloudFront URL: $CF_URL"
echo "API Health Check:    $API_URL/health"
