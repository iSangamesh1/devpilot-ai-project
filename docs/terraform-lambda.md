# Terraform: aws_lambda_function

## Basic Example

The `aws_lambda_function` resource creates a Lambda function. This example zips a local file with the `archive_file` data source and deploys it. The `source_code_hash` makes Terraform redeploy the function whenever the zip content changes.

```hcl
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "index.js"
  output_path = "lambda_function_payload.zip"
}
resource "aws_lambda_function" "example" {
  function_name    = "example"
  role             = aws_iam_role.lambda_role.arn
  handler          = "index.handler"
  runtime          = "nodejs20.x"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
}
```

## Required Arguments

Two arguments are always required: `function_name` and `role`, where `role` is the ARN of the IAM execution role. You must also provide the code, either as a local `filename`, or as `s3_bucket` and `s3_key`, or as a container image with `image_uri` and `package_type = "Image"`. For zip packages, `handler` and `runtime` are required as well.

## memory_size and timeout Arguments

Use `memory_size` to set memory in MB and `timeout` to set the maximum run time in seconds. In Terraform the defaults are 128 MB of memory and a timeout of 3 seconds. Lambda accepts memory from 128 MB to 10240 MB and a timeout up to 900 seconds. These defaults are lower than the Serverless Framework defaults, so functions that worked after a Serverless deploy may time out when moved to Terraform.

```hcl
resource "aws_lambda_function" "example" {
  function_name = "example"
  memory_size   = 512
  timeout       = 30
}
```

## Environment Variables in Terraform

Set environment variables with an `environment` block that contains a `variables` map. Terraform stores these values in its state file in plain text, so do not put secrets here. Read secrets at runtime from AWS Secrets Manager or Parameter Store instead.

```hcl
resource "aws_lambda_function" "example" {
  function_name = "example"
  environment {
    variables = {
      STAGE      = "dev"
      TABLE_NAME = "users"
    }
  }
}
```

## IAM Execution Role in Terraform

A Lambda function needs an IAM role that Lambda can assume. Create the role with a trust policy for `lambda.amazonaws.com`, then attach the AWS managed policy `AWSLambdaBasicExecutionRole` so the function can write logs to CloudWatch.

```hcl
resource "aws_iam_role" "lambda_role" {
  name = "example-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}
resource "aws_iam_role_policy_attachment" "logs" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}
```

## Attributes Reference

After creation, the resource exposes attributes you can use in other resources. `arn` is the function ARN. `invoke_arn` is the ARN used to connect the function to API Gateway integrations. `qualified_arn` is the ARN of the published version, and `version` is the latest published version number. Reference them like `aws_lambda_function.example.arn`.