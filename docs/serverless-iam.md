# Serverless Framework: IAM Permissions

## Default Execution Role

Every Lambda function runs with an IAM execution role. By default, the Serverless Framework creates one role for the whole service. This role only lets the functions write logs to CloudWatch Logs. Any other AWS access, such as reading from DynamoDB or S3, must be added by you.

## Adding Permissions with iam.role.statements

Add IAM policy statements under `provider.iam.role.statements`. Each statement has an `Effect`, a list of `Action` values and a `Resource`. Follow the principle of least privilege: allow only the actions and resources the functions really need. Older versions of the framework used `iamRoleStatements` directly under `provider`, which is now deprecated.

```yaml
provider:
  iam:
    role:
      statements:
        - Effect: Allow
          Action:
            - dynamodb:GetItem
            - dynamodb:PutItem
          Resource: arn:aws:dynamodb:us-east-1:123456789012:table/users
```

## Using an Existing IAM Role

If your organization creates roles separately, point the framework at an existing role by setting `provider.iam.role` to the role ARN. The framework then does not create a role for you. The existing role must trust `lambda.amazonaws.com` and must allow writing logs.

```yaml
provider:
  iam:
    role: arn:aws:iam::123456789012:role/my-existing-role
```

## Per-Function Roles

By default all functions in a service share one role, so every function gets the combined permissions. To give each function its own role with its own statements, many teams use the community plugin `serverless-iam-roles-per-function`. This is a better fit for least privilege in services with many functions.

## Troubleshooting AccessDenied Errors

If a function fails with an AccessDenied error or a message saying it is not authorized to perform an action, the execution role is missing that permission. Read the error message, which names the action and the resource. Add the action to the role statements and check that the resource ARN has the correct region and account. Then redeploy with `serverless deploy`, because IAM roles are part of the CloudFormation stack and `serverless deploy function` does not update them.