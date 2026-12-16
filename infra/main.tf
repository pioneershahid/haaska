terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region              = var.aws_region
  allowed_account_ids = [var.aws_account_id]
}

variable "aws_account_id" {
  description = "AWS account that owns this installation."
  type        = string
}

variable "aws_region" {
  description = "Lambda region for the Alexa skill's market."
  type        = string
  default     = "eu-west-1"
}

variable "alexa_skill_id" {
  description = "Alexa development skill allowed to invoke Haaska."
  type        = string
}

variable "alexa_permission_sid" {
  description = "Lambda permission statement ID. Use the existing SID when importing."
  type        = string
  default     = "AllowAlexaSmartHome"
}
