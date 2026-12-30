# Routine software and firmware updates

Ask **“Which device or app handles your most important sign-ins, and when can it safely restart?”** Prioritize it unless an urgent vendor notice or the owner's priorities point elsewhere. For managed equipment, prepare the product, observed version and pending update for the administrator. Respect staged deployment and compatibility holds.

## Check whether updates still reach this installation

Use the built-in updater and current official documentation for the exact model, edition, release and installation source. Skip unsolicited pop-ups, third-party driver tools and preview channels. An empty update queue can also mean support ended. Some update screens automatically start an installation. Check those only after intake and approval.

| Platform | Compare the installed version with |
| --- | --- |
| Apple | Software Update and [Apple security releases](https://support.apple.com/en-us/100100) for compatible models. Check App Store and independently installed apps separately. |
| Android | [OS version, security patch date and Google Play system update](https://support.google.com/android/answer/7680439?hl=en) where available. Check the manufacturer's support window and app stores separately. |
| Windows | Settings → System → About, the exact edition's lifecycle such as [Windows 11 Home and Pro](https://learn.microsoft.com/en-us/lifecycle/products/windows-11-home-and-pro) and [Windows Update](https://support.microsoft.com/en-us/windows/deployment/updates-lifecycle/install-windows-updates) history. Verify any extended coverage. Check Store apps separately. |
| Linux | Distribution release, enabled security repositories, full package revision and the distribution's advisory. A vendor may [backport a fix](https://ubuntu.com/blog/stability-backports-and-hidden-risks-of-the-bleeding-edge) while retaining an older upstream version. Compare with the fixed revision for that release, such as [Ubuntu notices](https://ubuntu.com/security/notices). Check Flatpak, Snap or other sources if used. |
| Chromebook | About ChromeOS and the model's [last scheduled update](https://support.google.com/chromebook/answer/9367166?hl=en). |
| Browsers and apps | About screen or the store or package manager that installed it. Check every browser in use. [Chrome example](https://support.google.com/chrome/answer/95414?hl=en). |
| Router, TV and IoT | Manufacturer or provider's update screen for the exact hardware revision and region. Check device firmware and companion app independently. |

## Finish and verify

1. After intake, agree on a bounded batch of routine updates, including named targets, timing, allowed restarts and stop conditions. Separate major upgrades, firmware and disruptive changes for individual approval.
2. Save work. Confirm power, space, backup and independent sign-in or disk recovery access. Identify what may stop working and the vendor's recovery route. Explain if rollback is unavailable.
3. Use the stable supported channel. Keep a working backup device available. Allow firmware updates to finish uninterrupted. Relaunch the app or complete the required restart.
4. Reopen the version screen. Compare the **running** build or patch level with the expected release, recheck for pending updates and test one normal task. For a kernel update, check the running kernel after reboot. A download or installer receipt alone leaves the check open.
5. Record alias, source, before and after versions, date, test result and remaining blocker. If a rollout is pending, set a recheck. If support ended, plan a supported upgrade or replacement and move sensitive work to a supported device.

For personal development projects, ask which package managers, runtimes, editor extensions and plugins are in use. Review [dependency changes](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review) against the affected project's manifest, lockfile and official advisories. Preserve a rollback point. After an approved update, verify the installed revision and a normal build or test. Keep employer projects with IT.

If an update fails, stop the batch. Preserve the last working access path and use vendor-supported recovery. Avoid repeated forced restarts, unverified downgrades and resets.
