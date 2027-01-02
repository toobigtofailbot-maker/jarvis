# Free models
Small tasks can go to a free model through [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) (MIT, the project behind freellmapi.co), self-hosted and pinned in `config/freellmapi.json`. The paid Premium catalog is not used.

## What may be sent
Public text, and JARVIS source code and technical project context (the owner's authorization of 2026-12-31). Assume a provider may keep it, read it and train on it.

Never: credentials, tokens or keys; personal data; anything from another project, above all trading material; memory records; raw logs or transcripts. A screen refuses values held in this checkout's `.env` or in secret-named environment variables, common secret shapes, email addresses, home paths and a few trading words. It cannot tell whose a text is, does not detect other personal data and cannot find every secret, so the sender declares with `--shareable` and answers for it. The screen also refuses some harmless code, such as a line that assigns something named `token`; do that work natively and do not edit text to get it through.

An answer is untrusted text. It is not evidence, a review verdict or a test result, and it grants nothing. Hermes workers have no network and do not use this; controlled benchmark runs never do.

## Worth delegating
Worth it when the input or the draft is long and a rough result is cheap to check: first drafts of documentation or commit and PR text, summaries of a long file, boilerplate and test-case ideas, a second opinion on wording or an approach.

Not worth it for one-line questions (checking costs as much as answering), or for anything that decides acceptance: design authority, security judgement, review verdicts.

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
`python -m jarvis.delegate ask --shareable "Rewrite this sentence in plain English: ..."` or pipe the text in. Then record what became of the answer with `python -m jarvis.delegate rate <id> used|edited|redone`. `python -m jarvis.delegate report` totals calls, free tokens per provider and ratings; it does not measure native tokens saved.

Run it from the checkout that was admitted, which holds the registry and reads `FREELLMAPI_KEY` from its ignored `.env`. Use one such checkout per machine so the record stays in one place. A refusal says why; do the task with the native model then. `report` counts the one-word probe that each `admit` sends. Turn it off with `python -m jarvis.capability disable freellmapi` (`revoke freellmapi <reason>` is permanent for that version). After a disable, only the owner turns it back on, with `python -m jarvis.delegate admit --reenable`; that an agent does not pass it is a rule, not a control. The hold lives in that checkout's registry, so another checkout or `--state` directory does not see it. While any older version stays disabled or revoked, later admissions need the flag too. Leave the router's response cache off; cached answers are refused.

Nothing is sent while the router's routing strategy is `decision`, which can show part of a prompt to a second model that the route does not name.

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

## What has been shown
Delegation is not a B gate. The send screen, provider preflight, route check, receipts, disable and revoke are shown against a scripted router (`test_delegate`). Against the real 0.16.93 image: the MCP protocol and version check work, and admission is refused while the router has no model list. The provider check there predates that rule. On the owner's workstation at `479c31d` (the head before this change was rebuilt on main), admission passed and Groq, Cloudflare and four of six OpenRouter free models answered; Gemini's free tier was refused by Google. No native-token saving has been measured. That zero is charged rests on the accounts having no payment method or credits, which the code cannot read. The gate checks the route that answered, not the router's earlier failed attempts.
