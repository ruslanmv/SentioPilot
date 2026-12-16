---
title: SentioPilot
emoji: 🔎
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
license: mit
short_description: Evidence-linked conversation research
---

# SentioPilot — Research Studio

**Understand what people really think.**

Open the **App** tab to use the responsive SentioPilot research studio in your browser. The public demo needs no local installation, YouTube API key, Google sign-in or AI account.

1. Select **Run offline demo**.
2. Explore conversation themes and supporting comments.
3. Open **Ask report** to ask about themes, limitations, or matching evidence.
4. Export the example report.

A fresh private Space also starts in demo mode until the operator configures live research. The public deployment is locked to the synthetic sample; it cannot collect real YouTube comments, connect accounts, pair devices or send evidence to cloud models. The report assistant searches existing selected evidence locally rather than generating AI answers.

For live YouTube research, deploy a separate **private Docker Space** and configure credentials and applicable permissions as described in [DEPLOYMENT.md](DEPLOYMENT.md). My Channel OAuth remains a local-only feature. Never publish raw comment data or credentials.

[Source code and desktop installation](https://github.com/ruslanmv/SentioPilot)
