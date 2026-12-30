# Protect accounts that move money

If money may be moving, a caller wants a code or someone has unexpected access, interrupt intake for [immediate safety guidance](incidents.md). Otherwise finish the full interview before fixes.

## During intake

Ask one question at a time. Start with “Which account would hurt most to lose access to tomorrow?” Suggest starting with the one that receives income or pays housing costs. Accept labels like “daily bank.” Provider names help locate controls but never collect account identifiers, balances, statements or login details.

Ask who owns the account and who receives alerts. Distinguish joint owners, authorized users, custodians and helpers. Ask what depends on this account. Follow the connections to linked banks, cards, mobile wallets, payment apps, payroll, autopay and investments. Ask separately about former employers' plans, pensions, education savings, custodial accounts and health savings. Keep personal and business accounts separate.

For each relevant product, ask which protections the owner remembers setting up, how recently they saw an alert and what payments must continue. Pause on missing answers. Ask for a private status check without opening accounts yourself or making changes. Use [account checks](account-checks.md) for each owner and product, including [unclaimed workplace plans](first-access.md).

### Questions that a successful login leaves open

Ask one question at a time. Use current official guidance for each product. Save changes for an approved owner decision. Where a control is unavailable, record that finding and track the alternative separately.

- **Moving investments.** [FINRA describes fraudulent transfers](https://www.finra.org/sites/default/files/2022-10/Regulatory-Notice-22-21.pdf) initiated at another brokerage. For each brokerage ask “Can you block requests from another firm to transfer my investments through the Automated Customer Account Transfer Service (ACATS)?” Check full and partial coverage separately. Ask when an alert arrives, who can unlock transfers and what happens to pending requests. Check securities separately from cash withdrawals. [Webull’s lock](https://www.webull.com/help/faq/11142-ACATS-Transfer-Lock) covers new outgoing ACATS requests while allowing wires, ACH and trading. Before the owner enables a lock, check planned transfers and how to restore access.
- **Telephone instructions.** Ask “How would a representative verify someone calling as you?” Ask about a separate verbal password, as [Schwab offers](https://www.schwab.com/legal/public-security-tips). Only the owner should set it or say it, privately, on calls they place to a verified number. Record only whether the protection is active. Never use the online password or a one-time code as a verbal password.
- **New destinations.** Ask what extra verification protects adding a recipient or linking an outside bank. Check each separately from sign-in and payment approval. [Bank of America](https://www.bankofamerica.com/security-center/usb-security-key/) supports a USB security key for adding transfer recipients. Check any effect on transfer limits first.
- **Cards in wallets.** Ask the issuer which wallets and devices have a digital copy of each card. Check alerts for new enrollments. If any copy is unfamiliar, use the issuer’s fraud channel immediately and ask about suspension. [Wells Fargo](https://www.wellsfargo.com/help/checking-savings/debit-card-faqs/) describes separate digital card controls. Verify the issuer’s response without recording card numbers.
- **Connected financial apps.** Review access for each app and financial data service listed by the institution. Distinguish access to records from authority to move funds. [Deleting an app may leave access active](https://www.consumerfinance.gov/archive/blog/what-to-consider-when-sharing-your-financial-data/). Before the owner disconnects an obsolete grant, check payment dependencies. Confirm removal with the provider and review any retained data separately.

### Follow the payment from request to receipt

Use these prompts only when relevant, one per turn. Reuse existing answers. Add a separate [extra](records.md) for each distinct check, such as `Bank.payChange`, `Bank.alertFloor` or `Bank.billA`. Use the actual product alias. An unexpected change to payment instructions interrupts intake immediately. Use the [wire or payment destination guidance](incidents.md) before discussing routine controls.

| When | Ask during intake | Owner's private check after approval |
| --- | --- | --- |
| New payee, changed instructions, payroll redirect or upcoming closing | How would you confirm a change to where the money goes? | Pause. Call the intended party using a number established before the request. Ignore caller ID, reply threads and contact details in the message. Confirm the change and destination independently. If unreachable or details disagree, keep the request on hold. Repeat for every change, even below a review threshold. See [CFPB closing safeguards](https://files-prod.consumerfinance.gov/f/documents/cfpb_buying-a-house_mortgage-closing_checklist.pdf#page=3). |
| Helper or unusual payment | Who checks the request before anyone approves it? | Where feasible, have a second authorized person independently review new destinations and requests above a privately agreed threshold. A solo owner can pause and call the institution through a known route. Rehearse with a fictional invoice. Record only whether the household spotted the change and stopped. A drill cannot clear a real request. |
| Account with transaction alerts | Could a small withdrawal go unnoticed? | Compare each [alert threshold](https://www.fdic.gov/consumers/education/documents/manage-my-checking-account.pdf#page=2) with the owner's preferences. Check all-transaction options, exclusions and low-balance warnings before essential debits. Keep amounts private. Verify delivery separately under `Bank.alerts`. Recheck at the next statement and after device changes. |
| Essential bill, subscription or annual renewal | Who notices if this bill goes unpaid? | Distinguish [bank bill pay from a biller’s automatic debit](https://www.consumerfinance.gov/ask-cfpb/how-do-automatic-payments-from-a-bank-account-work-en-2021/). Before the due date check the schedule and funding route. Each cycle compare the expected amount and date with the posted charge and biller credit. Investigate missing, duplicate or changed entries with the provider before retrying. Escalate unfamiliar activity immediately. |

Rank imminent loss or a missed essential payment P1. Set `work.review` to the next agreed check date in YYYY-MM-DD. For recurring bills, check again at expected posting, then advance to the next cycle after reconciliation. Keep exceptions open with their own follow-up dates. Append the result to `history` using [account evidence rules](records.md). An owner report stays reported. Never collect invoices, payment instructions or private limits.

## After intake and approval

Keep each batch within the approved owners, products and actions. Have each owner use the official app or known website privately. For a helper, use the institution's delegation process. Check recovery email, phone and independent recovery before changing sign-in. Prefer unique passwords and the strongest supported sign-in protection the owner can recover, such as passkeys or security keys. Review recent devices, delegates, linked apps and contact details. Stop for unfamiliar activity.

| Product | Review privately | Evidence |
| --- | --- | --- |
| Checking, savings and cards | Review statements, linked accounts, payees, card controls and withdrawal limits. Check available alerts for new devices, profile changes, purchases, cash withdrawals and outgoing money. | Reopen each product's settings. For push alerts, check [device notification permission](https://support.apple.com/en-us/120681) as well as bank enrollment. Check a provider test notification or a previous legitimate event. Record untested delivery separately. |
| Payment app or wallet | Review funding sources, signed-in devices, [future and past payment visibility](https://help.venmo.com/cs/articles/changing-payment-privacy-hiding-past-payments-vhel191), friends list visibility, app lock and recipient confirmation. Verify changed payment instructions through a known channel. | The owner recognizes devices and destinations and can locate the reporting route. |
| Brokerage | Review trade confirmations, withdrawals, external accounts, standing instructions, authorized traders and transfer alerts. Ask which transfers a lock blocks or exempts. | The owner reconciles recent activity and checks restrictions, exceptions and how to regain access. |
| Retirement or benefit plan | Review contact details, contributions, loans, distributions and destinations where applicable. Include old plans. | The owner can reach the administrator without an old work email and recognizes recent activity. Review beneficiaries under [continuity](continuity.md). |

Check current provider instructions against [FDIC alert guidance](https://www.fdic.gov/consumers/consumer/news/june2020.pdf), [SEC investment account guidance](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/updated-2) and [Department of Labor retirement guidance](https://www.dol.gov/sites/dolgov/files/EBSA/key-topics/retirement-benefits/cybersecurity/online-security-tips.pdf). If a control is missing, ask support about alternatives and agree on a statement review routine.

Before a lock or card replacement, check which bills, deposits or withdrawals could be affected. An active fraud report takes priority. After replacement, reconcile recurring payments against statements, including annual renewals, and check the next expected bill. Email receipts alone can miss payments.

Never transfer funds, trade, add payees, approve login prompts or change payment instructions. Never trigger a lockout as a test. The owner makes financial decisions privately. Keep payment details out of the record.

## Family scam rehearsal

For `home.callback` ask “A familiar voice says a relative is in trouble and needs money in secret. How would you verify that?” After approval, let each willing participant practice ending contact and reaching that person through a known number, or a second trusted person if unreachable. Include a child or caregiver where appropriate. [Voices can be cloned](https://consumer.ftc.gov/consumer-alerts/2023/03/scammers-use-ai-enhance-their-family-emergency-schemes). For a [bank or agency impersonator](https://consumer.ftc.gov/consumer-alerts/2026/01/how-handle-unexpected-calls-claim-your-money-risk), practice refusing codes, remote access and transfers to “safety.” Have the participant identify an independent contact route without dialing. Revisit after a contact change or failed drill.

## Optional monitoring and recovery help

For repeated targeting, a breach offer or an existing monitoring service, ask “Who would act on a warning while you're unavailable?” After approval, compare existing benefits and [free credit checks](credit.md) with any proposed service. [Credit monitoring misses withdrawals and tax refund fraud](https://consumer.ftc.gov/articles/what-know-about-identity-theft). Keep bank alerts and tax checks separate.

If the owner wants specialist support, check coverage per person, response hours, recovery help, data access, retention, cost and cancellation terms. Verify a known support route and any harmless test alert separately. Revisit before renewal or expiry. Leave enrollment to the owner. Never promise continuous monitoring.

## Tax filing

During intake, ask about federal and state filing, dependents, existing protections and any unexplained rejection or notice. For suspected misuse, use [incident guidance](incidents.md). In an approved batch, verify tax portal recovery, the preparer's contact route and how to check a refund destination privately.

If another person prepares or coordinates filings, ask “How would you confirm a request for tax records?” For `A.taxHandoff`, have the taxpayer confirm the preparer's secure portal and intended recipient through a previously verified channel before each exchange. Keep household, business and estate records separate. Track only the responsible role, outstanding step and next check before the verified deadline for each jurisdiction. Confirm receipt separately from filing acceptance. For an unavailable taxpayer or preparer, use [continuity](continuity.md). Leave document exchange, signatures, filings and tax decisions to the taxpayer and authorized professionals.

Ask the taxpayer to check [IRS authorization requests](https://www.irs.gov/payments/online-account-for-individuals) privately, including requests from lenders. Reconcile existing and pending [powers of attorney and tax information authorizations](https://www.irs.gov/businesses/small-businesses-self-employed/power-of-attorney-and-other-authorizations) against their own records. Check the representative, scope and tax periods. An empty request list cannot establish that all prior grants ended. Resolve unfamiliar requests directly with the IRS before signing anything. Leave approval, signatures and revocation to the taxpayer.

Review the [IRS Identity Protection PIN](https://www.irs.gov/identity-theft-fraud-scams/get-an-identity-protection-pin) for each eligible person. Parents or legal guardians can request one for eligible dependents. For anyone under 18, follow current alternative enrollment instructions. Each PIN lasts one calendar year. Check how to retrieve the current one before filing and whether enrollment continues. Record only retrieval readiness. Check each state's revenue authority separately. A credit freeze does not complete this check.
