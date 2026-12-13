# VPC, NAT, S3, and Lambda sizing for shopfeed.

resource "aws_vpc" "main" {
  cidr_block = "10.0.0.0/16"
}

resource "aws_subnet" "private" {
  vpc_id     = aws_vpc.main.id
  cidr_block = "10.0.1.0/24"
}

# The private subnet reaches AWS services (S3, DynamoDB, ECR, CloudWatch Logs) through this NAT.
resource "aws_nat_gateway" "main" {
  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public.id
}

# Enrichment workers in the private subnet pull assets from and write enriched output to S3,
# and read/write DynamoDB.
#
# The same subnet also calls an external partner analytics API over the public internet; traffic
# volume depends on merchant activity.
resource "aws_route" "partner_egress" {
  route_table_id         = aws_route_table.private.id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = aws_nat_gateway.main.id
}

# --- S3 --------------------------------------------------------------------

# Enriched feed exports, uploaded as large multipart objects.
resource "aws_s3_bucket" "exports" {
  bucket = "shopfeed-exports"
}

# Log archive bucket.
resource "aws_s3_bucket" "logs_archive" {
  bucket = "shopfeed-logs-archive"
}

resource "aws_s3_bucket_lifecycle_configuration" "logs_archive" {
  bucket = aws_s3_bucket.logs_archive.id
  rule {
    id     = "abort-and-expire"
    status = "Enabled"
    abort_incomplete_multipart_upload { days_after_initiation = 7 }
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    expiration { days = 365 }
  }
}

# --- Lambda sizing ---------------------------------------------------------

# Order handler: waits on Postgres, the FX lookup, and the external payment provider.
resource "aws_lambda_function" "order_handler" {
  function_name = "shopfeed-order-handler"
  handler       = "handler.handler"
  runtime       = "nodejs20.x"
  memory_size   = 3008
  timeout       = 30
}

# Bulk exporter: streams large multipart objects to S3.
resource "aws_lambda_function" "bulk_exporter" {
  function_name = "shopfeed-bulk-exporter"
  handler       = "export.handler"
  runtime       = "nodejs20.x"
  memory_size   = 3008
  timeout       = 300
}
