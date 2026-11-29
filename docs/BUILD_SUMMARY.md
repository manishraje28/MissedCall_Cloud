# MissedCall Cloud
## Build summary

Campus to Cloud Hackathon · Techfest, IIT Bombay · 29 November 2026

### What we built
A React and TypeScript browser handset and a physical SMS pilot share a serverless backend deployed in AWS Mumbai (ap-south-1). The browser lets judges send commands and see a request-specific trace. The physical pilot uses an Android TextBee gateway and an approved test number.

### Development process
1. Built the browser handset and AWS request path. An HTTP API accepts a command, an ingest Lambda applies a rate limit, and Amazon SQS buffers accepted requests.
2. Implemented utility routing, DynamoDB caching, and short-lived SMS conversation context. A worker Lambda processes the queue and returns deterministic replies for the supported scheme guidance and data paths.
3. Added the GSM-7 guard and an optional Bedrock Nova Micro demonstration. The guard normalizes unsupported characters and fits the reply into one SMS segment. The demo shows how replacing the rupee symbol with Rs can reduce the segment count.
4. Connected TextBee, verified inbound and outbound SMS on two phones, and added authenticated provider ingress, a test-number allowance, and private SMS traces.
5. Published the browser demo on S3 and CloudFront. The animated pipeline replays the recorded stages for the matching trace ID and marks stages the worker skipped.

### AWS services and their roles
- API Gateway HTTP API accepts browser and signed TextBee webhooks and exposes health and public telemetry.
- AWS Lambda handles ingest, background processing and read-only telemetry. Amazon SQS separates requests from work and includes a dead-letter queue.
- Amazon DynamoDB stores response cache entries, rate counters, short-lived conversation context and execution traces with expiration timestamps.
- Amazon Bedrock runs the optional Nova Micro formatting demo. Normal scheme replies use fixed, source-backed text.
- Amazon S3 and CloudFront host the public frontend. Amazon CloudWatch Logs records Lambda executions. AWS SAM defines the deployable stack.

### Verification and scope
The team verified a real SMS round trip, browser replies and the animated AWS trace. The repository includes four encoding tests, including a 20-prompt case. To inspect a request, match the trace ID returned by POST /webhook with GET /traces. Live mandi API access is pending. Rail and water report when verified data is unavailable. Missed calls are simulated in the browser.

### Links
- [Live prototype](https://d2c7qf5fnxe561.cloudfront.net/)
- [Code repository](https://github.com/manishraje28/MissedCall_Cloud)
