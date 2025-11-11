#!/usr/bin/env bash
set -euo pipefail
: "${AWS_REGION:=us-east-1}"
: "${S3_BUCKET:=images-bucket}"
: "${DDB_TABLE:=images-table}"
AWS="aws --endpoint-url=http://localhost:4566 --region ${AWS_REGION}"
echo "Creating S3 bucket: ${S3_BUCKET}"
$AWS s3api create-bucket --bucket "${S3_BUCKET}" >/dev/null 2>&1 || true
echo "Creating DynamoDB table: ${DDB_TABLE}"
$AWS dynamodb create-table --table-name "${DDB_TABLE}" --billing-mode PAY_PER_REQUEST   --attribute-definitions AttributeName=image_id,AttributeType=S AttributeName=user_id,AttributeType=S   --key-schema AttributeName=image_id,KeyType=HASH   --global-secondary-indexes '[{"IndexName":"user_id-index","KeySchema":[{"AttributeName":"user_id","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"},"ProvisionedThroughput":{"ReadCapacityUnits":1,"WriteCapacityUnits":1}}]' >/dev/null 2>&1 || true
echo "Bootstrap complete."
