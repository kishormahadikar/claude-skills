# CloudWatch Module
# Creates log groups, metric filters, alarms, SNS topics, and dashboards

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "app" {
  name              = "/aws/ecs/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days

  tags = {
    Name        = "${var.project_name}-${var.environment}-logs"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

# Metric Filter: 5xx Errors
resource "aws_cloudwatch_log_metric_filter" "errors_5xx" {
  name           = "${var.project_name}-${var.environment}-5xx-errors"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "[time, request_id, level = ERROR*, ...]"

  metric_transformation {
    name      = "5xxErrors"
    namespace = "${var.project_name}/${var.environment}"
    value     = "1"
    unit      = "Count"
  }
}

# Metric Filter: Slow Requests
resource "aws_cloudwatch_log_metric_filter" "slow_requests" {
  name           = "${var.project_name}-${var.environment}-slow-requests"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "[time, request_id, level, duration > 1000, ...]"

  metric_transformation {
    name      = "SlowRequests"
    namespace = "${var.project_name}/${var.environment}"
    value     = "1"
    unit      = "Count"
  }
}

# SNS Topic for Critical Alarms
resource "aws_sns_topic" "critical_alarms" {
  name = "${var.project_name}-${var.environment}-critical-alarms"

  tags = {
    Name        = "${var.project_name}-${var.environment}-critical-alarms"
    Environment = var.environment
    Project     = var.project_name
  }
}

# SNS Topic for Warning Alarms
resource "aws_sns_topic" "warning_alarms" {
  name = "${var.project_name}-${var.environment}-warning-alarms"

  tags = {
    Name        = "${var.project_name}-${var.environment}-warning-alarms"
    Environment = var.environment
    Project     = var.project_name
  }
}

# SNS Subscriptions (Email)
resource "aws_sns_topic_subscription" "critical_email" {
  for_each = toset(var.alarm_emails)

  topic_arn = aws_sns_topic.critical_alarms.arn
  protocol  = "email"
  endpoint  = each.value
}

resource "aws_sns_topic_subscription" "warning_email" {
  for_each = toset(var.alarm_emails)

  topic_arn = aws_sns_topic.warning_alarms.arn
  protocol  = "email"
  endpoint  = each.value
}

# CloudWatch Alarm: ECS CPU High
resource "aws_cloudwatch_metric_alarm" "ecs_cpu_high" {
  count = var.enable_ecs_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-ecs-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/ECS"
  period              = 300
  statistic           = "Average"
  threshold           = 85
  alarm_description   = "ECS CPU utilization is above 85%"
  alarm_actions       = [aws_sns_topic.warning_alarms.arn]

  dimensions = {
    ClusterName = var.ecs_cluster_name
    ServiceName = var.ecs_service_name
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-ecs-cpu-high"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Alarm: ECS Memory High
resource "aws_cloudwatch_metric_alarm" "ecs_memory_high" {
  count = var.enable_ecs_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-ecs-memory-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "MemoryUtilization"
  namespace           = "AWS/ECS"
  period              = 300
  statistic           = "Average"
  threshold           = 85
  alarm_description   = "ECS memory utilization is above 85%"
  alarm_actions       = [aws_sns_topic.warning_alarms.arn]

  dimensions = {
    ClusterName = var.ecs_cluster_name
    ServiceName = var.ecs_service_name
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-ecs-memory-high"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Alarm: ALB Unhealthy Targets
resource "aws_cloudwatch_metric_alarm" "alb_unhealthy_targets" {
  count = var.enable_alb_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-alb-unhealthy-targets"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "UnHealthyHostCount"
  namespace           = "AWS/ApplicationELB"
  period              = 60
  statistic           = "Average"
  threshold           = 1
  alarm_description   = "ALB has unhealthy targets"
  alarm_actions       = [aws_sns_topic.critical_alarms.arn]

  dimensions = {
    LoadBalancer = var.alb_name
    TargetGroup  = var.target_group_name
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-alb-unhealthy-targets"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Alarm: ALB 5xx Errors
resource "aws_cloudwatch_metric_alarm" "alb_5xx_errors" {
  count = var.enable_alb_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-alb-5xx-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "HTTPCode_Target_5XX_Count"
  namespace           = "AWS/ApplicationELB"
  period              = 60
  statistic           = "Sum"
  threshold           = 10
  alarm_description   = "ALB target 5xx errors exceed threshold"
  alarm_actions       = [aws_sns_topic.critical_alarms.arn]

  dimensions = {
    LoadBalancer = var.alb_name
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-alb-5xx-errors"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Alarm: RDS CPU High
resource "aws_cloudwatch_metric_alarm" "rds_cpu_high" {
  count = var.enable_rds_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-rds-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/RDS"
  period              = 300
  statistic           = "Average"
  threshold           = 80
  alarm_description   = "RDS CPU utilization is above 80%"
  alarm_actions       = [aws_sns_topic.warning_alarms.arn]

  dimensions = {
    DBInstanceIdentifier = var.rds_instance_id
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-rds-cpu-high"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Alarm: RDS Connections High
resource "aws_cloudwatch_metric_alarm" "rds_connections_high" {
  count = var.enable_rds_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-rds-connections-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "DatabaseConnections"
  namespace           = "AWS/RDS"
  period              = 300
  statistic           = "Average"
  threshold           = var.rds_max_connections * 0.8
  alarm_description   = "RDS connections are above 80% of max"
  alarm_actions       = [aws_sns_topic.warning_alarms.arn]

  dimensions = {
    DBInstanceIdentifier = var.rds_instance_id
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-rds-connections-high"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Alarm: RDS Disk Space Low
resource "aws_cloudwatch_metric_alarm" "rds_disk_space_low" {
  count = var.enable_rds_alarms ? 1 : 0

  alarm_name          = "${var.project_name}-${var.environment}-rds-disk-space-low"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = 1
  metric_name         = "FreeStorageSpace"
  namespace           = "AWS/RDS"
  period              = 300
  statistic           = "Average"
  threshold           = 5368709120 # 5 GB in bytes
  alarm_description   = "RDS free storage space is below 5 GB"
  alarm_actions       = [aws_sns_topic.critical_alarms.arn]

  dimensions = {
    DBInstanceIdentifier = var.rds_instance_id
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-rds-disk-space-low"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Dashboard
resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "${var.project_name}-${var.environment}-dashboard"

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/ECS", "CPUUtilization", { stat = "Average" }],
            [".", "MemoryUtilization", { stat = "Average" }]
          ]
          period = 300
          stat   = "Average"
          region = var.aws_region
          title  = "ECS Resource Utilization"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/ApplicationELB", "HTTPCode_Target_2XX_Count", { stat = "Sum" }],
            [".", "HTTPCode_Target_4XX_Count", { stat = "Sum" }],
            [".", "HTTPCode_Target_5XX_Count", { stat = "Sum" }]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "ALB Response Codes"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/RDS", "CPUUtilization", { stat = "Average" }],
            [".", "DatabaseConnections", { stat = "Average" }]
          ]
          period = 300
          stat   = "Average"
          region = var.aws_region
          title  = "RDS Metrics"
        }
      }
    ]
  })
}
