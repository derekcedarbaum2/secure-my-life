# Secure My Life — Your AI Personal Risk Officer

If you lost your phone tonight, could you still open your email, sign in to your bank and get into your password manager? If a credit bureau said it received your child's paperwork six weeks ago, who would remember to check whether the freeze went through?

Wealthy families can hire a personal risk officer or a family office to connect those dots and follow through. **Secure My Life brings that kind of coordination to a US household.** It interviews you one question at a time, shows the whole ranked plan before any fixes, and keeps track of what worked, who owes you an answer and when to follow up. Come back in ten minutes or in two months.

The assistant works with you when you open it. You stay in control of changes, sign-ins and decisions. [See what we learned from five firms](docs/service-comparison.md) and where a professional or a monitoring service is still needed.

**[Download the skill ZIP](downloads/secure-my-life.zip?raw=1)** · [Read the interview](skills/secure-my-life/references/interview.md) · [See the questions](skills/secure-my-life/references/questions.md) · [Check how records work](skills/secure-my-life/references/records.md)

> If money is moving, someone is monitoring you or a device has been stolen, use the [immediate safety guide](skills/secure-my-life/references/incidents.md) first. Avoid entering private information here or in GitHub issues.

## Get started

1. Download the skill ZIP above. Review the files before enabling a skill with access to personal information. For assistants that support ZIP skill uploads, use the skill upload option. Otherwise extract the folder and follow the instructions below.
2. Open a private conversation in your assistant and ask **“Use secure-my-life to interview me about my household. Ask one question at a time. Show me all priorities before changing anything.”**
3. Choose local files, a private Google Sheet, an Excel workbook in personal OneDrive or optional [private GitHub history](skills/secure-my-life/references/github.md). The assistant can guide setup even if you have never used GitHub. The [blank nine-tab tracker](skills/secure-my-life/assets/tracker.xlsx?raw=1) comes in the ZIP. Keep a working copy outside the install folder. Cloud updates require an authorized tool and verified private sharing. If neither storage option is available, you can pause and resume with a checkpoint in the conversation.

| Client | Manual installation |
|---|---|
| [Codex](https://learn.chatgpt.com/docs/build-skills) | Copy the extracted `secure-my-life` folder into `~/.agents/skills/`. Start a new session and invoke `$secure-my-life`. |
| [Claude Code](https://code.claude.com/docs/en/skills) | Copy the folder into `~/.claude/skills/` and invoke `/secure-my-life`. |
| Other compatible assistants | Import or copy the entire skill folder with `SKILL.md` at its top level. Keep references, assets and scripts together. |

If you cloned this repository, the same folder is in [skills/secure-my-life](skills/secure-my-life/). From the repository root you can also use the [skills CLI](https://github.com/vercel-labs/skills) with `npx skills add . --skill secure-my-life -g`. No extra interview skill, subscription to a monitoring service or access to your bank is required by this package. Host availability and tool permissions vary.

## Which password manager and authenticator should I use?

The interview checks your devices and browsers, budget, accessibility needs, sharing preferences and how you would get back in after losing a phone. The [selection guide](skills/secure-my-life/references/choosing-tools.md) helps the assistant recommend a best fit and an alternative for each decision in the full plan. Keeping your existing setup is an option. If a bank requires its own app, that exception stays visible.

For example, if the only code that unlocks your vault is inside that vault, the first priority is an independent way back in. A different subscription alone cannot solve that problem.

## What if I have never signed in?

The interview checks [unclaimed online access](skills/secure-my-life/references/first-access.md), including my Social Security for each eligible adult and old workplace plans. A login with an identity provider alone leaves the service check open. You handle identity checks privately. The assistant never needs a Social Security number or a photo of an ID.

## What does “my account is secure” mean?

The interview tracks [each protection](skills/secure-my-life/references/account-checks.md) separately. For each important account, cover ownership, authentication, recovery, telephone security, access permissions, asset movement, alerts and the next review. One answer can cover several checks when it supplies the details. A successful sign-in alone cannot close the rest.

For example, a broker may confirm a lock on full outgoing transfers while a partial transfer inquiry is still waiting for a reply. You can follow up on that request and check alerts independently. Each result has its own evidence and review date or trigger. The interview also covers Login.gov and ID.me separately from government services, IRS permissions, card enrollments in digital wallets and financial app access.

## Switch between phone and computer

Say **“I'm switching devices. Save where we stopped.”** On the next device, open the same private conversation and say **“Continue here.”** This works in either direction when the app syncs the chat. In [ChatGPT](https://help.openai.com/en/articles/20001723-using-the-new-experience-in-the-chatgpt-mobile-app), use the same account and workspace. Local files and tools can differ between devices.

If you're opening a new conversation, use the easiest [handoff](skills/secure-my-life/references/handoff.md) available.

| What you have | How to continue |
|---|---|
| A private spreadsheet or private GitHub history | Ask the assistant to reopen the same verified tracker and check for newer edits. |
| A local save and a compatible assistant on both devices | Ask for a transfer file. Move the single **Continue.json** privately and paste the separate save sentence into the new chat. The file is unencrypted and contains the review. The sentence alone cannot retrieve it. |
| Chat only | Ask for a short, copyable handoff. Paste it in the new private chat. It carries your stopping point and selected facts. A partial summary cannot restore a complete history. |

The **inbox** is a list of unresolved replies inside your private review. If the broker told you “transfers are covered,” the next assistant can remember that wording and ask which transfers the broker meant. Neither transfer check is marked complete. The inbox has no connection to email.

Use the updated package at both ends when saving a question or inbox. Earlier version 4 records still open. The receiving assistant checks privacy and scope again. Prior approval to change settings never travels with a save.

## Pick up where you left off

Version 4 records **who has authority, whose consent is current, what was checked and what evidence was found** in separate fields. A skipped question stays open. A real attempt without a clear result creates a follow-up. A receipt alone never verifies a protection.

For local and GitHub saves, one structured JSON record preserves the complete history. The readable CSV is rebuilt from it and checked on restore. The workbook uses matching columns for people, answers and events. Choose one primary record so that edits never compete across copies.

Using a saved version 1, 2 or 3 review? Ask the assistant to [upgrade a private copy](skills/secure-my-life/references/records.md) before continuing. Your existing history and review dates carry forward. Only new or unresolved questions need answers.

A household review can run for months. Come back in a private chat and say **“Resume my household review. I have 15 minutes. What changed and who am I waiting on?”** Or ask **“Show just my brokerage. When did we last verify each protection?”** Give the assistant access to the current record through the agreed private channel. You can switch assistants or devices without relying on chat memory.

The assistant asks about new replies, then shows completed work, unanswered requests, overdue checks, blockers, maintenance and one useful next step. If you paused intake, it continues with the next missing fact. A check date only appears when you return. It never schedules a message or changes a setting on its own.

| Where you save | What you get |
|---|---|
| On your device | Dated folders. A readable Progress.csv and the complete case.json travel together. Keep the latest verified pair unchanged for the next session. A private workbook also works without Python. |
| Google Sheets or Excel on OneDrive | One private workbook with dated history, review dates and results, when authorized tools can verify access. |
| Personal GitHub, optional | The assistant offers setup for a **separate private repository**. Each approved save versions just the checkpoint pair. A new device can read the last verified commit. GitHub receives readable data and retains history. |
| Conversation only | A handoff for the next visit. Keep a private copy if you need to switch conversations. |

**Never add your records to this project.** Use aliases and keep proof documents, account identifiers and secrets elsewhere. A repo marked private can still expose information to authorized apps. If access or a save cannot be verified, keep the last good local version.

See [return visits](skills/secure-my-life/references/check-ins.md), [save and restore commands](skills/secure-my-life/references/records.md) and [verified spreadsheet transfers](skills/secure-my-life/references/sheets.md). The optional transfer tool checks all nine tabs and rebuilds the original checkpoint pair. Your assistant handles the connection with your approval. Keep one primary record. A second copy needs its own permission and verification.

## What the interview catches

| You say | The next question might be |
|---|---|
| “I set up two-factor authentication.” | If you lost your phone, could you still open the inbox that resets your passwords? |
| “My AI assistant can read my drive.” | Which kinds of files should it never be able to open? |
| “We have a new caregiver.” | Does the previous caregiver still have a working invitation to your home? |
| “The closing instructions changed.” | How would you reach the escrow office without using anything in that message? |
| “Our TV is pretty old.” | Is it connected directly, through a streaming player, or both? |
| “I froze the kids’ credit.” | Which bureau confirmed a freeze for each child? |
| “My partner handles the bills.” | If they were suddenly unavailable, who could pay the next bill with their own authorized access? |
| “I sell things online.” | Who can change where your sales proceeds are deposited? |

The interview adapts to individuals, partners, children, teens, caregivers, relatives in other states, renters, owners and small businesses. It covers phones, computers, home networks, smart devices, email, backups, apps, financial accounts, identity protection, opt-outs, California DROP, property records, insurance and legal continuity. It asks about roles and age bands instead of names and dates of birth.

## What you get

The assistant asks for one fact at a time and uses anything you have already answered. Ask for a faster pace to get up to three short questions per turn. A skipped answer pauses the review. “I checked but found no confirmation” counts as an answer and leaves a follow-up open. After you confirm coverage, the assistant shows all priorities, including evidence, dependencies, who can act and how to tell whether a fix worked. A plan might include these fictional rows.

| Priority | Finding | Next step | Proof |
|---|---|---|---|
| First | Only one device can unlock the main inbox | Test a separate sign-in method with the original session still open | Owner can sign in without that device |
| Next | A child's freeze letter arrived but no decision is on file | Check the outstanding request with that bureau | Bureau confirms the child's freeze |
| Later | A TV shares viewing data | Review its recognition settings and any connected player | Reopen privacy settings and test playback |

[Approved batches](skills/secure-my-life/references/batches.md) let an assistant with suitable tools handle agreed checks, packet preparation and eligible routine changes. The assistant waits until you have read the whole plan, then asks for approval of a specific batch. It pauses for private steps and unexpected results. You control sign-in, signatures, submissions, money movement and legal decisions. Guidance and record-keeping work without device control. There is no background agent, automatic enrollment, internet scanner or guarantee against loss.

## Privacy and limits

The [offline helper](skills/secure-my-life/scripts/review.py) is optional. It uses only the Python 3.9+ standard library. It checks intake coverage, orders a draft plan, exports CSV copies and checks that the restored files agree. It never uploads anything. It cannot determine whether an answer is truthful, verify legal authority, protect unencrypted files or enforce another assistant's behavior. The assistant may use the web, connected tools and cloud storage under your chosen permissions. Your assistant and storage provider may retain data.

Keep household records outside this software repository and the installed skill folder. Never send passwords, recovery codes, identity documents or financial identifiers to a chat. Use authorized accounts and safe channels. Consult qualified legal, tax, financial and security professionals when the situation calls for them. Check current official procedures before acting.

## Maintainers

Run `python3 -B -m unittest discover -s tests -v` at the repository root. After changing a packaged file, rebuild the upload package with `python3 -B package_skill.py` before running the tests. The tests use synthetic inputs. To replay six months of visits, run `python3 -B tests/six_months.py /absolute/path/to/downloads/secure-my-life.zip /absolute/path/to/new-results` using a trusted build and a new output directory outside Git. Each visit starts a new process using the last checkpoint. To rehearse two devices and a stale write using only local Git, run `python3 -B tests/git_trial.py /absolute/path/to/new-results/2026-*` in a shell that expands the dated folders in order. To simulate a phone-to-computer round trip with a fresh copy on each device, run `python3 -B tests/device_transfer.py /absolute/path/to/downloads/secure-my-life.zip /absolute/path/to/new-results` after the six-month replay. For conversational checks, try [the evaluation scenarios](tests/scenarios.md) in fresh sessions without live accounts. Never attach real case files or unredacted screenshots to a bug report.
