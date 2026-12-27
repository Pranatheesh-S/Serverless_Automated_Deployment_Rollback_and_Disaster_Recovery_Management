# Cost estimate

No AWS resources have been created and no bill has been incurred by this scaffold. A reliable estimate requires traffic, retention, data volume and recovery frequency assumptions.

## Planning inputs

| Driver | Illustrative portfolio assumption |
| --- | --- |
| API requests | 100,000 per month |
| Lambda | 100,000 invocations per month, 256 MB, 200 ms average |
| DynamoDB | 1 GB application data, on-demand capacity |
| Backup | Daily copy to Singapore, 7-day retention |
| Recovery drills | One restore per month |
| Pipeline | 10 builds per month, 5 minutes each |
| Dashboard | 1 GB stored in S3 |

These are planning assumptions, not measured usage. Count monitoring, log retention, Step Functions transitions, SNS delivery, Cognito monthly active users, KMS keys and requests, CloudTrail storage, inter-region transfer and restored table lifetime separately. Cross-region copies and persistent resources can incur charges while the application is idle.

Use the [AWS Pricing Calculator](https://calculator.aws/) with Mumbai and Singapore selected before approving a deployment. Check current regional prices and free-tier eligibility. Set a budget and review actual usage after an authorized test. No price quote is asserted here.
## Usage calculation

At the assumed load, Lambda compute is approximately 5,000 GB-seconds per month (100,000 × 0.25 GB × 0.2 seconds), plus 100,000 requests. Multiply each quantity by the applicable regional rate. Add API requests, build minutes, backup storage, copy transfer, restore volume and the other drivers above for a monthly total.

Pricing references include [Lambda](https://aws.amazon.com/lambda/pricing/), [DynamoDB](https://aws.amazon.com/dynamodb/pricing/) and [AWS Backup](https://aws.amazon.com/backup/pricing/). A regional dollar total remains unestimated until rates and usage are confirmed.
