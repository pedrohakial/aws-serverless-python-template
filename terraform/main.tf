terraform {
  required_version = ">= 1.7"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  # Uncomment for remote state (recommended for team environments)
  # backend "s3" {
  #   bucket         = "your-terraform-state-bucket"
  #   key            = "serverless-api/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "terraform-state-lock"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.common_tags
  }
}

# ──────────────────────────────────────────────
# S3 Bucket (application storage)
# ──────────────────────────────────────────────
resource "aws_s3_bucket" "app" {
  bucket        = "${local.prefix}-storage-${random_id.suffix.hex}"
  force_destroy = var.environment != "prod"
}

resource "aws_s3_bucket_versioning" "app" {
  bucket = aws_s3_bucket.app.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "app" {
  bucket = aws_s3_bucket.app.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "app" {
  bucket                  = aws_s3_bucket.app.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "random_id" "suffix" {
  byte_length = 4
}

# ──────────────────────────────────────────────
# SQS Queue
# ──────────────────────────────────────────────
resource "aws_sqs_queue" "dead_letter" {
  name                      = "${local.prefix}-dlq"
  message_retention_seconds = 1209600 # 14 days
}

resource "aws_sqs_queue" "main" {
  name                       = "${local.prefix}-queue"
  visibility_timeout_seconds = 60
  message_retention_seconds  = 86400 # 1 day
  receive_wait_time_seconds  = 20    # long polling

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dead_letter.arn
    maxReceiveCount     = 3
  })
}

# ──────────────────────────────────────────────
# SQS Worker Lambda (separate from API Lambda)
# ──────────────────────────────────────────────
resource "aws_lambda_event_source_mapping" "sqs_worker" {
  event_source_arn                   = aws_sqs_queue.main.arn
  function_name                      = aws_lambda_function.worker.arn
  batch_size                         = 10
  maximum_batching_window_in_seconds = 5
  bisect_batch_on_function_error     = true

  function_response_types = ["ReportBatchItemFailures"]
}

# ──────────────────────────────────────────────
# Secrets Manager
# ──────────────────────────────────────────────
resource "aws_secretsmanager_secret" "app" {
  name                    = "${local.prefix}/app-secrets"
  recovery_window_in_days = var.environment == "prod" ? 30 : 0
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({
    DATABASE_URL = "postgresql+asyncpg://${var.db_username}:${var.db_password}@${aws_db_instance.main.endpoint}/${var.db_name}"
    SECRET_KEY   = random_password.jwt_secret.result
  })
}

resource "random_password" "jwt_secret" {
  length  = 64
  special = true
}

# ──────────────────────────────────────────────
# Outputs
# ──────────────────────────────────────────────
output "api_endpoint" {
  description = "API Gateway invoke URL"
  value       = "${aws_apigatewayv2_api.main.api_endpoint}/${var.environment}"
}

output "s3_bucket_name" {
  value = aws_s3_bucket.app.id
}

output "sqs_queue_url" {
  value = aws_sqs_queue.main.url
}

output "rds_endpoint" {
  value     = aws_db_instance.main.endpoint
  sensitive = true
}
