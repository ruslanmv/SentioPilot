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

Open the **App** tab to access your private research workspace from desktop or mobile. Analyze authorized YouTube conversations, discover recurring themes, explore supporting evidence and export transparent research reports.

1. Sign in to Hugging Face and open the private Space.
2. Paste a YouTube video URL and configure authorized API access when needed.
3. Explore your report and ask questions about the selected evidence.

Cloud AI is optional. No Google account connection is required for public video research with a configured API key. The report assistant searches existing evidence locally.

Administrators: the deployed ruslanmv/SentioPilot Space relies on Hugging Face access controls; keep its visibility **Private**, never Protected or Public. Other private Docker deployments require a workspace access key. Add `YOUTUBE_API_KEY` server-side or enter it in Settings. See [deployment and governance](DEPLOYMENT.md). Keep this Space private. My Channel OAuth remains local-only.

[Source code](https://github.com/ruslanmv/SentioPilot)
