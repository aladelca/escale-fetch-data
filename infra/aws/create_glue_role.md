# Glue IAM Role

The implementation keeps Glue role creation parameterized. Create or reuse an IAM
role that AWS Glue can assume, then pass it as `GLUE_ROLE_ARN`.

Trust policy service principal:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "glue.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Required access:

- Read from `s3://escale-bronze-571600852509/`
- Read and write `s3://escale-silver-571600852509/`
- Read and write `s3://escale-gold-571600852509/`
- Read `s3://escale-artifacts-571600852509/glue/`
- Create CloudWatch Logs for Glue job execution

AWS managed policy `service-role/AWSGlueServiceRole` covers the Glue service
basics, but S3 bucket permissions should be scoped to this project.
