# Secure My Life

A guided security review for US households. Start with the people you look after, the devices you use and the accounts you rely on. Finish the interview before making changes. See everything that needs attention, then approve the work in small batches.

**[Download the skill ZIP](downloads/secure-my-life.zip?raw=1)** · [Read the interview](skills/secure-my-life/references/interview.md) · [See the questions](skills/secure-my-life/references/questions.md) · [Check how records work](skills/secure-my-life/references/records.md)

> If money is moving, someone is monitoring you or a device has been stolen, use the [immediate safety guide](skills/secure-my-life/references/incidents.md) first. Avoid entering private information here or in GitHub issues.

## Get started

1. Download the skill ZIP above. Review the files before enabling a skill with access to personal information. For assistants that support ZIP skill uploads, use the skill upload option. Otherwise extract the folder and follow the instructions below.
2. Open a private conversation in your assistant and ask **“Use secure-my-life to interview me about my household. Ask one question at a time. Show me all priorities before changing anything.”**
3. Choose a local record, a private Google Sheet or an Excel workbook in personal OneDrive. The [blank eight-tab tracker](skills/secure-my-life/assets/tracker.xlsx?raw=1) comes in the ZIP. Keep a working copy outside the install folder. Cloud updates require an authorized tool and verified private sharing. If neither storage option is available, you can pause and resume with a checkpoint in the conversation.

| Client | Manual installation |
|---|---|
| [Codex](https://learn.chatgpt.com/docs/build-skills) | Copy the extracted `secure-my-life` folder into `~/.agents/skills/`. Start a new session and invoke `$secure-my-life`. |
| [Claude Code](https://code.claude.com/docs/en/skills) | Copy the folder into `~/.claude/skills/` and invoke `/secure-my-life`. |
| Other compatible assistants | Import or copy the entire skill folder with `SKILL.md` at its top level. Keep references, assets and scripts together. |

If you cloned this repository, the same folder is in [skills/secure-my-life](skills/secure-my-life/). From the repository root you can also use the [skills CLI](https://github.com/vercel-labs/skills) with `npx skills add . --skill secure-my-life -g`. No extra interview skill, subscription to a monitoring service or access to your bank is required by this package. Host availability and tool permissions vary.

## What the interview catches

| You say | The next question might be |
|---|---|
| “I set up two-factor authentication.” | If you lost your phone, could you still open the inbox that resets your passwords? |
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

The [offline helper](skills/secure-my-life/scripts/review.py) is optional. It uses only the Python 3.9+ standard library. It checks intake coverage, orders a draft plan and exports CSV copies. It cannot determine whether an answer is truthful, verify legal authority, protect unencrypted files or enforce another assistant's behavior. The assistant may use the web, connected tools and cloud storage under your chosen permissions. Your assistant and storage provider may retain data.

Keep household records outside the repository and skill folder. Never send passwords, recovery codes, identity documents or financial identifiers to a chat. Use authorized accounts and safe channels. Consult qualified legal, tax, financial and security professionals when the situation calls for them. Check current official procedures before acting.

## Maintainers

Run `python3 -B -m unittest discover -s tests -v` at the repository root. After changing a packaged file, rebuild the upload package with `python3 -B package_skill.py` before running the tests. The tests use synthetic inputs. For conversational checks, try [the evaluation scenarios](tests/scenarios.md) in fresh sessions without live accounts. Never attach real case files or unredacted screenshots to a bug report.
