# Idea Brief — MissedCall Cloud
**Event:** Techfest, IIT Bombay × AWS — Campus to Cloud Hackathon (2026–27)  
**Live AWS Prototype URL:** https://d2c7qf5fnxe561.cloudfront.net  
**GitHub Repository:** https://github.com/manishraje28/MissedCall_Cloud  

---

## 1. The Problem: India's 710 Million Mobile Internet Usage Gap
Public discourse assumes India's digital divide has closed because 4G/5G towers cover most of the country. 2026 regulatory and industry data prove the opposite—India's bottleneck has shifted from a *coverage gap* to a **usage and device-affordability gap**:
- **710 million Indians** live within mobile broadband signal coverage yet do not use mobile internet (~23% of the global usage gap; GSMA / Voice&Data, Sept 2026).
- **21% Rural–Urban Divide:** Rural teledensity trails at **60.32%** vs. **94.31%** overall (TRAI April–June 2026 report, Oct 2026), and the rural–urban mobile internet adoption gap widened from 13% (2024) to 21% (2025).
- **36% Sub-\$100 Smartphone Contraction:** AI infrastructure demand caused smartphone memory prices to more than double, shrinking projected 2026 sub-\$100 smartphone shipments by 36% (~90M fewer entry-level devices; Counterpoint / GSMA 2026).
- **TRAI Sept 21, 2026 Mandate:** TRAI legally mandated Bharti Airtel, Reliance Jio, and Vodafone Idea to launch **Voice-and-SMS-only Special Tariff Vouchers (STVs)** specifically for feature-phone users, senior citizens, and low-income citizens.

Meanwhile, everyday Indian public infrastructure exposes non-smartphone users to information blackouts:
- **Farmers** lack real-time APMC mandi prices locked inside web APIs (`data.gov.in` AGMARKNET).
- **7.65 million daily Mumbai Suburban Railway commuters** (4.18M on Central Railway alone) face sudden peak-hour/monsoon disruptions without live train updates.
- **Urban municipal residents** (e.g., Thane Ward 4 / Wagle Estate) face recurring 10% water cuts without timely ward-level alerts.

## 2. Who It Is For
1. **Smallholder Farmers** (e.g., Nashik/Lasalgaon onion growers) checking daily modal/min/max mandi rates before negotiating with middlemen.
2. **Suburban Rail Commuters** (Thane–CSMT Central Railway corridor) checking live delays and next fast train platforms on basic keypad phones.
3. **Municipal Residents & Senior Citizens** checking ward-level water supply windows, 10% water-cut advisories, and welfare schemes (PM-KISAN, MahaDBT).

## 3. How MissedCall Cloud Works
Any ₹1,000 keypad phone with **zero mobile data** triggers cloud intelligence via:
- **1-Ring Missed Call (₹0 airtime)** mapped to OS shortcuts (`#1` Mandi, `#2` Rail, `#3` Water), OR
- **2-Word Romanized SMS** (e.g., `KANDA LASALGAON`, `RAIL CENTRAL`, `PANI WARD 4`, `ASK PM KISAN`).

Within **< 4 seconds** (and **5–15 ms on DynamoDB Cache HIT**), the user receives a **persistent, re-readable, 1-segment SMS** synthesized by **Amazon Bedrock Nova Micro (`apac.amazon.nova-micro-v1:0`)** grounded in live Indian government/civic data and enforced by our **Deterministic GSM-7 / UCS-2 Compression Guard**.

## 4. Measurable Impact & Unit Economics
- **66.7% Telecom Cost Reduction:** A single accidental Unicode Rupee symbol (`₹`, U+20B9) flips SMS encoding from GSM-7 (160 septets) to UCS-2 (70 chars), doubling cost. Our deterministic GSM-7 guard (`₹` → `Rs`, emoji/smart-quote stripping, 2-septet extended char tracking) keeps every reply strictly **1 segment (₹0.18/SMS)** vs. ₹0.54/query for unconstrained 3-segment Devanagari.
- **74.4% Lower AWS Cloud Cost & 70.6% Lower Latency:** 85% DynamoDB TTL caching (6h Mandi, 15m Rail, 12h Water) cuts AWS compute/AI spend to **₹0.80 per 1,000 queries** (₹80.12/month at 100,000 queries) and blended latency to **~379–486 ms**.
- **Grounded in 18 Peer-Reviewed Papers:** Draws on *Avaaj Otalo* (CHI 2010), *CGNet Swara* (ICTD 2012), *Mobile Vaani* (ICTD 2015/2016), *Polly* (ICTD 2016), *Baang* (CHI 2018), *Snowball Sampling* (CSCW 2015), *Learn2Earn* (CSCW 2019), *SMSFind* (MobiCom 2010), *USSD* (DEV 2015), *FarmChat* (IMWUT 2018), *Aksharantar* (EMNLP 2023), *Length Controlled Generation for Black-box LLMs* (ACL 2025), and *Serverless in the Wild* (USENIX ATC 2020).
