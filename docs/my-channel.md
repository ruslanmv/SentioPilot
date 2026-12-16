# My Channel (optional)

SentioPilot works without Google sign-in. My Channel is a separate, local-only creator workspace. It uses Google desktop OAuth with PKCE and read-only YouTube Data and Analytics scopes. It does not publish, delete or moderate anything.

## Configure once (application operator)

1. Create a Google Cloud project, enable **YouTube Data API v3** and **YouTube Analytics API**.
2. Configure the OAuth consent screen. For an external app in testing, add the authorized test accounts. Complete any applicable OAuth verification and YouTube policy review before public distribution.
3. Create an OAuth client of type **Desktop app**. Keep the downloaded credentials outside the repository. Set the following environment variables before launching the studio:

```bash
export SENTIO_GOOGLE_CLIENT_ID="your-desktop-client-id"
export SENTIO_GOOGLE_CLIENT_SECRET="your-desktop-client-secret"
sentiopilot
```

PowerShell: use `$env:SENTIO_GOOGLE_CLIENT_ID = "…"` and `$env:SENTIO_GOOGLE_CLIENT_SECRET = "…"` in the same terminal. Never paste credentials into GitHub or chat. Open the studio using its printed 127.0.0.1 URL, not a remote proxy. A local desktop client is a public client; PKCE, random state and browser-bound state protect the authorization exchange, not secrecy of a distributed client secret.

## Use My Channel

Choose **My Channel** or Settings → Integrations. Continue with Google, select the channel account and grant both read-only permissions. Review channel totals, recent performance (requested 28 days; reporting can lag), and your uploads. Load more videos if needed. Confirm applicable YouTube data policies and select a video to analyze its accessible comments and replies. No separate YouTube API key is needed for this owner-video flow.

This initial implementation analyzes one selected video at a time; it does not aggregate comments across the entire channel or perform cross-video AI chat. The channel workspace uses local descriptive analysis only. Public video research and optional AI retain their existing independent settings.

Tokens are held in memory and expire without automatic refresh. Reconnect after expiration. Disconnect removes temporary channel reports and attempts to revoke the access token; if revocation fails, revoke access in your [Google account](https://myaccount.google.com/connections). Temporary reports are removed on normal application exit; a crash can leave temporary files, and downloaded copies are not removed automatically. Review/delete data and backups according to platform policies and applicable law. Do not expose the local studio on a public interface. Public and private hosted Spaces do not enable this desktop OAuth integration.

## References

- [Google desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app)
- [YouTube channels API](https://developers.google.com/youtube/v3/docs/channels/list)
- [YouTube Analytics reports](https://developers.google.com/youtube/analytics/reference/reports/query)
- [YouTube Developer Policies](https://developers.google.com/youtube/terms/developer-policies)

Live OAuth and analytics require a configured Google project and authorized test channel. Automated tests use mocked responses.
