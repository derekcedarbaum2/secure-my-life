# Recovery and reducing exposure

For active compromise, harmful monitoring or ongoing fraud, give [immediate guidance](incidents.md). Otherwise complete intake before making a plan or changes. Ask one question at a time. Use broad categories and aliases only.

## Rehearse a loss

Ask **“What would you most regret losing if your devices and your main cloud account were unavailable tomorrow?”** Follow the answer through photos, records, messages, credentials or personal projects. Ask where each category lives, who can recover it, how much recent work could be lost and when someone last opened a restored copy.

After intake, agree on a small recovery test. Keep original files untouched.

1. Distinguish live sync, version history and independent copies. For example, [iCloud Photos](https://support.apple.com/en-us/108782) can propagate a deletion across devices. Check whether a backup contains full originals or only optimized previews.
2. Identify a separate, encrypted backup with a known date. Consider an [offline copy](https://www.cisa.gov/sites/default/files/2025-03/StopRansomware-Guide%20508.pdf#page=5) for irreplaceable data. The owner privately checks whether they can unlock it without the missing computer, phone or primary inbox. Follow [sign-in dependencies](accounts.md).
3. Restore a harmless sample to an empty, separate location. Open it and compare contents, date or full resolution. Never overwrite a live folder. If restoration requires wiping or replacing a device, defer until a spare and a separate plan are available.
4. Record scope, backup date, test date, what opened and remaining gaps. One recovered photo proves only that sample. On failure, keep the original and last usable backup, stop cleanup and resolve the missing access or coverage first.

**After a move or backup warning**, check the new path, cloud-only placeholders, excluded files and [individual sync errors](https://help.dropbox.com/sync/check-sync-status). Check that scheduled jobs still use the right location. Compare current source versions with destination copies and verify that the new path is backed up. Keep originals until discrepancies are resolved. A successful job summary alone is insufficient.

## Trace who else can see a copy

Ask **“Where do you share documents, photos or screen captures?”** Check only the surfaces the owner approves.

- **Cloud and family sharing.** Check public links, direct invitations, group membership, shared albums and [parent folder permissions](https://support.google.com/drive/answer/7166529). Ask who still needs access. If approved, narrow one grant. Have the owner verify that unintended access ended and intended collaborators still work. Restore only a necessary named grant if something breaks. Downloaded copies can remain.
- **Hidden access paths.** Treat [private calendar feeds](https://support.google.com/calendar/answer/37648), backup codes and invitation links as secrets. If exposed, have the owner privately revoke or replace them through the issuer and check affected clients. Never paste them into a tracker.
- **AI tools.** Review shared conversations, uploaded files, connected drives, saved memory, training controls and retention separately. Check the provider's current [data controls](https://help.openai.com/en/articles/7730893-data-controls-in-chatgpt) and [file retention](https://help.openai.com/en/articles/8983778-chat-and-file-retention-in-chatgpt). Deleting a chat may leave a saved file. Use invented input when asking for help.
- **Personal projects.** Include authorized repositories, logs, build artifacts and synced configuration backups. A [leaked credential](https://docs.github.com/en/code-security/tutorials/remediate-leaked-secrets/remediating-a-leaked-secret) needs prompt issuer-side revocation or rotation by its owner. Coordinate dependencies, verify replacement service health and check issuer activity. Editing one file leaves other copies possible. Escalate workplace material to its administrator.

## Keep sensitive files outside an agent's reach

During intake ask “Which types of files should your assistant never be able to open?” Ask next which tools could reach them. Track each tool and route separately, such as `home.driveGrantA`, `Mac.localAgentA` and `home.retainedCopyA`. Record only broad categories, access level and status. Never ask the assistant to find or read a real private document to prove access. If exposure is active, switch to [incident guidance](incidents.md).

For intake, the owner may privately read existing permissions when safe without triggering a change or notification. Record an inconclusive check only after an actual attempt. Pause on any unanswered fact. After plan review and specific permission, have the owner test one route at a time.

1. Compare the intended scope with the actual [connected app permissions](https://support.google.com/accounts/answer/13533235?hl=en), shared folders and link access. Distinguish sign-in, listing, reading, editing and deleting. A chat instruction to ignore a folder is no access control.
2. Include local agents, synced folders, desktop search, browser sessions and [Mac file and Full Disk Access permissions](https://support.apple.com/guide/mac-help/change-privacy-security-settings-mchl211c911f/mac). For example, a Drive connector may have no iCloud permission while an agent running on the Mac can still open a synced iCloud file. Check every relevant device and profile.
3. Prefer giving a tool access only to a dedicated working area. If the provider cannot limit it enough, consider a separate account with only approved working copies, or leave it disconnected. Never broaden access to test it. Check what other workflows would break before changing a grant.
4. With separate permission, use only synthetic files in controlled test locations with matching permissions. Have the owner verify an allowed read and an explicit denial through the same tool and identity. Stop if the tool can see more than intended. A failed search or missing result proves nothing. Without reliable permission evidence, leave the boundary unverified. Recheck after changes to tools, sync, sharing or device access.
5. A move requires its own plan. Have the owner copy privately to the restricted destination and verify completeness, permissions, ordinary access and independent recovery before any cleanup. Check existing uploads, copies, retention and backups separately. Never infer that revoking access removed earlier copies. Keep originals on any mismatch. Require separate explicit scope for deletion or trash removal and preserve records subject to retention duties.

## Optional masked review

Get explicit approval for a bounded batch with named locations, categories and exclusions. Stop on unexpected access or exposure. Prefer local read-only checks with masking before any output reaches chat or logs. If that cannot be guaranteed, use owner-reported counts. Skip vaults, keys, recovery kits, third-party folders and cloud-only files. Report only category, alias, count, uncertainty and skipped scope. Never include snippets, paths, links or screenshots. A possible match needs private confirmation. A partial review cannot certify absence.

Keep deletion, sharing changes, uploads and credential replacement outside review batches. For suspected [malware](https://consumer.ftc.gov/articles/malware-how-protect-against-detect-and-remove-it), pause reviews and backup connections. Avoid sensitive sign-ins on the suspect device. Use trusted support before reconnecting a clean backup.
