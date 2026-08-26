# CloudWatch Module Outputs

output "log_group_name" {
  description = "Name of the CloudWatch Log Group"
  value       = aws_cloudwatch_log_group.app.name
}

output "log_group_arn" {
  description = "ARN of the CloudWatch Log Group"
  value       = aws_cloudwatch_log_group.app.arn
}

output "critical_alarms_topic_arn" {
  description = "ARN of the SNS topic for critical alarms"
  value       = aws_sns_topic.critical_alarms.arn
}

output "warning_alarms_topic_arn" {
  description = "ARN of the SNS topic for warning alarms"
  value       = aws_sns_topic.warning_alarms.arn
}

output "dashboard_name" {
  description = "Name of the CloudWatch Dashboard"
  value       = aws_cloudwatch_dashboard.main.dashboard_name
}

output "dashboard_url" {
  description = "URL to view the CloudWatch Dashboard"
  value       = "https://console.aws.amazon.com/cloudwatch/home?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.main.dashboard_name}"
}
