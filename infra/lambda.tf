variable "lambda_zip" {
  description = "Private Lambda ZIP path, relative to infra/ unless absolute."
  type        = string
}

resource "aws_lambda_permission" "alexa" {
  action                   = "lambda:InvokeFunction"
  event_source_token       = var.alexa_skill_id
  function_name            = aws_lambda_function.haaska.function_name
  function_url_auth_type   = null
  invoked_via_function_url = null
  principal                = "alexa-connectedhome.amazon.com"
  principal_org_id         = null
  qualifier                = null
  region                   = var.aws_region
  source_account           = null
  source_arn               = null
  statement_id             = var.alexa_permission_sid
  statement_id_prefix      = null
}

resource "aws_lambda_function" "haaska" {
  architectures                        = ["x86_64"]
  code_signing_config_arn              = null
  description                          = null
  function_name                        = "haaska"
  handler                              = "haaska.event_handler"
  filename                             = var.lambda_zip
  source_code_hash                     = filebase64sha256(var.lambda_zip)
  kms_key_arn                          = null
  layers                               = []
  memory_size                          = 128
  package_type                         = "Zip"
  publish                              = null
  publish_to                           = null
  region                               = var.aws_region
  replace_security_groups_on_destroy   = null
  replacement_security_group_ids       = null
  reserved_concurrent_executions       = -1
  role                                 = aws_iam_role.haaska.arn
  runtime                              = "python3.13"
  s3_object_version                    = null
  skip_destroy                         = false
  source_kms_key_arn                   = null
  tags                                 = {}
  timeout                              = 3
  use_resource_timeout_for_propagation = null
  ephemeral_storage {
    size = 512
  }
  logging_config {
    application_log_level = null
    log_format            = "Text"
    log_group             = aws_cloudwatch_log_group.haaska.name
    system_log_level      = null
  }
  tracing_config {
    mode = "PassThrough"
  }

  lifecycle {
    ignore_changes = [environment]
  }
}

