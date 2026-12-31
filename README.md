# Secure My Life

*Your AI personal risk officer*

I built Secure My Life to protect my family's accounts, finances and personal information in the era of ablated AI.

By ablated AI, I mean models with [safeguards removed](https://internationalaisafetyreport.org/publication/2026-report-executive-summary). I expect sophisticated attackers to use them to target more people at once. Less sophisticated attackers will be able to pull off scams that once required technical expertise.

This skill helps US households decide what to secure first and limit the damage if someone gets in.

> For suspected fraud, unwanted monitoring or a stolen device, start with the [immediate safety guide](skills/secure-my-life/references/incidents.md).

## Get started

[Download the skill ZIP](downloads/secure-my-life.zip?raw=1) or [preview the questions](skills/secure-my-life/references/questions.md).

[Install the skill](#installation) in your AI assistant. Open an unshared chat and use labels like "Bank A" and "Child 1." Keep passwords, recovery codes, ID documents and account numbers out of chat. Paste this prompt.

> Use secure-my-life to interview me about my household. Ask one question at a time. Show me all priorities before changing anything.

GitHub and spreadsheets are optional. You can do the interview without giving the assistant access to your bank or devices.

### Installation

Review the files before installing. In [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), look under **Plugins > Skills > Add** for "Upload from your computer." Availability depends on your account and workspace.

<details>
<summary>Install in Codex, Claude Code or another assistant</summary>

If your assistant accepts skill ZIPs, upload the downloaded ZIP. For manual installation, extract it and copy the whole `secure-my-life` folder. Keep `SKILL.md` at the top of that folder.

| Assistant | Copy the folder into | Start a new session and type |
|---|---|---|
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/` | `$secure-my-life` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `/secure-my-life` |

If you cloned this repository, use [skills/secure-my-life](skills/secure-my-life/) or run `npx skills add . --skill secure-my-life -g` from the repository root with the [skills CLI](https://github.com/vercel-labs/skills).

</details>

## What you get

Suppose you mailed a request to freeze your child's credit six weeks ago. The bureau says it received the letter. Did it freeze your child's credit? The assistant tracks each child and bureau separately until you know the answer.

For example, a household with three open items might see this plan.

| Priority | What you found | Next step |
|---|---|---|
| First | Your bank and an old shopping account share a password | Give each account a unique password and turn on two-factor authentication where available |
| Next | The bureau received your letter | Ask the bureau whether the freeze is in effect |
| Later | Your TV shares what you watch | Check privacy settings on the TV and streaming player, then test playback |

You can split the [interview](skills/secure-my-life/references/interview.md) across visits or ask for up to three questions at a time. You'll see the full plan once you've answered every relevant question and confirmed what to include. Skipping a question pauses the review. "I checked but couldn't confirm it" counts as an answer and creates a follow-up.

After you read the plan, you decide [which steps to approve together](skills/secure-my-life/references/batches.md). With the right tools, the assistant can prepare letters or help change settings. It stops if something unexpected happens. You sign in, sign documents and submit forms yourself. You control all financial and legal decisions.

## What will it ask me?

The assistant asks who you look after and what you have permission to do for each person. Each adult decides whether to participate. You can plan how to help a relative without opening their accounts.

| You say | The assistant asks |
|---|---|
| "I use a password manager." | Does it flag any passwords you still use on more than one site? |
| "I'd recognize my kid's voice." | If they called asking for money, how would you verify it was them? |
| "My AI assistant can read my drive." | Which files should it never be able to open? |
| "I have a Login.gov account." | Have you used it to reach your own Social Security page? |
| "My broker blocks transfers." | Does that include partial transfers? |
| "My partner handles the bills." | Who could pay the next bill if your partner were unavailable? |

The plan [recommends a password manager and a way to verify sign-ins](skills/secure-my-life/references/choosing-tools.md). For each choice, the assistant compares two options against your devices, budget and accessibility needs. That may mean keeping an authenticator you already use, especially if your bank requires its own app.

The [account recovery check](skills/secure-my-life/references/accounts.md) asks a separate question. If you lost your phone tonight, could you still get into your email and bank account?

<details>
<summary>See the other topics and guides</summary>

- [Phones and computers](skills/secure-my-life/references/devices.md), [Wi-Fi and smart devices](skills/secure-my-life/references/home-network.md), [backups and AI access](skills/secure-my-life/references/recovery.md)
- [Account access and recovery](skills/secure-my-life/references/account-checks.md), [Login.gov, ID.me and old workplace plans](skills/secure-my-life/references/first-access.md)
- [Banks, investments and IRS permissions](skills/secure-my-life/references/finance.md), [credit freezes](skills/secure-my-life/references/credit.md), [opt-outs and California's DROP deletion service](skills/secure-my-life/references/privacy.md)
- [Caregivers and home access](skills/secure-my-life/references/family-risk.md), [insurance and estate planning](skills/secure-my-life/references/continuity.md), [property records and small businesses](skills/secure-my-life/references/property-business.md)

</details>

## How do I save my progress?

Choose one private place for your record, outside the installed skill folder and this public repository. Never post household details in GitHub issues.

| Where to save | How it works |
|---|---|
| Your device | Use a private copy of the [blank spreadsheet](skills/secure-my-life/assets/tracker.xlsx?raw=1) included in the ZIP, or ask the assistant to save local files. |
| Google Sheets or Excel on OneDrive | Use a private workbook. The assistant needs your permission and a way to [verify who has access](skills/secure-my-life/references/sheets.md) before writing. |
| [Private GitHub repository](skills/secure-my-life/references/github.md) | The assistant can help you set up a separate repository. GitHub keeps earlier versions. Anyone with access, including authorized apps, can read them. |

Prefer to stay in chat? Ask for a short summary and the next question. A summary can leave out earlier answers. Your assistant and storage provider may retain data.

## How do I pick up where I left off?

> Resume my household review. I have 15 minutes. What changed and who am I waiting on?

If you paused the interview, the assistant starts with the next unanswered question. Once you have a plan, it asks about new replies and [shows what's overdue](skills/secure-my-life/references/check-ins.md). It won't monitor your accounts or send reminders between visits.

To [switch between your phone and computer](skills/secure-my-life/references/handoff.md), say "I'm switching devices. Save where we stopped." Wait for confirmation. If your app syncs chats, open the same conversation on the other device and say "Continue here." In [ChatGPT](https://help.openai.com/en/articles/20001723-using-the-new-experience-in-the-chatgpt-mobile-app), use the same account and workspace.

Local files and installed skills may stay on the first device. The assistant checks permissions before reopening your records. Approvals expire when you switch devices.

<details>
<summary>Moving to a new chat</summary>

If both devices can access your private tracker, ask the assistant to check for newer edits and open the latest copy. If you only have a summary, paste it into the new private chat and fill in any gaps.

To move a full local review, use the current skill on both devices. Ask for a transfer file and a separate sentence with the save number. Move `Continue.json` privately and paste the sentence into the new chat. The file contains your entire review in readable, unencrypted form. The sentence alone can't retrieve it.

The review has an inbox for replies you still need to clarify. If your broker says "transfers are covered," the assistant can ask which transfers the broker meant. This inbox has no connection to your email.

</details>

<details>
<summary>Local files, older reviews and the offline helper</summary>

Keep `case.json` and `Progress.csv` together and unchanged. The first file contains the full review. The second is a receipt during the interview and a readable progress report once you have a plan. If the assistant can't verify a save, keep the last copy you know worked.

Version 4 records who can act and who agreed. It also keeps track of what you checked and what evidence you found. Earlier version 4 saves still open. For versions 1, 2 or 3, ask the assistant to [upgrade a private copy](skills/secure-my-life/references/records.md) so you keep your history and review dates.

The optional [offline helper](skills/secure-my-life/scripts/review.py) uses Python 3.9+ with no additional packages. It checks for missing answers, sorts the plan and compares restored files. It never uploads data. It can't verify legal authority, encrypt your files or control what your assistant does with connected tools.

</details>

## Why I built this

Going into 2027, I wanted to know how much damage someone could do with information about my family that's already public or has leaked in a breach.

If a password leaked from some random app I used eight years ago, would it still work at my bank? If someone [used AI to imitate one of my kids](https://www.ic3.gov/psa/2024/psa241203) and called asking for money, how would I verify who was calling?

I can't patch my bank's software. I can make sure every account has a unique password, check which apps still have access and set alerts for withdrawals. For my kids, I track each credit freeze request until the bureau confirms it went through.

Wealthy families can hire a personal risk officer to keep track of all of this. I wanted a way for anyone to work through it with an AI assistant and pick up where they left off a few weeks later.

[See how five firms handle these risks](docs/service-comparison.md) and when to bring in a professional. The skill can't guarantee protection against loss. Check current official instructions before acting and consult qualified professionals for legal, tax, financial or security advice.

## Maintainers

<details>
<summary>Build the ZIP and run the tests</summary>

Run these commands from the repository root. Rebuild the ZIP after changing any packaged file.

```sh
python3 -B package_skill.py
python3 -B -m unittest discover -s tests -v
```

To replay six months of fictional visits, use a trusted ZIP and a new output directory outside Git. Replace the example paths with absolute paths. Run the replay first. The other two tests reuse its results.

```sh
python3 -B tests/six_months.py /absolute/path/to/downloads/secure-my-life.zip /absolute/path/to/new-results
python3 -B tests/device_transfer.py /absolute/path/to/downloads/secure-my-life.zip /absolute/path/to/new-results
python3 -B tests/git_trial.py /absolute/path/to/new-results/2026-*
```

Each visit starts a new process. The device test simulates a round trip between a phone and computer. The local Git test checks what happens when two devices save conflicting edits. Use a shell that expands the dated folders in order.

</details>

Run the [conversation scenarios](tests/scenarios.md) in fresh sessions without live accounts. Keep real case files and private screenshots out of bug reports.
