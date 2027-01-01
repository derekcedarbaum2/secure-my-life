# Phones, tablets and computers

During intake, ask one question at a time. **“Which device would be hardest to lose tonight, and what would you lose access to?”** If that phone holds both email and the only sign-in prompt, prioritize an independent way back in. Keep the working session open. Finish the full intake before fixes.

For each device, use an alias, platform and ownership type. Ask who can unlock it, who manages it and whether a change could put anyone at risk. If monitoring is possible, follow the [safety guidance](incidents.md) first. Let each adult review their own profile. Refer managed settings and administrator changes to the responsible administrator.

## Follow the platform in use

Check automatic screen lock, sensitive notifications on the locked screen, enrolled unlock methods, [updates](patching.md) and last successful backup. Test lock and unlock privately. Keep recovery keys, locations and account screens private.

| Device | Check with the owner |
| --- | --- |
| iPhone or iPad | Verify Find My from another trusted device if safe. On supported **iPhones**, review [Stolen Device Protection](https://support.apple.com/en-us/120340) and explain possible biometric requirements and delays. Check [what iCloud backs up](https://support.apple.com/en-us/108770) separately from synced photos and messages. |
| Android phone or tablet | Verify the correct owner profile in [Find Hub](https://support.google.com/android/answer/3265955?hl=en) and a sign-in route independent of the phone. Review [theft locks and Identity Check](https://support.google.com/android/answer/15146908?hl=en) where offered. Check [critical app backup coverage](https://support.google.com/android/answer/2819582?hl=en) individually. |
| Windows | Check Device Encryption or BitLocker for each data drive. Confirm the owner can privately locate the [matching recovery key](https://support.microsoft.com/en-us/windows/security/encryption/find-your-bitlocker-recovery-key) from elsewhere. Check Windows Security for unresolved alerts. |
| Mac | Check [FileVault](https://support.apple.com/guide/mac-help/protect-data-on-your-mac-with-filevault-mh11785/mac) even on hardware with built-in encryption. Verify the recovery route and access to the separate [encrypted Time Machine backup password](https://support.apple.com/guide/mac-help/about-the-time-machine-backup-password-mh35720/mac). |
| Linux | Identify distribution and release. Use its disk utility to check which system, home and external volumes are encrypted and how the owner can unlock them. [Ubuntu example](https://documentation.ubuntu.com/security/security-features/storage/encryption-full-disk/). Treat any disk conversion as a separate migration. |

## Exposure beyond updates

- **Computers.** Check the active firewall, administrator access, file sharing and [remote screen access](https://support.apple.com/en-us/guide/mac-help/mh11848/mac). Identify who still needs each exception. Review [malware protection](https://support.microsoft.com/en-us/windows/security/threat-malware-protection/virus-and-threat-protection-in-the-windows-security-app), current updates, real-time coverage and exclusions where supported. Route unexplained warnings to [incident guidance](incidents.md).
- **Travel.** Review [automatic Wi-Fi connections](https://support.apple.com/en-us/102480), nearby sharing visibility and lock-screen codes before departure.
- **Retired devices.** Which old devices still receive codes or have access? Before a handoff, verify backup and replacement access. Follow the manufacturer's [unpairing](https://support.apple.com/en-us/102620) and [erase steps](https://consumer.ftc.gov/articles/how-remove-your-personal-information-you-get-rid-your-phone) with separate owner approval. If lost or stolen, use the incident route instead.

## Check the firewall without breaking everyday tasks

Ask which devices need to connect to this computer. Test the owner's usual tasks before changing settings. Record the original switches and required app exceptions privately. If a restricted tool disagrees with the host, verify the settings on the computer itself. Resolve discrepancies before making changes.

### Personal computers

- **Mac.** Open System Settings → Network → [Firewall](https://support.apple.com/en-gb/guide/mac-help/-mh11783/mac) → Options. Recommend enabling the firewall and stealth mode. Keep automatic access for built-in software when Apple sharing features matter. Recommend disabling automatic access for downloaded signed apps when the owner can review prompts. Explain that new apps may prompt for permission. Review existing exceptions separately.
- **Block all incoming connections** prevents most other devices from starting connections to apps on the Mac. Ordinary browsing usually continues. Leave this option off when the owner needs AirDrop or other incoming services. Explain the tradeoff before enabling it.
- **Sharing.** Review Remote Login, Screen Sharing, File Sharing, Remote Management and AirPlay Receiver. Disable only unused services with permission. An allowed firewall entry alone does not prove a service is running.
- **Windows.** Check Domain, Private and Public in [Windows Security](https://support.microsoft.com/en-us/windows/security/windows-security/firewall-and-network-protection-in-the-windows-security-app). Use Public on untrusted networks. Review Remote Desktop and inbound exceptions. Leave managed computers to IT.
- **Development.** For local previews, prefer the loopback address `127.0.0.1` or `::1`. Check the actual listening address. A rule for Python or Node can affect multiple projects. Ask about testing from phones before restricting access.

### Verify the result

Change one approved setting at a time. Read it back and repeat the baseline tests. Try a harmless AirDrop transfer with a trusted device and a normal development task, such as a Codex preview. If a task fails, isolate the change before adjusting permissions. Avoid broad exceptions.

For [printers](home-network.md), check the queue, resolve the saved printer name and query the printer directly. Retry delayed discovery before blaming the firewall. Check paper and toner separately. Use IPP Validate-Job where supported to test job acceptance without printing. Only report physical output as verified after someone checks a printed page. Record any untested workflows.

## Shared devices and apps

Ask **“Which apps or browser profiles can see private messages, money or work?”** Check separate OS sign-ins where available. Browser profiles alone offer little protection from another person using the same unlocked login.

Check [phishing and download protection](https://support.google.com/chrome/answer/9890866) for each browser in use. Review installed apps, [permissions](https://support.google.com/android/answer/9431959?hl=en), browser site grants and [extensions](https://support.google.com/chrome/answer/2664769?hl=en) per profile. Prioritize all-site access, accessibility, screen recording, remote control, microphone, photos and precise location. Identify the publisher and current need.

After intake, group agreed low-risk changes into an approved batch. Reduce one grant or disable one extension at a time, then test its normal task. Stop on failure. Restore only a known necessary permission within the agreed rollback plan. Investigate unfamiliar controls before changing them.

Test a harmless backup sample in a separate location. Record exactly what opened and what remains untested. Never trigger a wipe, lockout or remote alarm as a drill.

## Who sees a warning?

During intake ask “If this device flagged a problem, who would notice?” Ask separately how that person could reach trusted support if the affected device were unavailable. Include a backup contact role only with permission. Use distinct [extra checks](records.md) such as `Phone.warningRoute` for gaps. Refer managed devices to their administrator and suspicious activity to [incident guidance](incidents.md).

After approval, check the actual protection status, pending warnings and notification delivery for each private device. Examples include Windows Security history, Mac security updates, [Play Protect](https://support.google.com/googleplay/answer/2812853?hl=en) on supported Android devices, Apple Account sign-in notices on trusted devices, and the distribution's supported update channel on Linux. For a router or camera check who receives vendor alerts and what happens when support ends. Distinguish account notices from detection on a device. Use a provider's harmless built-in notification test if available, never a malicious sample or staged compromise. If only settings can be checked, record delivery as untested. Set a review date and revisit after changes to devices, helpers or coverage. The assistant cannot watch between sessions.
