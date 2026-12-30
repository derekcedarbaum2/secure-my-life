# Choosing a password manager and authenticator

A password manager saves a different password for each site. An authenticator can generate short-lived codes or handle a provider's approval prompts. Some people need only the tools they already have.

## During intake

Follow the [interview](interview.md). Interrupt for [active harm or monitoring](incidents.md). Use aliases and existing answers. Pick **one** relevant question, wait, then follow the answer. Track gaps separately under the person's vault and [each account's checks](account-checks.md). Never ask to see a vault, password, QR image, code, key, backup or recovery material.

Use the actual person's alias. Record a distinct open choice under [extra](records.md), for example `A.vaultFit` → `["What devices must the password manager support?", "P2", "Compare autofill on the required devices."]`. Use a separate `A.factorFit` for the sign-in method and `A.phoneLoss` for the independent way back in. Split any further unanswered facts. A sole way into the primary inbox or vault warrants P1. For a minor, ask the authorized guardian about age-appropriate controls, recovery and handoff.

- “What fills in your passwords today?” If nothing does, ask how they keep passwords unique. Separately check breach alerts, where passkeys live and what already works well.
- “Where does signing in give you trouble?” Check each required device, browser and app against the inventory. Ask about an expected platform switch. For accessibility, ask “What would make sign-in easier for you?” Consider screen readers, larger text, typing timed codes and handling a physical key. Leave managed devices to their administrator.
- “Would you prefer a free option or consider paying?” If needed, ask for a rough household spending limit. Check willingness to carry a key separately.
- “What needs to be shared day to day, if anything?” Separately ask who needs access. Then ask “What should someone be able to do if you can't respond?” Distinguish help with lockout, access to selected items and [incapacity or death](continuity.md). Establish each person's permission and service rules.
- “When you sign in to Bank A on a new device, what happens after the password?” Follow up on the specific app or method. Check the provider's public options yourself. Ask separately about keeping codes outside the vault, cloud sync preferences and willingness to maintain an offline backup when relevant.
- “Without Phone A, how would you unlock your password manager?” Trace the same question separately for the inbox, authenticator and sync account. Follow every dependency until a route works without that phone. Ask when the owner last tested it, then what happened. If none exists, record a lockout risk. Never start a reset to find out.

## Choose for the full plan

After complete intake and owner confirmation, give **one best fit and one alternative** for both password storage and sign-in protection. Name the product and tier or the exact existing method to keep. Explain why each fits this person, the main tradeoff, what would change the choice and how to recover after phone loss. Tie exceptions to account aliases. If only one method is allowed, explain that limit and give the provider's supported fallback if any.

Before recommending anything, verify current US cost, renewal terms, household limits, compatibility, recovery and transfer support on official pages. Include links and the check date in the private chat plan. Store only public source titles and dates in tracker notes. The helper rejects links. Count spare keys and paid features. If a decisive fact cannot be verified, mark that choice blocked and explain what remains to check. The examples below guide selection. Show only relevant choices.

Put the comparisons next to the affected plan items. For each, show **keep or choose**, **alternative**, **why it fits**, **what could go wrong** and **how to get back in**. A choice alone leaves setup and recovery unverified. If the owner needs help reading tiny codes, for example, check passkeys or accessible approval options before recommending another timed-code app.

**Save the comparison separately from the evidence.** Record preferences as reported facts. Once intake is complete and confirmed, put the concise recommendation in `work.action` of each person's reported `vaultFit` and `factorFit` extra rows, beginning with exactly `Comparison · `. For example, `Comparison · Keep the current free manager for both devices. A family tier adds sharing you do not need. Keep the independent recovery route.` This is advice, never proof or permission. Record any unresolved choice, migration, recovery gap or bank exception as a separate item with its own priority, next step and proof. Leave out guesses about unnamed providers.

Read back both comparisons in the full plan. Prioritize open incidents, blockers and follow-ups. A later event on a fit row supersedes its saved advice. Reassess on a device, budget or provider change and show current advice in chat. Use the next numbered extra for that person's revised comparison, for example `A.vaultFit2`, then `A.vaultFit3`. Number `A.factorFit2` independently. A newer row supersedes earlier advice even if blocked. Preserve prior evidence. Keep any new task, unresolved choice or exception on its own ID. Do not bring back superseded advice as an active instruction.

### Password storage

Keep a supported manager if it covers everyday autofill, accessible use, unique passwords, needed passkeys, privacy and recovery within budget. Prefer fixing a specific gap when switching adds risk.

| Household need | Candidate and deciding check |
| --- | --- |
| Mostly Apple devices | [Apple Passwords](https://support.apple.com/en-us/120758) supports shared groups and iCloud Keychain. Check every participant's devices and independent Apple Account recovery. |
| Android and Chrome | [Google Password Manager](https://support.google.com/accounts/answer/6208650?hl=en) fits an existing Google workflow. Verify which items are saved to the device or account and how the owner recovers Google access. |
| Mixed platforms or browsers on a tight budget | Check [Bitwarden Free](https://bitwarden.com/help/password-manager-plans/) against the [device list](https://bitwarden.com/download/). Compare the free sharing limits with the household's needs. |
| Separate private vaults and shared items | Compare [1Password Families](https://support.1password.com/explore/families/) with Bitwarden Families. A [1Password organizer](https://support.1password.com/recovery/) can help a participating member recover access. For an unreachable owner, [Bitwarden Emergency Access](https://bitwarden.com/help/emergency-access/) can grant view or takeover after a wait. Even view exposes the whole individual vault. Rule it out when only selected items should be accessible. |

Give each adult a separate login. Prefer provider delegation for personal services. Share only permitted items with consenting recipients. Vault access confers no legal authority.

**Apple example.** A trusted Mac might receive Apple verification codes. Check [Passwords and Keychain sync](https://support.apple.com/en-us/109016) separately. After approval, test opening the vault and a fresh inbox sign-in on that Mac without the iPhone. Then consider losing both devices. Check access to the trusted number, encrypted data recovery and the bank's own replacement procedure separately.

### Sign-in protection

Check whether each service uses a passkey as the primary sign-in or as a second factor. Check both the device and the manager against that exact flow. [Support can differ by platform](https://bitwarden.com/help/storing-passkeys/).

1. Prefer a [passkey](https://support.google.com/accounts/answer/13548313?hl=en) on a private device where supported. It resists fake sign-in sites and avoids timed typing. Check whether it syncs or stays on one device. For independence from the phone or vault, consider a [FIDO2 security key](https://support.google.com/accounts/answer/6103523?hl=en). Check USB or NFC compatibility, handling and a separately stored enrolled spare or approved alternative.
2. If the provider requires its own push app, keep it. A generic code app cannot replace that approval. Prefer [number matching](https://learn.microsoft.com/entra/identity/authentication/how-to-mfa-number-match) when offered. Deny unexpected prompts and follow [incident guidance](incidents.md). Check replacement rules. [Microsoft Authenticator](https://support.microsoft.com/en-us/authenticator/restore-account-credentials-from-microsoft-authenticator) restores across the same mobile platform and requires work or school accounts to register again.
3. For rotating codes (TOTP), keep a suitable existing app. Consider [Ente Auth](https://ente.com/help/auth/) for optional end-to-end encrypted sync across platforms, [Aegis](https://github.com/beemdevelopment/Aegis) for Android owners who can maintain encrypted backups, or [Google Authenticator](https://support.google.com/accounts/answer/1066447?hl=en) if Google recovery is independent. Manual Google transfer needs the old phone. Codes can be phished. Keep [text verification](https://consumer.ftc.gov/articles/use-two-factor-authentication-protect-your-accounts) if it is the only option.

Keeping codes beside passwords simplifies autofill but one unlocked vault exposes both. Favor independent protection for the vault, reset email and high-impact accounts. A separate app sharing the same locked sync account can still strand the owner. Never keep the vault's only second factor or recovery route inside it. Plan an independent backup, such as provider recovery codes secured offline. Keep encrypted backups away from the phone and their unlock method separately accessible.

## Move only with separate approval

Verify that a backup can be restored on the destination platform **without the source account or old phone**. For example, a [Bitwarden account-restricted export](https://bitwarden.com/help/encrypted-export/) requires the original account. A password-protected export has different recovery requirements. When independent restoration is unavailable, arrange transfer or re-enrollment while the old device still works. Coordinate work sign-in with the administrator before a phone trade-in.

Follow [plan review and approval](batches.md). The owner handles every secret and sign-in privately. Keep a trusted session open. Prefer supported direct transfer. If a [plaintext export](https://support.1password.com/export/) is unavoidable, the owner alone handles it in private encrypted storage outside sync and backups and removes temporary copies promptly after import. Never read, upload or commit an export.

Check counts, sample logins, autofill, attachments and sharing permissions. Verify passkeys and authenticator entries individually. Some require fresh enrollment. Check an independent sign-in without the original phone and verify backup restoration separately using a safe provider-supported method. Record outcomes only. Stop on failure, preserve old access and use only an approved rollback. Seek separate approval before revoking methods, deleting a vault or retiring a device.
