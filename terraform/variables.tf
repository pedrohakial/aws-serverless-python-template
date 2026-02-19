variable "project_name" {
  description = "Project name — used as prefix for all resources"
  type        = string
  default     = "serverless-api"
}

variable "environment" {
  description = "Deployment environment (dev / staging / prod)"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging, or prod"
  }
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "lambda_memory_mb" {
  description = "Lambda memory in MB"
  type        = number
  default     = 512
}

variable "lambda_timeout_seconds" {
  description = "Lambda execution timeout"
  type        = number
  default     = 29 # API Gateway max is 29s
}

variable "lambda_reserved_concurrency" {
  description = "Reserved concurrency units (-1 = unreserved)"
  type        = number
  default     = -1
}

variable "db_instance_class" {
  description = "RDS instance type"
  type        = string
  default     = "db.t4g.micro"
}

variable "db_name" {
  description = "PostgreSQL database name"
  type        = string
  default     = "appdb"
}

variable "db_username" {
  description = "PostgreSQL master username"
  type        = string
  default     = "appuser"
  sensitive   = true
}

variable "db_password" {
  description = "PostgreSQL master password (use Secrets Manager in prod)"
  type        = string
  sensitive   = true
}

variable "vpc_id" {
  description = "VPC where Lambda and RDS will be deployed"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnets for Lambda and RDS"
  type        = list(string)
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  type        = number
  default     = 14
}

variable "ecr_image_uri" {
  description = "ECR image URI for Lambda container deployment"
  type        = string
  default     = ""
}

locals {
  prefix = "${var.project_name}-${var.environment}"
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}
