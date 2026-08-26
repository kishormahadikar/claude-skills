# Serverless API Module Outputs

output "lambda_function_name" {
  description = "Lambda function name"
  value       = aws_lambda_function.api.function_name
}

output "lambda_function_arn" {
  description = "Lambda function ARN"
  value       = aws_lambda_function.api.arn
}

output "api_gateway_id" {
  description = "API Gateway ID"
  value       = aws_apigatewayv2_api.main.id
}

output "api_gateway_endpoint" {
  description = "API Gateway endpoint URL"
  value       = aws_apigatewayv2_stage.main.invoke_url
}

output "dynamodb_table_name" {
  description = "DynamoDB table name"
  value       = var.enable_dynamodb ? aws_dynamodb_table.main[0].name : null
}

output "dynamodb_table_arn" {
  description = "DynamoDB table ARN"
  value       = var.enable_dynamodb ? aws_dynamodb_table.main[0].arn : null
}
