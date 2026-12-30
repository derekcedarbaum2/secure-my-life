# Sign-in and recovery

For a lost phone, unexpected loss of service, suspicious login or unsafe household, give [immediate guidance](incidents.md) first. Otherwise finish all intake before planning or changing anything. Ask one question at a time. Use aliases and clarify uncertain answers before planning. The owner handles secrets, codes, QR images and recovery material privately.

## Find the dependency

Ask **“If your phone disappeared tonight, how would you open the inbox that resets your other accounts?”** Follow the answer to the password manager, second factor, carrier and any custom domain. Look for loops. For example, a vault needs an emailed code and the inbox password lives only in the vault. Ask who else has access and which services use this login.

| If present | What the owner can check privately |
| --- | --- |
| Primary email | [Security activity](https://support.google.com/accounts/answer/6294825), recovery destinations, devices, active sessions, forwarding, filters that hide alerts, delegates, app passwords and connected apps. Check grants separately from sessions. Identify mail clients using [POP](https://support.google.com/mail/answer/7104828?hl=en) before changing access. Verify normal delivery afterward. |
| Custom email domain | Registrar login, independent recovery address outside the domain, renewal date, working payment method and [transfer lock](https://www.icann.org/resources/pages/locked-2013-05-03-en). Verify where renewal notices arrive. Leave DNS unchanged. |
| Mobile service | Which lines have [SIM change protection and port-out locks](https://www.verizon.com/support/knowledge-base-309294/)? Check carrier account PIN and authorized users. Confirm how to replace a phone before enabling a lock. A device SIM PIN serves a different purpose. |
| Messaging and social | Check [linked computers and tablets](https://support.signal.org/hc/en-us/articles/360007320551-Linked-Devices/), login history, cross-account sign-in, connected games, audience and live location. Check re-registration protection separately from message backup recovery. A [Signal PIN](https://support.signal.org/hc/en-us/articles/360007059792-Signal-PIN) can protect registration but cannot restore chat history. Confirm a separate login works before disconnecting a social sign-in. |
| Children and caregivers | Verify guardianship or permission and platform age requirements. Check [parent permissions](https://support.google.com/families/answer/7295768?hl=en), purchase approvals and who gets alerts. Use the narrowest authorized role. Review temporary access when care ends. |

**Could you still read old messages after a password reset?** Check [encrypted data recovery](https://proton.me/support/recovery-file) separately from account recovery. Ask how the owner could restore their authenticator if both primary devices were lost. Keep encrypted exports and their unlock method independent. Record an untested restore as unverified. Never reset a live account to test this.

## Choose and test after intake

- **Password manager.** Keep a [reputable manager](https://consumer.ftc.gov/articles/creating-strong-passwords-and-other-ways-protect-your-accounts) that covers every needed device and browser. Compare built-in and cross-platform options on recovery, cost, autofill, passkeys and separate private and shared vaults. Give each adult a separate login.
- **Migration.** Prefer supported direct transfer. If a [plaintext export](https://support.1password.com/export/) is necessary, the owner alone handles it in private encrypted storage outside sync and backups. Never read, upload or commit it. Verify counts and sample logins, attachments, passkeys and authenticator entries individually. Keep the old vault intact. Privately remove temporary exports after import. On failure, revert autofill to the old vault and reconcile missing entries before retrying.
- **Stronger sign-in.** Prefer [passkeys](https://support.google.com/accounts/answer/13548313?hl=en) on personal devices or [hardware security keys](https://support.google.com/accounts/answer/6103523?hl=en) where supported. Check whether credentials sync or stay on one device. Keep a spare key or provider-approved recovery option separately. Otherwise prefer an authenticator app, retaining [text verification](https://consumer.ftc.gov/articles/use-two-factor-authentication-protect-your-accounts) if it is the only option.

Limit each approved routine batch to the named accounts and checks. Pause for the owner at sign-in prompts and stop on unexpected risk. Keep one trusted session open. Test a new private sign-in on another trusted device without relying on the original phone. Stop on failure and preserve the working method. Record only the outcome. Keep sign-in changes, revocations and migrations outside routine batches. After owner-approved changes, recheck access and confirm an ordinary alert reaches the right person.
