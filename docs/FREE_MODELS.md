# Free models
Small public tasks can go to a free model through [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) (MIT, the project behind freellmapi.co), self-hosted and pinned in `config/freellmapi.json`. The paid Premium catalog is not used.

## What may be sent
Assume a provider may keep the text and train on it. Only text the sender declares public: general questions, wording, summaries of public material, throwaway examples about public code. Never personal or private data, credentials, private repositories, trading material, raw logs or transcripts. A pattern screen catches obvious mistakes; it cannot tell that text is public.

An answer is untrusted text. It is not evidence, a review verdict or a test result, and it grants nothing. Hermes workers have no network and do not use this; benchmark runs never do.

## Set up (owner, once per machine)
1. Create the free accounts yourself. Add no payment method or credits to any of them; that is what keeps them free.
   - Groq: an API key at console.groq.com. Turn on Zero Data Retention under Data Controls.
   - Cloudflare: a Workers Free account, and an API token limited to Workers AI.
   - OpenRouter (optional): an API key. Many free models answer only if Privacy settings allow training; decide that for your own account (the owner of this repository accepted it on 2026-12-31). Leave publishing of prompts off. Buy no credits and leave automatic top-up off.
   - Gemini (optional): an API key from aistudio.google.com in a project with **no billing account**. Unpaid use is read and used by Google; decide that for yourself. You must be 18 or older and use it for professional work, not in the EEA, UK or Switzerland.
2. Put `FREELLMAPI_ENCRYPTION_KEY` (64 random hex characters) in the environment, then `docker compose -f infra/freellmapi.compose.yaml up -d`.
3. Open http://127.0.0.1:3001 and create the local account. On the Keys page add the provider keys there, never in a chat or a file in this repository. The Cloudflare key is `account_id:token`.
4. Wait until the router has fetched its first model list (the Models page is filled). Then on the Keys page remove every other provider, including any "no key" providers the router switched on by itself, and turn the MCP server on (Agent compatibility).
5. Put the router's own key in `FREELLMAPI_KEY`, then `python -m jarvis.delegate admit`.

## Use
`python -m jarvis.delegate ask --public "Rewrite this sentence in plain English: ..."` or pipe the text in. A refusal says why; do the task with the native model then. Turn it off with `python -m jarvis.capability disable freellmapi` (`revoke freellmapi <reason>` is permanent for that version). After a disable, only the owner turns it back on, with `python -m jarvis.delegate admit --reenable`. Leave the router's response cache off; cached answers are refused.

Leave the router's routing strategy off `decision`, which can show part of a prompt to a second model that the route does not name.

Do not register the router's MCP server directly in Claude Code or Codex. Its `ask_freellmapi`, `set_routing_strategy` and `clear_cache` tools would skip the screen, the provider check and the receipt. `jarvis.delegate` is an MCP client of the same endpoint.

## Why these providers (checked 2026-12-31)
| Provider | Verdict | Reason |
|---|---|---|
| Groq | admitted | [No training](https://console.groq.com/docs/legal/services-agreement) (4.2); [not retained by default](https://console.groq.com/docs/your-data), up to 30 days for abuse logs. [Free plan limits](https://console.groq.com/docs/rate-limits) |
| Cloudflare Workers AI | admitted | [No training, no retention](https://developers.cloudflare.com/workers-ai/platform/privacy/); [10,000 neurons a day, then fails](https://developers.cloudflare.com/workers-ai/platform/pricing/) on the free plan |
| OpenRouter, free models | admitted, data use accepted by the owner (2026-12-31) | [Hosts may train on or keep](https://openrouter.ai/docs/guides/privacy/provider-logging) what is sent, depending on the account's settings and the host. [50 free requests a day](https://openrouter.ai/docs/faq) without credits. A model without `:free` is caught only after the send: its answer is discarded |
| Google Gemini | admitted, data use accepted by the owner (2026-12-31) | [Unpaid use](https://ai.google.dev/gemini-api/terms) improves Google's products and may be read by people. Unpaid only without a billing account. Check that [your region is served](https://ai.google.dev/gemini-api/docs/available-regions). Limits are shown [per project](https://aistudio.google.com/rate-limit) |
| Cerebras | left out | [No renewing free tier](https://inference-docs.cerebras.ai/support/rate-limits), only a $5 credit for 30 days |
| Mistral | left out | [Free accounts get no API use](https://docs.mistral.ai/admin/billing-usage/usage-limits) |
| NVIDIA | left out | [Trial terms](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) allow testing only and use content to improve models |
| No-key providers and all others | left out | Terms not reviewed here |

Adding one means reading its terms, adding it to `config/freellmapi.json` with the date, and admitting again. A new router version is reviewed the same way; do not enable its self-update.

The router also fetches its model list from api.freellmapi.co. That request carries no prompts.
