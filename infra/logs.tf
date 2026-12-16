resource "aws_cloudwatch_log_group" "haaska" {
  deletion_protection_enabled = false
  kms_key_id                  = null
  log_group_class             = "STANDARD"
  name                        = "/aws/lambda/haaska"
  name_prefix                 = null
  region                      = var.aws_region
  retention_in_days           = 0
  skip_destroy                = false
  tags                        = {}
}

