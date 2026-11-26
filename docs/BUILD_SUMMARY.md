# Build Summary — MissedCall Cloud
**Region:** `ap-south-1` (AWS Asia Pacific — Mumbai)  
**Deployment:** 100% VPC-Free, Event-Driven Serverless via AWS SAM (`template.yaml`)  
**Live Prototype:** https://d2c7qf5fnxe561.cloudfront.net  

---

## 1. AWS Services Used & Engineering Rationale

| Layer | AWS Service | Why Chosen & Free Plan Compliance |
| :--- | :--- | :--- |
| **Edge & Static UI** | **Amazon S3 + CloudFront (OAC)** | Hosts the React + Vite Feature-Phone Emulator & Live Telemetry Console over HTTPS with zero login wall, zero EC2 instances, and zero public IPv4 fees ($0.12/day avoided). |
| **Webhook Ingress** | **Amazon API Gateway (HTTP API)** | Low-latency, 71% cheaper than REST API ($1.00/1M vs $3.50/1M), handles `POST /webhook`, `GET /traces`, and `GET /health` with strict CORS. |
| **Validation & Rate Limit** | **AWS Lambda (`IngestFunction`, Arm64, 128 MB)** | Validates E.164 numbers, atomically increments DynamoDB daily rate limits (`<= 15/day` real numbers), enqueues to SQS, and returns `202 Accepted` fast so telco webhooks never time out. |
| **Burst Buffering** | **Amazon SQS Standard + DLQ** | Decouples 8–10 PM rural inquiry bursts and sudden Mumbai rail-disruption spikes (`maxReceiveCount: 3` to `QueryDLQ`), with `ScalingConfig: MaximumConcurrency: 5` protecting account quotas. |
| **OS Kernel & Router** | **AWS Lambda (`WorkerFunction`, Arm64, 256 MB)** | Executes DynamoDB TTL cache lookup, routes 4 Bharat OS applets (`MANDI`, `RAIL`, `WATER`, `ASK`), invokes Bedrock Nova Micro, runs the deterministic GSM-7 guard, and dispatches SMS. |
| **State & Cache** | **Amazon DynamoDB (On-Demand + TTL)** | Single-table design (`MissedCallCloudCore`) storing `CACHE#` (6h/15m/12h/24h TTL), `RATE#` (24h TTL), `TRACE#` (7d TTL), and `USER#` profiles with zero idle cost. |
| **Indic NLP & Synthesis** | **Amazon Bedrock (`apac.amazon.nova-micro-v1:0`)** | APAC cross-region inference profile invoked via `converse()` (`temperature: 0.1`, `maxTokens: 90`) for colloquial Marathi/Hinglish/English formatting grounded strictly in live JSON facts. |
| **SMS Egress** | **Amazon SNS + Dual-Mode Strategy** | `SMS_MODE` supports `EMULATOR_ONLY` (live CloudFront demo), `TEXTBEE_P2P` (zero-DLT Android SIM gateway for physical keypad phone demos), and `SNS_DLT` (production India Service Implicit DLT with `EntityId` + `TemplateId`). |
| **Observability & Guardrails** | **Amazon CloudWatch + AWS Budgets** | Live Lambda/API telemetry logs and a hard \$5 spend alert. |

---

## 2. Key Engineering Challenges Solved
1. **The Unicode `₹` (U+20B9) Billing Trap (`src/worker/gsm_guard.py`):** A single `₹` symbol flips an SMS from GSM-7 (160 septets/seg) to UCS-2 (70 chars/seg), doubling cost. Our deterministic post-LLM sanitizer replaces `₹` → `Rs`, normalizes smart quotes/dashes, strips emojis, tracks 2-septet extended chars (`^{}\\[~]|€`), and hard-caps every message + ` -MCC` footer to **1 segment** (`<= 160` GSM-7 septets or `<= 70` UCS-2 chars).
2. **Post-July 2025 AWS Free Plan Compliance:** Avoids VPCs, NAT Gateways, EC2, public IPv4s, and Free-Plan-blocked services (Athena, Aurora, CodeDeploy, CloudShell, Firehose, Global Accelerator). Uses `ScalingConfig: MaximumConcurrency: 5` on the SQS event source mapping so it respects new-account Lambda concurrency quotas.
3. **TRAI DLT Compliance Strategy:** Cleanly decouples commercial India A2P DLT (`SNS_DLT`) from zero-KYC student hackathon testing (`TEXTBEE_P2P` / `EMULATOR_ONLY`) via a single environment variable.
4. **Live `data.gov.in` AGMARKNET Resilience:** Enforces a strict `4.0s` HTTP timeout on `resource_id: 9ef84268-d588-465a-a308-a864a43d0070` with a realistic fallback dataset so live demos never hang or fail.
