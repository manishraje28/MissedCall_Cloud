# MissedCall Cloud — Zero-Internet Serverless OS for Feature Phones

> **Techfest, IIT Bombay × AWS — Campus to Cloud Hackathon (2026–27)**  
> **Live AWS Prototype (Zero Login Wall):** https://d2c7qf5fnxe561.cloudfront.net  
> **Live API Health Endpoint:** https://uhkx78rqcc.execute-api.ap-south-1.amazonaws.com/health  
> **Region:** `ap-south-1` (AWS Asia Pacific — Mumbai) • **100% VPC-Free Serverless** • **Post-July 2025 AWS Free Plan Compliant**

Any **₹1,000 keypad feature phone** with **zero mobile data** triggers cloud intelligence via a **Missed Call (₹0 airtime)** or **2-word Romanized SMS** and receives a verified, persistent, **1-segment vernacular SMS** in under 4 seconds (and **5–15 ms** on DynamoDB cache hit).

---

## 1. The Problem: India's 710M Usage Gap & 2026 Regulatory Tailwind
- **710 Million Offline Under Coverage:** 710M Indians live within mobile broadband signal coverage yet do not use mobile internet (~23% of the global usage gap; GSMA / Voice&Data, Sept 2026).
- **21% Rural–Urban Divide:** Rural teledensity trails at **60.32%** vs. **94.31%** overall (TRAI Q1 FY26–27, Oct 2026).
- **36% Sub-\$100 Smartphone Contraction:** Rising AI memory prices are projected to shrink global sub-\$100 smartphone shipments by 36% in 2026 (Counterpoint / GSMA).
- **TRAI Sept 21, 2026 Mandate:** Airtel, Jio, and Vi are legally required to offer discounted **Voice-and-SMS-only Special Tariff Vouchers (STVs)** for feature-phone users.

MissedCall Cloud turns **Voice + SMS** into a zero-internet operating system for:
1. **Krishi Mandi (`KANDA LASALGAON` / Missed Call #1):** Live `data.gov.in` AGMARKNET APMC commodity prices (`4.0s` timeout + fallback, **6h TTL**).
2. **Mumbai/Thane Rail Pulse (`RAIL CENTRAL` / Missed Call #2):** Central Railway (Thane–CSMT) delay alerts & next fast train advisories for 7.65M daily commuters (**15m TTL**).
3. **Municipal Water & Civic (`PANI WARD 4` / Missed Call #3):** Ward-level water-supply timings & 10% water-cut advisories (**12h TTL**).
4. **Welfare Micro-Assistant (`ASK PM KISAN` / `#`):** Grounded Q&A for PM-KISAN & MahaDBT in colloquial Hinglish/Marathi (**24h TTL**).

---

## 2. System Architecture & Diagrams

### User Flow Diagram
![User Flow Diagram](docs/diagrams/user-flow-diagram.jpg)

### AWS Services Architecture (`ap-south-1` Mumbai)
![AWS Services Architecture](docs/diagrams/aws-architecture-ap-south-1.jpg)

### Entire System Architecture
![Entire System Architecture](docs/diagrams/entire-system-architecture.jpg)

### Real Use Case Diagram
![Use Case Diagram](docs/diagrams/use-case-diagram.jpg)

---

## 3. Core Technical Innovations
1. **Deterministic GSM-7 / UCS-2 Compression Guard ([`src/worker/gsm_guard.py`](src/worker/gsm_guard.py)):**
   - A single Unicode Rupee symbol (`₹`, `U+20B9`) flips SMS encoding from **GSM-7 (160 septets/seg)** to **UCS-2 (70 chars/seg)**, instantly doubling telecom cost. Unconstrained Devanagari balloons to **3 segments** (₹540/1K vs. ₹180/1K).
   - Our post-LLM deterministic guard replaces `₹` → `Rs`, normalizes smart quotes/dashes, strips emojis, counts GSM-7 extended characters (`^{}\\[~]|€`) as **2 septets**, and hard-caps `body + " -MCC"` to **1 billed segment** (`<= 160` GSM-7 septets, or `<= 70` chars for native Devanagari).
   - Verified via reproducible unit tests in [`docs/gsm7_benchmarks.py`](docs/gsm7_benchmarks.py).
2. **Single-Table DynamoDB Design (`CoreTable`):**
   - `CACHE#<INTENT>#<KEY>` | `LANG#<mode>` — Verified 1-segment SMS cache with per-applet TTL (`6h` Mandi, `15m` Rail, `12h` Water, `24h` ASK).
   - `RATE#<E164>` | `DAY#<YYYY-MM-DD>` — Atomic `ADD` counter enforcing `<= 15 queries/day` per real number to block SMS-pumping.
   - `TRACE#<YYYY-MM-DD>` | `TS#<epoch_ms>#<short_id>` — 7-day TTL live telemetry stream powering the CloudFront UI.
3. **Dual-Mode Telecom Strategy (`SMS_MODE`):**
   - `EMULATOR_ONLY`: Public CloudFront web demo with zero login wall.
   - `TEXTBEE_P2P`: Zero-DLT live cellular SMS delivery to physical ₹1,000 keypad phones via Android SIM gateway.
   - `SNS_DLT`: Production India Service Implicit DLT route (`AWS.MM.SMS.EntityId` & `AWS.MM.SMS.TemplateId`).

---

## 4. Modeled Unit Economics (Per 1,000 Queries, 85% Cache Hit)
| Component | Modeled Cost / 1,000 Queries (INR) |
| :--- | :--- |
| **Entire AWS Serverless Stack** (API GW + SQS + Arm64 Lambda + DynamoDB + Bedrock Nova Micro) | **₹0.80** (₹80.12/mo at 100K queries) |
| **Telecom SMS Egress** (1-Segment GSM-7 @ ₹0.18/SMS) | **₹180.00** (vs. ₹543.13 unoptimized 3-seg Devanagari) |
| **Grand Total Operating Cost** | **₹0.1808 / citizen query** (**-66.7% total cost**, **-74.4% AWS cost**, **-70.6% latency**) |

---

## 5. Repository Structure
```text
MissedCall_Cloud/
├── template.yaml                 # Complete AWS SAM IaC (Backend + S3/CloudFront OAC)
├── samconfig.toml                # ap-south-1 deployment configuration
├── deploy.sh                     # End-to-end deploy script (SAM + Vite + S3 + CF invalidation)
├── src/
│   ├── ingest/app.py             # POST /webhook: validation, atomic DDB rate limit, SQS enqueue
│   ├── worker/
│   │   ├── app.py                # SQS consumer, DDB cache, Bedrock Nova Micro, SMS dispatch
│   │   ├── gsm_guard.py          # Deterministic GSM-7 / UCS-2 sanitizer & segment counter
│   │   └── applets.py            # AGMARKNET API + Rail + Municipal Water + ASK handlers
│   └── telemetry/app.py          # GET /traces & GET /health
├── frontend/                     # React 18 + TS + Vite + Tailwind + Radix UI + Framer Motion + Recharts
├── docs/
│   ├── diagrams/                 # 4 System & Architecture Diagrams
│   ├── gsm7_benchmarks.py        # Reproducible unit test proving ₹ U+20B9 trap
│   ├── IDEA_BRIEF.md             # Hackathon Round 1 Idea Brief
│   └── BUILD_SUMMARY.md          # Hackathon Round 1 Build Summary
└── README.md
```

---

## 6. Quick Start & Verification

### Run GSM-7 `₹`-Trap Unit Tests
```bash
python docs/gsm7_benchmarks.py
```

### Deploy Backend + Frontend to AWS (`ap-south-1`)
```bash
sam build
sam deploy --no-confirm-changeset
```
Then build and sync `frontend/` with your `ApiEndpoint` output:
```bash
cd frontend
npm ci
VITE_API_URL=<ApiEndpoint> npm run build
aws s3 sync dist/ s3://<FrontendBucketName>/ --delete --region ap-south-1
aws cloudfront create-invalidation --distribution-id <CloudFrontDistributionId> --paths "/*"
```

---

## 7. Research Foundations
Grounded in **18 peer-reviewed papers** across HCI4D, GSM protocols, Indic NLP, black-box LLM length control, and serverless systems (*Avaaj Otalo* CHI'10, *CGNet Swara* ICTD'12, *Mobile Vaani* ICTD'15/16, *Polly* ICTD'16, *Baang* CHI'18, *Snowball Sampling* CSCW'15, *Learn2Earn* CSCW'19, *SMSFind* MobiCom'10, *USSD* DEV'15, *FarmChat* IMWUT'18, *Aksharantar* EMNLP'23, *Length Controlled Generation for Black-box LLMs* ACL'25, *Serverless in the Wild* USENIX ATC'20, and *The State of Serverless Applications* IEEE TSE'22).
