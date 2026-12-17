# Use existing subscriptions with coding agents

Reviewed on 2026-10-10. This research distinguishes a client's authentication
support from the provider's permission and billing rules. Account tiers,
entitlements, and actual usage consumption still need verification. No account
credentials were read or changed for this research.

## Choose the first comparison

Start with Pi, OpenCode, and the official Codex CLI using the same available
OpenAI model and reasoning level. OpenAI explicitly lists both Pi and OpenCode
as open-source Sign in with ChatGPT integrations. Their inclusion is stronger
evidence than a community authentication plugin merely working.
[OpenAI integration directory](https://learn.chatgpt.com/docs/sign-in-with-chatgpt)

Keep official Claude Code as the subscription baseline for Claude. For a Pi or
OpenCode Claude comparison, prefer an Anthropic API key backed by included Max
API credits if eligible. Treat direct Claude subscription authentication as a
separate experiment whose billing and permitted integration need verification.
The evidence below explains why.

| Client | Documented access | Comparison implication |
| --- | --- | --- |
| Codex CLI | ChatGPT sign-in or usage-billed API key | Record which authentication method is active; they have different billing. |
| Claude Code | Claude plan sign-in, Console authentication, or supported cloud provider | Use the unmodified official client for the Claude subscription baseline. |
| Pi | Provider-specific OAuth or API-key login; private `auth.json` | Check the installed version's provider menu and selected provider before running. |
| OpenCode | Built-in ChatGPT Plus/Pro sign-in or API key | No extra OpenAI authentication plugin is required by current documentation. |

Sources: [Codex authentication](https://learn.chatgpt.com/docs/auth),
[Claude Code authentication](https://code.claude.com/docs/en/authentication),
[Pi provider documentation](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/providers.md),
[OpenCode providers](https://opencode.ai/docs/providers/).

## Account for shared OpenAI usage

Changing clients does not create another allowance. Eligible requests in connected
apps draw from existing ChatGPT Work/Codex usage. Supported integrations can have
weekly per-app caps; these neither reserve nor increase your overall allowance.
Usage rates can differ by app and task. Record before/after usage alongside
completed work, corrections, and elapsed runtime.
[OpenAI plan use and limits](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites)

Use each client's supported sign-in flow. OpenAI's 2026-09-29 terms require local,
user-controlled token storage, accurate app identity, and authorized use; they
prohibit account rotation to bypass limits. They also distinguish connecting an
app from providing general-purpose access to unrelated tools.
[Sign in with ChatGPT terms](https://openai.com/policies/sign-in-with-chatgpt-terms/)

## Resolve the Claude billing distinction

Anthropic's current pages do not support a simple claim that all third-party
Claude usage is banned, included, or always billed as extra usage:

- The SDK help page, updated **2026-10-07**, says Claude Agent SDK, `claude -p`,
  and third-party apps can still draw from subscription limits. The planned SDK
  billing changes were paused in June.
  [Claude Agent SDK plan access](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan)
- The account login policy prefers API authentication for third-party tools.
  Anthropic may allow certain tools for paid subscribers with usage credits
  enabled, but reserves the right to bill those credits. It prohibits tools
  that misrepresent their identity or attempt to route third-party traffic
  against subscription limits.
  [Claude account authentication policy](https://support.claude.com/en/articles/13189465-log-in-to-your-claude-account)
- Claude Code's legal page restricts developers offering Claude.ai login in
  their own applications, while explicitly allowing users to sign in to the
  unmodified Claude Code binary hosted by another platform under its stated
  conditions.
  [Claude Code credential rules](https://code.claude.com/docs/en/legal-and-compliance)
- OpenCode's provider page says bundled Claude subscription plugins were
  removed in 1.3.0 and describes them as prohibited. The same section retains
  contradictory instructions to select Claude Pro/Max. Do not use that stale
  step as evidence of current support.
  [OpenCode Anthropic provider](https://opencode.ai/docs/providers/#anthropic)

Pi's installed-version warning that Anthropic OAuth may consume paid extra
usage is therefore material, but it does not settle all current policy or
billing cases. A successful login alone proves neither included usage nor
provider approval. Avoid plugins that impersonate Claude Code or change billing
headers to obtain its allowance. Keep the warning enabled and verify the actual
billing path before a sustained run.

## Claim included Claude API value if eligible

Anthropic now offers monthly Claude Platform credits on **Max 5x ($100)** and
**Max 20x ($200)**. Team credits are $20 per Standard seat and $100 per Premium
seat, pooled with a $500 monthly cap. Pro is ineligible. Eligible subscribers
claim by linking one Console organization after seven days on the plan.

Credits expire each billing cycle and are separate from Claude/Claude Code plan
limits. They cover API and Agent SDK usage; they do not cover interactive Claude
Code, Claude extra usage, or third-party cloud inference. When credits run out,
purchased credits or auto-reload can continue spending; without another balance,
requests stop. Organization linking requires care because users cannot change
the link themselves.
[Monthly API credit eligibility, claiming, and billing](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-and-team-plans)

Recommendation: if Max credits are available, use that API budget for Pi/OpenCode
Claude trials while retaining official Claude Code for included interactive
usage. This gives a clear billing boundary without an authentication workaround.

## Preserve durable configuration

Sync model preferences, reviewed package versions, prompts, and selected skills.
Keep authentication and session data local. Pi explicitly marks `auth.json` as
private; OpenCode stores provider credentials separately in its data directory.
Use environment references for API keys rather than literal values in synced
configuration.
[Pi credentials](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/providers.md),
[OpenCode credentials and configuration](https://opencode.ai/docs/providers/)

## Verify the remaining unknowns

- Identify current subscription tiers and whether Max/Team API credits are claimed.
- Record installed client/package versions and actual available models; upstream
  `main` documentation can exceed an installed release's capabilities.
- Verify Pi's current GitHub Copilot access separately before counting it as free
  capacity. A configured provider does not establish the account's allowance.
- Compare identical repository snapshots and prompts in isolated directories.
  Record model, reasoning level, auth/billing route, loaded tools, correctness,
  human corrections, and usage. Different models measure the whole setup rather
  than client quality alone.
- Measure native Windows build and rendered application checks separately from
  code generation. A client that writes plausible code but cannot complete the
  workflow has not passed the comparison.
