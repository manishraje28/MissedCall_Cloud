# MissedCall Cloud
## Idea brief

Campus to Cloud Hackathon · Techfest, IIT Bombay · 29 November 2026

### Problem
A farmer checking a wholesale market price or a household looking up a government benefit may have cellular service but lack mobile data, an internet-capable phone, or easy access to the relevant portal. The information may be published online, yet the person still needs a practical way to retrieve it when making a decision.

### Who it serves
The initial audience is people who can send ordinary SMS, including keypad-phone users. The pilot focuses on short, checkable questions about government schemes and mandi prices in Maharashtra.

### Proposed solution
A user texts a short command to the gateway number and receives a compact reply in the same Messages conversation. They can text HELP to discover commands. A short-lived session lets them send a follow-up such as HOW MUCH? after ASK PM KISAN. The requesting handset needs cellular SMS service. The Android gateway uses internet to forward the request to AWS.

### What the prototype demonstrates
The team tested a real SMS round trip using two phones and a TextBee Android gateway. Judges can try the public browser handset without signing in. Its pipeline replays the steps recorded by AWS for that request. PM-KISAN and MahaDBT replies point to official guidance. Bundled mandi examples are labeled Sample while live API access is pending. Rail and water replies disclose when verified updates are unavailable.

### Expected impact and next step
SMS can make a published answer accessible on a basic handset and leave it available to reread. The team has verified technical delivery. The next pilot should measure task completion, answer comprehension and delivery time with intended users, and cross-check each mandi reply against a dated source record.

### Links
- [Live prototype](https://d2c7qf5fnxe561.cloudfront.net/)
- [Code repository](https://github.com/manishraje28/MissedCall_Cloud)
- [Official PM-KISAN portal](https://www.pmkisan.gov.in/)
- [Official AGMARKNET dataset](https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi)
