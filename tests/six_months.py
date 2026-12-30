"""Replay six fictional months using a reviewed release ZIP and a new absolute output path.

Run with Python 3.9+ and assertions enabled. No live services, accounts or device changes.
Each command starts a fresh interpreter. Only a checkpoint survives between visits.
"""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile


START = "2026-01-05"
END = "2026-07-05"
CHILD_FILES = ("Child.equifax", "Child.experian", "Child.transunion")
WHEN_CHANGED = "When circumstances change"
UNCHECKED = ("not-checked", "none")
INCONCLUSIVE = ("checked", "inconclusive")
OBSERVED = ("checked", "obtained")


def inventory(case):
    """Synthetic answers written independently of the packaged question catalog."""
    subjects = {
        "Parent": ("adult", "Parent", "self"),
        "Child": ("child", "Child under sixteen", "guardian"),
        "Mail": ("email", "Primary inbox", "self"),
        "School": ("service", "Guardian portal", "authorized"),
        "Phone": ("mobile", "Personal phone", "self"),
        "Laptop": ("computer", "Personal laptop", "self"),
        "Router": ("network", "Home gateway", "self"),
        "OldPlan": ("investment", "Former workplace brokerage account eligible for ACATS", "self"),
        "Bank": ("bank", "Checking account", "self"),
        "Policy": ("insurance", "Renters policy", "self"),
        "Rental": ("property", "Rented apartment", "self"),
    }
    case["date"] = START
    for key, (kind, label, access) in subjects.items():
        scope = "limited" if access == "plan-only" else "confirmed"
        case["subjects"][key] = dict(kind=kind, label=label, state="OR", owner="Parent", access=access,
                                     authority=scope, consent=scope)
    counts = Counter(item["kind"] for item in case["subjects"].values())
    case["totals"] = {kind: counts[kind] for kind in case["totals"]}
    case["extra"] = {
        "Parent.siteA": ["Did directory A suppress the listing?", "P3", "Check the original listing."],
        "Parent.siteB": ["Did directory B suppress the listing?", "P3", "Check the original listing."],
        "Parent.vaultFit": ["Which manager features fit this household?", "P2", "Compare manager support and cost."],
        "Parent.factorFit": ["What must work outside the vault?", "P2", "Compare independent factors."],
        "Parent.phoneLoss": ["Has the vault been opened without the phone?", "P1", "Check independent recovery."],
        "Bank.alertFloor": ["Do small withdrawals trigger a warning?", "P2", "Check the alert threshold."],
        "Rental.guestInviteA": ["Does the former helper have a pending invitation?", "P2", "Review pending access."],
        "Phone.warningRoute": ["Who sees security warnings?", "P2", "Check who can respond."],
    }
    reported = {
        "home.retired": "No spare devices or obsolete backup jobs. Old phone was unlinked at trade-in.",
        "Parent.publicPortals": "State tax and motor vehicle access recognized. No other eligible state or federal portals.",
        "Parent.medicalAccess": "Parent recognizes health plan claims and provider access. No unexpected proxies.",
        "Parent.mailWatch": "Only parent receives mail. Chose paper notices with no digital previews.",
        "Parent.taxPin": "Parent privately retrieved the current year filing PIN.",
        "Child.medicalAccess": "Guardian reviewed the child proxy and the expected benefit statements.",
        "Child.taxPin": "Guardian checked the current dependent filing protection privately.",
        "Laptop.defenses": "Built-in protections enabled. Remote administration off and no exceptions.",
        "OldPlan.investing": "Parent reviewed beneficiaries and trading limits by phone. Both ACATS routes apply.",
        "OldPlan.signIn": "Only parent entitled. Confirmed the administrator recovery route on paper.",
        "Parent.workPlans": "One former employer stock plan with vested shares in a personal brokerage account.",
        "Bank.enrollment": "Parent controls the sole online banking profile. No other authorized owners.",
        "home.goals": "Protect school pickup, family photos and rent payments. Weekend downtime is fine.",
        "home.scope": "One Oregon parent acting for self and as guardian for one child. No other adults.",
        "home.access": "A spare sign-in factor and a paper contact list are available away from the phone.",
        "home.callback": "Parent and child call back on a familiar number before trusting an urgent request.",
        "home.backup": "Photo archive has two independent copies. A sample opened from the offline copy.",
        "home.exposure": "No shared drives or public albums. Photo permissions limited to selected images.",
        "home.dependents": "An approved relative can collect the child and provide overnight care. Will names a guardian.",
        "home.insurance": "Health, disability and life cover through work. Renters policy includes liability. No car.",
        "Parent.email": "Parent recovered the primary inbox with a spare key while the phone was offline.",
        "Parent.vault": "Unique logins and breach alerts in a private vault. Backup factor kept separately.",
        "Parent.vaultFit": "Current free manager works across both devices. No sharing or accessibility needs.",
        "Parent.factorFit": "Separate app for codes and spare key for the vault. Bank requires its own app.",
        "Bank.alertFloor": "All withdrawals selected. Delivery is a separate test.",
        "Rental.guestInviteA": "Parent recalls removing an old invitation after key return.",
        "Phone.warningRoute": "Parent receives warnings and can reach support from the laptop.",
        "Parent.carrier": "Parent manages the only line and reports SIM change and transfer protection.",
        "Parent.experian": "Parent recalls an active security freeze and no recent lift.",
        "Parent.transunion": "Parent recalls an active security freeze and no recent lift.",
        "Parent.reports": "No unexpected accounts, disputes, planned applications or specialty screening.",
        "Parent.tax": "Parent can recover the tax portal and retrieve the annual identity protection PIN privately.",
        "Parent.privacy": "Two public directory matches tracked separately. No other listings or unwanted offers.",
        "Parent.apps": "Messaging sessions limited to personal devices. No public location or shared purchases.",
        "Parent.estate": "Will and digital instructions kept together. Named representative knows how to locate them.",
        "Child.reports": "Guardian reports no unusual mail, suspected misuse or upcoming applications.",
        "Child.tax": "Guardian handles dependent filing. No separate tax account or unexpected notices.",
        "Child.privacy": "Guardian reports no public listing, school directory entry or unwanted offers.",
        "Child.apps": "Guardian portal only. No separate social accounts, location sharing or purchases.",
        "Child.school": "School has current pickup permissions. Guardian disabled directory and photo publication.",
        "Mail.mailbox": "Spare sign-in key, recognized sessions and filters. No forwarding, delegates or app passwords.",
        "School.control": "Parent uses a private guardian login with inbox recovery. School controls account access.",
        "Phone.lock": "Parent alone unlocks the encrypted phone. Automatic lock and theft protection enabled.",
        "Phone.software": "Store apps only. Parent removed unused grants and found no remote access tools.",
        "Phone.restore": "Parent recovered contacts and a sample photo on a replacement phone from protected backup.",
        "Laptop.lock": "Parent uses a separate login and disk encryption. Recovery material kept off the laptop.",
        "Laptop.software": "One browser profile, standard store apps and no remote helpers or extensions.",
        "Router.router": "Single supported gateway with automatic updates, guest isolation and remote admin off.",
        "Bank.signIn": "Sole owner uses two factors and a separate recovery route. No delegated access.",
        "Bank.banking": "Card and payee controls enabled. No paper checks. Rent autopay must keep clearing.",
        "Policy.coverage": "Parent reviewed household contents, exclusions, payment and claim route at renewal.",
        "Rental.records": "Oregon tenant receives paper notices and pays through the bank. No move planned.",
    }
    # A single private screen can answer several questions. Each result stays independently revisitable.
    account_reports = {
        "Parent.loginGov": "Parent recognizes an existing Login.gov account used for a federal service.",
        "Parent.loginGovEmails": "Only the parent's current address is registered.",
        "Parent.loginGovFactors": "Parent recognizes both enrolled sign-in methods.",
        "Parent.loginGovRecovery": "The backup method works without the primary phone.",
        "Parent.loginGovHistory": "Parent recognizes the recent sign-ins.",
        "Parent.loginGovAgencies": "Only an expected federal service was connected at intake.",
        "Parent.idMe": "Parent already uses a single verified ID.me wallet.",
        "Parent.idMeFactors": "Only the parent's passkey and backup key appear.",
        "Parent.idMeRecovery": "Parent has tested the backup key on a second device.",
        "Parent.idMeHistory": "Wallet activity matches the parent's visits.",
        "Parent.idMeSharing": "Only the expected tax agency has permission.",
        "Parent.irsAccess": "Parent reached the personal IRS dashboard privately.",
        "Parent.irsAuthority": "The parent recognizes the current tax preparer's limited authorization.",
        "Parent.irsRequests": "The pending authorization list is empty.",
        "Parent.ssaOnline": "Parent reviewed blocking electronic access and wants to keep online access available.",
        "Mail.enrollment": "Parent controls the primary mailbox.",
        "Mail.authentication": "Sign-in requires a hardware key.",
        "Mail.recovery": "The spare key worked while the phone was off.",
        "Mail.permissions": "No delegates or third-party access grants.",
        "Mail.alerts": "Last device notification reached an independent inbox.",
        "Mail.recheck": "Review the mailbox after a device change and at summer check-in.",
        "School.enrollment": "Parent reached the child's guardian portal under the parent's own login.",
        "School.authentication": "Parent uses a unique password and authenticator.",
        "School.recovery": "Parent can recover through the primary inbox.",
        "School.telephone": "School requires an in-person check for a guardian change.",
        "School.permissions": "Only expected guardians can see the child's record.",
        "School.alerts": "Parent received the last profile-change notice.",
        "School.recheck": "Parent will repeat the review before the next term.",
        "Policy.enrollment": "Parent can reach the renters policy in the insurer's portal.",
        "Policy.authentication": "Insurer requires a second factor at sign-in.",
        "Policy.recovery": "Recovery goes to the parent's protected inbox.",
        "Policy.telephone": "Insurer calls the number on file before account changes.",
        "Policy.permissions": "Only the parent has policy access.",
        "Policy.movement": "Insurer verifies claim payment changes by independent callback.",
        "Policy.alerts": "Parent received the last renewal notice and recognizes the destination.",
        "Policy.recheck": "Repeat the policy review at renewal.",
        "Bank.authentication": "Bank profile protected by a passkey.",
        "Bank.recovery": "In-person recovery is available after phone loss.",
        "Bank.telephone": "Parent already has a distinct telephone password at the bank.",
        "Bank.permissions": "Only the parent can act on the checking account.",
        "Bank.movement": "Parent reviewed withdrawal limits and the standing rent exception.",
        "Bank.payees": "Bank requires the enrolled key when adding a new transfer recipient.",
        "Bank.linkedBanks": "No linked banks. Owner reports the bank requires a key for new links.",
        "Bank.walletCards": "The only wallet enrollment matches the parent's current device.",
        "Bank.dataSharing": "Parent recognizes the sole read-only budgeting connection.",
        "Bank.recheck": "Repeat the bank review after any phone replacement and at summer check-in.",
        "OldPlan.telephone": "Broker requires a separate verbal password for telephone instructions.",
        "OldPlan.permissions": "Administrator reports no authorized traders or other delegates.",
        "OldPlan.movement": "Broker confirmed a cash wire restriction. Securities transfers checked separately.",
        "OldPlan.alerts": "Parent received the previous profile-change notice.",
        "OldPlan.recheck": "Parent chose a summer review and an earlier review after a provider change.",
        "OldPlan.linkedBanks": "Broker confirmed no external links and a callback for new links.",
        "OldPlan.dataSharing": "Broker confirmed no active data connections.",
    }
    reported.update(account_reports)
    # These are the entries the owner actually checked. Even a concrete result
    # described by the owner remains a report until independently verified.
    checked = {
        "Parent.medicalAccess", "Parent.taxPin", "Child.medicalAccess", "Child.taxPin",
        "OldPlan.investing", "OldPlan.signIn", "home.backup", "Parent.email", "Phone.restore",
        "Policy.coverage", "Phone.software", "Parent.loginGovEmails", "Parent.loginGovFactors",
        "Parent.loginGovHistory", "Parent.loginGovAgencies", "Parent.idMeFactors",
        "Parent.idMeRecovery", "Parent.idMeHistory", "Parent.idMeSharing", "Parent.irsAccess",
        "Parent.irsAuthority", "Parent.irsRequests", "Mail.recovery", "Mail.alerts",
        "School.enrollment", "School.alerts", "Policy.alerts", "Bank.movement",
        "Bank.linkedBanks", "Bank.walletCards", "Bank.dataSharing", "OldPlan.permissions",
        "OldPlan.movement", "OldPlan.alerts", "OldPlan.linkedBanks", "OldPlan.dataSharing",
    }
    assert checked <= reported.keys()
    case["answers"] = {key: ["reported", answer, *(OBSERVED if key in checked else UNCHECKED)]
                       for key, answer in reported.items()}
    for key in account_reports:
        case["work"][key] = dict(review="2026-08-03")
    exclusions = {
        "Parent.ssaDeposit": "No benefits or direct deposit instructions. Revisit before claiming.",
        "Mail.telephone": "The mailbox provider has no telephone account service.",
        "Mail.movement": "This inbox cannot move funds.",
        "School.movement": "The school portal has no payment facility.",
        "OldPlan.payees": "The brokerage account has no bill-pay or third-party recipient feature.",
        "OldPlan.walletCards": "No debit or credit card is attached to this brokerage account.",
        "Parent.employmentId": "No near-term job change. Parent does not use an employment lock.",
        "Child.email": "No child mailbox or independent sign-in.",
        "Child.vault": "No child-managed logins or credentials.",
        "Child.carrier": "The child has no mobile line.",
    }
    case["answers"].update({key: ["na", reason, "na", "na"] for key, reason in exclusions.items()})
    case["answers"]["Parent.equifax"] = [
        "unverified", "Parent found an old letter but could not establish current status.", *INCONCLUSIVE]
    case["work"]["Parent.equifax"] = dict(review="2026-01-19", action="Check the parent's current freeze status.",
                                         proof="Equifax shows the parent's freeze is active.", effort="10 min")
    # Review dates here and below are household reminders, never statutory deadlines.
    gaps = {
        "Parent.ssa": ("Parent has a sign-in provider but never accessed Social Security.", "2026-01-19",
                       "Parent checks personal access privately through SSA.", "Check personal dashboard access."),
        "OldPlan.enrollment": ("A paper-only former workplace brokerage has no known online access.", "2026-02-02",
                             "Ask the plan administrator about registration.", "Owner controls the plan login."),
        "OldPlan.authentication": ("No sign-in factor enrolled yet.", "2026-03-04",
                                   "Check strong sign-in after private registration.", "Expected factors active."),
        "OldPlan.recovery": ("No independent backup tested for online access.", "2026-03-04",
                             "Check recovery while preserving the active session.", "Independent method works."),
        "OldPlan.acatsFull": ("Outbound full transfers are permitted without a lock.", "2026-03-04",
                              "Ask about restricting full transfers.", "Broker confirms full transfer lock."),
        "OldPlan.acatsPartial": ("Partial outbound transfers are also unlocked.", "2026-03-04",
                                 "Ask separately about partial transfers.", "Broker confirms partial transfer lock."),
        "OldPlan.acatsNotice": ("Alerts cover completed transfers only.", "2026-03-04",
                                "Ask about an incoming request alert.", "Broker confirms notice at request time."),
        "Laptop.restore": ("Files backed up nightly but no restore test.", "2026-01-19",
                           "Recover a harmless sample to a separate folder.", "Recovered sample opens."),
        "Laptop.patch": ("Supported laptop has a pending system upgrade.", "2026-02-18",
                         "Check upgrade readiness after recovery works.", "New build running and ordinary apps work."),
        "Phone.patch": ("Supported phone has a pending store update.", "2026-01-19",
                        "Review the pending app update.", "Updated app opens on the supported phone."),
        "OldPlan.transfers": ("Destinations still need review after reaching the account.", "2026-02-18",
                              "Reconcile standing instructions privately.", "Only recognized destinations."),
        "Bank.transfers": ("The new rent schedule has not been reconciled.", "2026-02-02",
                           "Compare scheduled transfers to rent instructions.", "Only expected rent is scheduled."),
        "Bank.alerts": ("Alert delivery has never been tested.", "2026-02-02",
                        "Use a test alert without moving money.", "Expected notification arrives."),
        "Parent.incapacity": ("Health directive in place. No backup authority for bills.", "2026-05-06",
                              "Discuss financial authority with counsel.", "Separate financial authority confirmed."),
    }
    for key in CHILD_FILES:
        gaps[key] = ("Guardian has never requested a freeze here.", "2026-01-19",
                     "Prepare one child freeze packet for this bureau.", "Bureau confirms this child's freeze.")
    case["work"]["Parent.vaultFit"] = dict(review="On a device change", action="Comparison · Keep the existing free manager for both devices. A paid family plan adds sharing the parent does not need.")
    case["work"]["Parent.factorFit"] = dict(review="On a device change", action="Comparison · Keep the separate app and spare key. Bundling codes in the vault would lose separation. Bank requires its own app.")
    gaps["Parent.phoneLoss"] = ("Never tried to open the vault without the phone.", "2026-01-19",
                                "Keep current access and try the spare key privately.",
                                "Vault opens independently on a trusted laptop.")
    for key in ("Parent.siteA", "Parent.siteB"):
        gaps[key] = ("Parent found a public listing here.", "2026-04-22",
                     "Review this directory's suppression option.", "Original listing no longer visible.")
    observed_gaps = {"Laptop.patch", "Phone.patch", "OldPlan.acatsFull", "OldPlan.acatsPartial",
                     "OldPlan.acatsNotice", "Parent.siteA", "Parent.siteB"}
    for key, (answer, review, action, proof) in gaps.items():
        case["answers"][key] = ["gap", answer, *(OBSERVED if key in observed_gaps else UNCHECKED)]
        case["work"][key] = dict(review=review, action=action, proof=proof, effort="15 min")
    case["work"]["Parent.incapacity"]["effort"] = "One consultation"
    case["work"]["Laptop.patch"]["effort"] = "One hour"
    for topic in ("transfers", "authentication", "recovery", "acatsFull", "acatsPartial", "acatsNotice"):
        case["work"]["OldPlan." + topic]["requires"] = "OldPlan.enrollment"
    case["work"]["Laptop.patch"]["requires"] = "Laptop.restore"


@dataclass(frozen=True)
class Visit:
    date: str
    circumstance: str
    outcome: str
    # Each event gives the ID, state, source, note and next review.
    events: tuple
    # Expected queue and optional timing after this visit.
    checks: dict


def freeze(key):
    return key, "verified", "provider", "Freeze active for " + key, WHEN_CHANGED


def protection(key, source="provider", review="2026-08-18"):
    return key, "verified", source, "Protection confirmed for " + key, review


VISITS = (
    Visit(START, "Recovery, tool preferences and partial portfolio transfer questions were skipped.",
          "Planning waited for every answer and confirmation. Brokerage controls depend on access.",
          (), {"Laptop.patch": ("Blocked",), "Parent.equifax": ("Follow up",),
               "Parent.vaultFit": ("Reported",), "Parent.factorFit": ("Reported",), "Parent.phoneLoss": ("Ready",),
               "OldPlan.acatsFull": ("Blocked",), "OldPlan.acatsPartial": ("Blocked",),
               "Parent.loginGov": ("Reported",), "Parent.ssa": ("Ready",)}),
    Visit("2026-01-19", "The parent mailed one packet to each bureau. A restored file would not open.",
          "Three child requests, SSA access and old plan registration are waiting. The parent’s freeze remains separate.",
          tuple((key, "submitted", "owner", "Guardian mailed one packet.", "2026-02-10") for key in CHILD_FILES) + (
              freeze("Parent.equifax"),
              ("Parent.phoneLoss", "verified", "test", "Parent opened the vault on the laptop with the spare key and the phone offline.", "2026-07-01"),
              protection("Bank.movement", "observation"),
              ("Parent.ssa", "waiting", "owner", "Owner awaiting identity verification.", "2026-02-02"),
              ("OldPlan.enrollment", "submitted", "owner", "Asked the former administrator about access.", "2026-02-02"),
              ("Laptop.restore", "failed", "test", "Restored sample would not open.", "2026-02-02"),
              ("Phone.patch", "verified", "observation", "Current app version opened normally.", "2026-04-15"),
          ), {"Laptop.patch": ("Blocked",), "Parent.equifax": ("Completed",), "Parent.phoneLoss": ("Completed",),
              "Bank.movement": ("Completed",), "Bank.alerts": ("Ready",), "Bank.transfers": ("Ready",),
              "Parent.ssa": ("Waiting",), "OldPlan.enrollment": ("Waiting",), "OldPlan.transfers": ("Blocked",),
              **{key: ("Waiting", "Upcoming") for key in CHILD_FILES}}),
    Visit("2026-02-02", "Tracking showed all three deliveries. TransUnion sent only a receipt.",
          "The login provider replied but SSA access remains open. Old plan follow-up sent. A second restore worked.",
          tuple((key, "delivered", "observation", "Carrier recorded packet delivery.", "2026-02-10")
                for key in CHILD_FILES) + (
              protection("Parent.loginGov", "test"),
              ("Parent.ssa", "response", "provider", "Identity provider only. SSA access still untested.", "2026-02-18"),
              ("OldPlan.enrollment", "followed-up", "owner", "No reply. Called existing administrator.", "2026-02-18"),
              ("Child.transunion", "response", "provider", "Receipt only. No placement decision.", "2026-02-18"),
              ("Laptop.restore", "verified", "test", "Separate copy opened and matched the sample.", "2026-07-01"),
              ("Bank.transfers", "verified", "observation", "Only the agreed rent payment is scheduled.", "2026-08-03"),
              protection("Bank.alerts", "test", "2026-08-03"),
          ), {"Parent.loginGov": ("Completed",), "Parent.ssa": ("Follow up",), "Parent.idMe": ("Reported",),
              "OldPlan.enrollment": ("Waiting",), "OldPlan.acatsFull": ("Blocked",),
              "Child.equifax": ("Waiting", "Upcoming"), "Child.experian": ("Waiting", "Upcoming"),
              "Child.transunion": ("Follow up", "Upcoming"),
              "Laptop.restore": ("Completed",), "Laptop.patch": ("Ready",), "Bank.transfers": ("Completed",),
              "Bank.alerts": ("Completed",), "Bank.movement": ("Completed",)}),
    Visit("2026-02-18", "Equifax confirmed the child's freeze. Experian was silent and the receipt review came due.",
          "SSA and former-plan access confirmed separately. Only Equifax closed for the child. Experian is overdue.",
          (freeze("Child.equifax"),
           ("Parent.ssa", "verified", "test", "SSA dashboard access confirmed for Parent.ssa", "2026-08-18"),
           protection("Parent.loginGovAgencies", "observation"),
           ("OldPlan.enrollment", "verified", "test", "Product access confirmed for OldPlan.enrollment", "2026-08-18"),
           ("Laptop.patch", "verified", "observation", "New system build running and routine apps open.", "2026-08-18")),
          {"Parent.ssa": ("Completed",), "OldPlan.enrollment": ("Completed",),
           "OldPlan.acatsFull": ("Ready",), "OldPlan.acatsPartial": ("Ready",), "OldPlan.acatsNotice": ("Ready",),
           "Child.equifax": ("Completed",), "Child.experian": ("Follow up", "Overdue"),
           "Child.transunion": ("Follow up", "Today"), "Laptop.patch": ("Completed",)}),
    Visit("2026-03-04", "TransUnion confirmed placement. The guardian asked Experian about the existing request.",
          "Two child freezes confirmed. Full brokerage transfers locked. Partial lock request awaits a reply.",
          (freeze("Child.transunion"),
           ("OldPlan.transfers", "verified", "observation", "Only recognized standing instructions.", "2026-08-18"),
           protection("OldPlan.authentication", "test"),
           protection("OldPlan.recovery", "test"),
           protection("OldPlan.acatsFull"),
           protection("OldPlan.acatsNotice", "observation", "2026-06-01"),
           ("OldPlan.acatsPartial", "submitted", "owner", "Requested a separate partial transfer lock.", "2026-03-18"),
           ("Child.experian", "followed-up", "owner", "Asked about the original packet.", "2026-03-18")),
          {"Child.transunion": ("Completed",), "Child.experian": ("Waiting", "Upcoming"),
           "OldPlan.acatsFull": ("Completed",), "OldPlan.acatsPartial": ("Waiting", "Upcoming"),
           "OldPlan.acatsNotice": ("Completed",)}),
    Visit("2026-03-25", "Neither Experian nor the brokerage replied by the household review date.",
          "Both requests are overdue. No duplicate request was sent.",
          (), {"Child.experian": ("Follow up", "Overdue"), "OldPlan.acatsPartial": ("Follow up", "Overdue"),
               "OldPlan.acatsFull": ("Completed",)}),
    Visit("2026-04-22", "After four weeks away the guardian found the last freeze confirmation.",
          "All three child freezes are confirmed. A phone review is due and two opt-outs are pending.",
          (freeze("Child.experian"),
           ("OldPlan.acatsPartial", "followed-up", "owner", "Asked about the existing lock request.", "2026-05-20"),
           ("Parent.siteA", "submitted", "owner", "Requested listing suppression from directory A.", "2026-05-20"),
           ("Parent.siteB", "submitted", "owner", "Requested listing suppression from directory B.", "2026-05-20")),
          {"Child.experian": ("Completed",), "Phone.patch": ("Maintenance", "Overdue"),
           "OldPlan.acatsPartial": ("Waiting", "Upcoming"),
           "Parent.siteA": ("Waiting",), "Parent.siteB": ("Waiting",)}),
    Visit("2026-05-06", "One listing disappeared. The first available legal appointment was in June.",
          "Directory A closed independently. Directory B remains open and financial authority is unresolved.",
          (("Parent.siteA", "verified", "observation", "Original listing absent on a signed-out check.", "2026-08-05"),
           ("OldPlan.acatsPartial", "response", "provider", "Receipt only. Partial lock unconfirmed.", "2026-05-20"),
           ("Phone.patch", "verified", "observation", "New app version opened normally.", "2026-08-05"),
           ("Parent.incapacity", "blocked", "owner", "Awaiting consultation on bill-paying authority.", "2026-06-19")),
          {"Parent.siteA": ("Completed",), "Parent.siteB": ("Waiting",),
           "OldPlan.acatsPartial": ("Follow up", "Upcoming"), "OldPlan.acatsFull": ("Completed",),
           "Phone.patch": ("Completed",), "Parent.incapacity": ("Blocked",)}),
    Visit("2026-05-20", "Directory B acknowledged the request but the listing was still visible.",
          "The broker confirmed the partial lock. Directory B still needs a visibility check on June 3.",
          (("Parent.siteB", "response", "provider", "Request acknowledged. Suppression undecided.", "2026-06-03"),
           protection("OldPlan.acatsPartial", "provider", "2026-09-01")),
          {"Parent.siteA": ("Completed",), "Parent.siteB": ("Follow up", "Upcoming"),
           "OldPlan.acatsFull": ("Completed",), "OldPlan.acatsPartial": ("Completed",)}),
    Visit("2026-06-03", "A bank app reset stopped test alerts. The second directory still showed the listing.",
          "The alert test reopened independently. The brokerage request notification check is overdue.",
          (("Bank.alerts", "reopened", "test", "No alert arrived after the app reset.", "2026-06-04"),
           ("Parent.siteB", "followed-up", "owner", "Asked about continued visibility.", "2026-07-01")),
          {"Bank.alerts": ("Ready",), "Bank.transfers": ("Completed",), "Bank.movement": ("Completed",),
           "OldPlan.acatsNotice": ("Maintenance", "Overdue"), "OldPlan.acatsPartial": ("Completed",),
           "OldPlan.acatsFull": ("Completed",), "Parent.siteB": ("Waiting", "Upcoming")}),
    Visit("2026-06-19", "The parent retested notifications and met with counsel.",
          "Alert delivery was verified again. The consultation left a financial authority decision open.",
          (protection("Bank.alerts", "test", "2026-09-19"),
           protection("OldPlan.acatsNotice", "observation", "2026-09-19"),
           ("Parent.incapacity", "open", "owner", "Met counsel. Still considering who should assist.", "2026-07-15")),
          {"Bank.alerts": ("Completed",), "Bank.transfers": ("Completed",), "Bank.movement": ("Completed",),
           "OldPlan.acatsNotice": ("Completed", "Upcoming"), "Parent.incapacity": ("Ready",)}),
    Visit(END, "Six months after intake, the second directory has still given no decision.",
          "The overdue restore test blocks the next upgrade check. Directory B and financial authority remain open.",
          (), {"Parent.siteB": ("Follow up", "Overdue"), "Laptop.restore": ("Maintenance", "Overdue"),
               "Laptop.patch": ("Blocked",), "Parent.incapacity": ("Ready",), **{key: ("Completed",) for key in CHILD_FILES}}),
)


def unpack(archive, folder):
    """Check paths before extracting. This still executes code, so use a trusted build."""
    with ZipFile(archive) as release:
        seen = set()
        for member in release.infolist():
            name = member.filename
            path = PurePosixPath(name)
            if (not path.parts or path.parts[0] != "secure-my-life" or ".." in path.parts
                    or "\\" in name or ":" in name or name.casefold() in seen
                    or stat.S_ISLNK(member.external_attr >> 16)):
                raise ValueError("Unsafe or duplicate archive member")
            seen.add(name.casefold())
        release.extractall(folder)
    skill = folder / "secure-my-life"
    assert (skill / "scripts" / "review.py").is_file()
    return skill


def command(skill, *args, status=0):
    result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "scripts/review.py", *map(str, args)],
                            cwd=skill, capture_output=True, encoding="utf-8", timeout=30)
    assert result.returncode == status, (args[0], result.returncode, result.stderr, result.stdout)
    return result.stdout


def read_case(folder):
    return json.loads((folder / "case.json").read_text(encoding="utf-8"))


def write_case(folder, case):
    (folder / "case.json").write_text(json.dumps(case, indent=2) + "\n", encoding="utf-8")


def intake(skill, folder):
    command(skill, "new", folder)
    case = read_case(folder)
    assert case["version"] == 4 and not case["confirmed"] and not case["history"]
    inventory(case)
    missing = "Laptop.restore"
    answer, work = case["answers"].pop(missing), case["work"].pop(missing)

    def reject_plan():
        write_case(folder, case)
        assert not command(skill, "plan", folder, status=1)
        premature = folder.parent / "incomplete"
        command(skill, "checkpoint", folder, premature, "--as-of", START, status=1)
        assert not premature.exists()

    def check_incomplete(prompt):
        reject_plan()
        assert prompt in command(skill, "pending", folder, status=2)
        assert prompt in command(skill, "resume", folder, "--as-of", START, status=2)

    missing_ssa = case["answers"].pop("Parent.ssa"), case["work"].pop("Parent.ssa")
    check_incomplete("Parent.ssa")
    case["answers"]["Parent.ssa"], case["work"]["Parent.ssa"] = missing_ssa
    check_incomplete(missing)
    case["answers"][missing], case["work"][missing] = answer, work
    for tool in ("Parent.vaultFit", "Parent.factorFit"):
        preference, advice = case["answers"].pop(tool), case["work"].pop(tool)
        check_incomplete(tool)
        case["answers"][tool], case["work"][tool] = preference, advice
    partial = "OldPlan.acatsPartial"
    answer, work = case["answers"].pop(partial), case["work"].pop(partial)
    check_incomplete(partial)
    case["answers"][partial], case["work"][partial] = answer, work
    # Even with the original household confirmation, current authority and
    # consent must both hold. A promised check cannot count as inconclusive.
    case["confirmed"] = True
    for key, field, value in (("Child", "authority", "withdrawn"), ("School", "consent", "unresolved")):
        case["subjects"][key][field] = value
        reject_plan()
        case["subjects"][key][field] = "confirmed"
    old_letter = case["answers"]["Parent.equifax"]
    case["answers"]["Parent.equifax"] = ["unverified", "I will look at the letter after work.", *UNCHECKED]
    reject_plan()
    case["answers"]["Parent.equifax"] = old_letter
    case["confirmed"] = False
    check_incomplete("Confirm the complete inventory")
    paused = folder.parent / "paused"
    command(skill, "pause", folder, paused, "--as-of", START)
    resumed = folder.parent / "resumed"
    command(skill, "restore", paused, resumed)
    assert read_case(resumed)["answers"] == case["answers"]
    assert "Confirm the complete" in command(skill, "resume", resumed, "--as-of", START, status=2)
    case["confirmed"] = True
    write_case(folder, case)
    command(skill, "pending", folder)
    assert missing in command(skill, "plan", folder)
    return case


def verify_progress(checkpoint, visit, case):
    assert {f.name for f in checkpoint.iterdir()} == {"case.json", "Progress.csv"}
    with (checkpoint / "Progress.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    index = {row["id"]: row for row in rows}
    assert len(rows) == len(index) and index.keys() == case["answers"].keys()
    assert all(row["as_of"] == visit.date and row["owner"] for row in rows)
    for key, expectation in visit.checks.items():
        row = index[key]
        actual = (row["queue"], row["timing"])[:len(expectation)]
        assert actual == expectation, (visit.date, key, expectation, actual)

    # These fixtures have one result per topic. A receipt cannot close a request
    # and no other person's or bureau's confirmation should spill into this row.
    latest = {event["id"]: event["state"] for event in case["history"]}
    for key, work in case["work"].items():
        row = index[key]
        state = latest.get(key, case["answers"][key][0])
        assert row["state"] == state and row["review"] == work["review"], (visit.date, key, row)
        if state in {"submitted", "delivered", "response", "followed-up"}:
            assert row["queue"] in {"Waiting", "Follow up"} and "existing" in row["action"], row
            assert "packet" not in row["action"].lower(), row
        if key in ("Parent.vaultFit", "Parent.factorFit"):
            assert row["action"] == work["action"] and row["queue"] == "Reported"
        if key in CHILD_FILES:
            assert row["owner"] == "Parent"
            assert (row["queue"] == "Completed") == (state == "verified")
    assert ("Laptop.restore" in index["Laptop.patch"]["blocked_by"]) == (
        index["Laptop.restore"]["queue"] != "Completed")
    return rows


def replay(skill, output):
    dashboards = output / "dashboards"
    dashboards.mkdir(mode=0o700)
    visits = []
    previous = None
    saved = None
    for visit in VISITS:
        day = date.fromisoformat(visit.date)
        gap = (day - date.fromisoformat(previous.name)).days if previous else 0
        checkpoint = output / visit.date
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary).resolve() / "working"
            if previous is None:
                case = intake(skill, folder)
            else:
                command(skill, "restore", previous, folder)
                case = read_case(folder)
                assert case == saved, "Restore lost or changed prior evidence"
                opening = command(skill, "resume", folder, "--as-of", visit.date)
                assert previous.name in opening and visit.date in opening
            for key, state, source, note, review in visit.events:
                # A delivery or reply in this scenario provides no confirmation
                # of the actual protection. A failed test does give a result.
                attempt, evidence = {
                    "submitted": UNCHECKED, "waiting": UNCHECKED, "blocked": UNCHECKED,
                    "delivered": INCONCLUSIVE, "response": INCONCLUSIVE, "followed-up": INCONCLUSIVE,
                    "open": INCONCLUSIVE, "verified": OBSERVED, "failed": OBSERVED, "reopened": OBSERVED,
                }[state]
                case["history"].append(dict(id=key, state=state, date=visit.date, source=source, note=note,
                                            attempt=attempt, evidence=evidence))
                case["work"][key]["review"] = review
                if key == "Parent.incapacity" and state == "open":
                    case["work"][key].update(action="List questions about the proposed helper for counsel.",
                                             effort="10 min")
            write_case(folder, case)
            dashboard = command(skill, "resume", folder, "--as-of", visit.date)
            if visit.date == "2026-05-06":
                # A return after a month should surface the open request ahead of exclusions.
                focus = command(skill, "resume", folder, "--as-of", "2026-06-06", "--subject", "OldPlan")
                assert focus.index("OldPlan.acatsPartial") < focus.index("OldPlan.payees")
                assert "Receipt only" in focus and "Broker confirms full transfer lock." in focus
                assert "Last verified · 2026-03-04" in focus and "Bank." not in focus
                assert "outside this view" in focus
            if visit.date == END:
                short = command(skill, "resume", folder, "--as-of", visit.date, "--minutes", "10")
                assert "Parent.incapacity" in short.split("## Next for review")[1].split("\n\n")[0]
                assert "Laptop.restore" in dashboard.split("## Next for review")[1].split("\n\n")[0]
                assert "Overdue" in short and "Child.experian" in short
            command(skill, "checkpoint", folder, checkpoint, "--as-of", visit.date)
            assert read_case(folder) == case, "Read-only operations changed the working record"
            if previous is not None:
                assert read_case(previous) == saved, "Working edits changed an earlier checkpoint"
            saved = read_case(checkpoint)
            expected = [*case.get("visits", []), dict(date=visit.date, through=len(case["history"]))]
            assert saved == dict(case, visits=expected), "Checkpoint changed the source record"
            rows = verify_progress(checkpoint, visit, case)
            assert visit.date in dashboard and all(row["id"] in dashboard for row in rows)
            rendered = command(skill, "plan", folder)
            for tool in ("Parent.vaultFit", "Parent.factorFit"):
                assert case["work"][tool]["action"] in rendered
        (dashboards / (visit.date + ".md")).write_text(dashboard, encoding="utf-8")
        visits.append(dict(date=visit.date, gap_days=gap, circumstance=visit.circumstance,
                           outcome=visit.outcome, checkpoint=checkpoint.name, events_added=len(visit.events),
                           events=len(case["history"]), queues=Counter(r["queue"] for r in rows),
                           timing=Counter(r["timing"] for r in rows)))
        previous = checkpoint

    assert case["date"] == visits[0]["date"] == START and visits[-1]["date"] == END
    assert "Child.ssa" not in case["answers"]
    assert sum(e["id"] == "Parent.phoneLoss" for e in case["history"]) == 1
    assert "Parent.ssa" in case["answers"] and "OldPlan.enrollment" in case["answers"]
    assert [v["gap_days"] for v in visits[1:] if not 14 <= v["gap_days"] <= 21] == [28]
    submitted = Counter(e["id"] for e in case["history"] if e["state"] == "submitted")
    assert all(submitted[key] == 1 for key in (*CHILD_FILES, "OldPlan.acatsPartial"))
    return dict(start=START, end=END, days=sum(v["gap_days"] for v in visits), visit_count=len(visits),
                subjects=len(case["subjects"]), topics=len(case["answers"]), events=len(case["history"]),
                visits=visits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="Absolute path to a reviewed secure-my-life.zip")
    parser.add_argument("output", type=Path, help="New absolute directory outside Git for synthetic results")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions must be enabled")
    if not args.release.is_absolute() or not args.output.is_absolute() or args.output.is_symlink():
        parser.error("Use absolute paths and a new output directory")
    output = args.output.resolve()
    if output.exists() or any((p / ".git").exists() for p in output.parents):
        parser.error("Choose an unused output directory outside Git")
    with tempfile.TemporaryDirectory() as temporary:
        skill = unpack(args.release, Path(temporary).resolve())
        output.mkdir(mode=0o700)
        report = replay(skill, output)
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "visits"}))


if __name__ == "__main__":
    main()
