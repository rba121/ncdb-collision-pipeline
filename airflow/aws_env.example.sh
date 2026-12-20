# Copy to airflow/aws_env.sh (git-ignored) and fill in YOUR values. airflow_env.sh loads it if it exists.
# Contains no secrets: the access keys stay in ~/.aws (profile below).
export AWS_PROFILE=ncdb
export AWS_DEFAULT_REGION=your-home-region
export BUCKET=your-bucket-name
