resource "aws_iam_role_policy_attachment" "haaska_basic_execution" {
  role       = aws_iam_role.haaska.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role" "haaska" {
  assume_role_policy = jsonencode({
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
    Version = "2012-10-17"
  })
  description           = "Allows Lambda functions to call AWS services on your behalf."
  force_detach_policies = false
  max_session_duration  = 3600
  name                  = "lambda_basic_execution"
  name_prefix           = null
  path                  = "/"
  permissions_boundary  = null
  tags                  = {}
}

