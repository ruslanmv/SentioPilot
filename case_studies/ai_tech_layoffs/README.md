# Case study 001 | AI and professional displacement

Source: https://m.youtube.com/watch?v=481aTyNjJwM

Question: How do people describe job displacement, AI-related uncertainty and possible responses?

This is the default video in the research CLI and dashboard. First obtain a YouTube API key and any required approval for analytics and external model processing.

```bash
pip install -e '.[dashboard]'
export YOUTUBE_API_KEY="your-key"
export OLLABRIDGE_MODEL="qwen2.5:1.5b"
sentiopilot research --output results/first-video --youtube-policy-reviewed --ai --allow-model-processing
sentiopilot workbench --results results/first-video
```

For multilingual semantic clusters install the semantic extra and add --backend semantic. To inspect without transmitting text to OllaBridge, omit --ai and choose lexical or semantic.

The video was specified by the project owner. No complete live comment corpus is bundled or claimed to have been retrieved. The demo is fictional, not evidence about the video. The report is generated only when a permitted collection or import is analyzed.

Focus on lived experience, job insecurity, reported AI involvement, financial obligations, family and potential responses. Do not assume AI caused a dismissal merely because it was mentioned.
