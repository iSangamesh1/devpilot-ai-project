# Serverless Framework: HTTP Events

## HTTP API vs REST API

The Serverless Framework supports two kinds of API Gateway through two event keys. The `httpApi` event creates an HTTP API (API Gateway v2), which is cheaper and has lower latency. The `http` event creates a REST API (API Gateway v1), which offers more features such as API keys, usage plans and request validation. Choose `httpApi` unless you need a feature that only REST APIs provide.

## Creating an HTTP API Endpoint

Add an `httpApi` event to a function with a `path` and a `method`. After you run `serverless deploy`, the framework prints the endpoint URL.

```yaml
functions:
  getUser:
    handler: users.get
    events:
      - httpApi:
          path: /users/{id}
          method: get
```

## Creating a REST API Endpoint

Add an `http` event to create a REST API endpoint. By default the `http` event uses Lambda proxy integration, so the function receives the full request in the `event` object and must return an object with a `statusCode` and a `body`.

```yaml
functions:
  createUser:
    handler: users.create
    events:
      - http:
          path: users
          method: post
```

## Path Parameters

Wrap a path segment in curly braces to make it a parameter. For the path `/users/{id}`, the value is available in your function as `event.pathParameters.id`. Query string values are available in `event.queryStringParameters`.

## Enabling CORS

Browsers block calls from a different origin unless the API returns CORS headers. For an HTTP API, enable CORS once under `provider.httpApi.cors`. For a REST API, add `cors: true` to each `http` event.

```yaml
provider:
  httpApi:
    cors: true
```

```yaml
functions:
  listUsers:
    handler: users.list
    events:
      - http:
          path: users
          method: get
          cors: true
```

## API Gateway Timeout Limit

API Gateway enforces its own integration timeout, which is shorter than the Lambda maximum of 900 seconds. Raising the `timeout` of a function behind an API endpoint therefore does not let an HTTP request wait longer. For long-running work, return a response immediately and process the job asynchronously, for example with an SQS queue or Step Functions.