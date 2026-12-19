# Serverless Framework: Functions

## Defining a Function

In the Serverless Framework, functions are defined under the `functions` key in `serverless.yml`. Each function needs a `handler`, which points to the file and exported function that Lambda should run. Functions are triggered by `events` such as HTTP requests, schedules or queue messages.

```yaml
service: my-service
provider:
  name: aws
  runtime: nodejs20.x
functions:
  hello:
    handler: handler.hello
    events:
      - httpApi:
          path: /hello
          method: get
```

## Function Memory Size

Use the `memorySize` property to set how much memory a function gets, in MB. The Serverless Framework default is 1024 MB. Lambda accepts values from 128 MB to 10240 MB. CPU power scales with memory, so a higher value also makes a function faster. You can set `memorySize` under `provider` to apply it to all functions, or under a single function to override it.

```yaml
provider:
  memorySize: 512
functions:
  heavyJob:
    handler: jobs.run
    memorySize: 2048
```

## Function Timeout

Use the `timeout` property to limit how long a function may run, in seconds. The Serverless Framework default is 6 seconds, and the maximum allowed by Lambda is 900 seconds (15 minutes). If a function runs longer than its timeout, Lambda stops it and the invocation fails.

```yaml
functions:
  report:
    handler: report.generate
    timeout: 300
```

## Environment Variables in Serverless

Environment variables are set with the `environment` key, either under `provider` for all functions or under a single function. Values can be read from the shell with `${env:NAME}` or from AWS Systems Manager Parameter Store with `${ssm:/path/to/param}`. Do not put secrets in plain text in `serverless.yml`. Use SSM or Secrets Manager instead.

```yaml
provider:
  environment:
    STAGE: ${opt:stage, 'dev'}
functions:
  hello:
    handler: handler.hello
    environment:
      TABLE_NAME: ${env:TABLE_NAME}
      API_KEY: ${ssm:/my-service/api-key}
```

## Deploying a Single Function

The command `serverless deploy` packages and deploys the whole service through CloudFormation. To update only one function quickly, use `serverless deploy function --function hello`. This skips CloudFormation, so it is faster, but it does not change other resources such as events or IAM permissions. Use it for fast iteration in development, not for production releases. Use `serverless logs --function hello --tail` to follow logs and `serverless invoke --function hello` to run a function.