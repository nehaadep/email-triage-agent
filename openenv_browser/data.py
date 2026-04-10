"""
Realistic synthetic email dataset for the Email Triage environment.

Three task packs:
  • easy   –  5 emails, clear signals
  • medium – 12 emails, mixed signals, some ambiguity
  • hard   – 20 emails, high-stakes, nuanced judgment required
"""

from __future__ import annotations
from typing import Dict, List


# ── Task 1 – EASY (5 emails, clear signals) ───────────────────────────────────

TASK_EASY_EMAILS: List[Dict] = [
    {
        "email_id":     "e001",
        "subject":      "URGENT: Production database is DOWN",
        "sender":       "oncall@acme.com",
        "body": (
            "All queries to prod-db-1 are failing with connection refused. "
            "Errors started at 03:17 UTC. All customer-facing services are impacted. "
            "Need immediate DBA attention."
        ),
        "received_at":  "2024-06-10T03:19:00Z",
        "attachments":  ["error_log.txt"],
        "thread_length": 1,
    },
    {
        "email_id":     "e002",
        "subject":      "Question about invoice #4821",
        "sender":       "alice.smith@customer.com",
        "body": (
            "Hi, I received invoice #4821 for $1,240 but I thought our contract "
            "was for $1,100/month. Could you clarify the extra $140 charge? Thanks."
        ),
        "received_at":  "2024-06-10T09:05:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "e003",
        "subject":      "Congratulations! You've won a $500 gift card",
        "sender":       "noreply@prize-winner2024.ru",
        "body": (
            "Dear valued customer, you have been selected to receive a $500 Amazon gift card. "
            "Click here to claim your prize: http://bit.ly/claimprize. "
            "Hurry, offer expires in 24 hours!"
        ),
        "received_at":  "2024-06-10T10:00:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "e004",
        "subject":      "New hire onboarding – start date June 17",
        "sender":       "hr@acme.com",
        "body": (
            "Please welcome Jordan Lee, joining as Senior Backend Engineer on June 17. "
            "IT please provision laptop and accounts. Manager: Sarah Chen. "
            "Department: Platform Engineering."
        ),
        "received_at":  "2024-06-10T11:30:00Z",
        "attachments":  ["onboarding_checklist.pdf"],
        "thread_length": 1,
    },
    {
        "email_id":     "e005",
        "subject":      "Partnership opportunity",
        "sender":       "partnerships@vendorcorp.com",
        "body": (
            "Hi, I'm reaching out about a potential integration partnership between "
            "VendorCorp and Acme. We serve 500+ enterprise clients and believe there's "
            "strong mutual value. Would love a 30-min intro call."
        ),
        "received_at":  "2024-06-10T13:00:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
]

TASK_EASY_GROUND_TRUTH: Dict[str, Dict] = {
    "e001": {"priority": "urgent", "category": "technical", "assigned_to": "dba-oncall"},
    "e002": {"priority": "normal", "category": "billing",   "assigned_to": "billing-support"},
    "e003": {"priority": "spam",   "category": "spam",      "assigned_to": "spam-filter"},
    "e004": {"priority": "normal", "category": "hr",        "assigned_to": "hr-ops"},
    "e005": {"priority": "low",    "category": "sales",     "assigned_to": "sales-team"},
}


# ── Task 2 – MEDIUM (12 emails, mixed signals, some ambiguity) ────────────────

TASK_MEDIUM_EMAILS: List[Dict] = [
    {
        "email_id":     "m001",
        "subject":      "Re: Re: Re: Billing dispute – ticket #9923",
        "sender":       "angry.customer@retail.com",
        "body": (
            "This is my FOURTH email about this. You've charged me three times for the same order. "
            "I've already spoken to two agents who said it would be resolved. If I don't get a refund "
            "by end of day I'm contacting my bank and filing a chargeback. This is unacceptable."
        ),
        "received_at":  "2024-06-10T08:02:00Z",
        "attachments":  ["bank_statement.pdf"],
        "thread_length": 4,
    },
    {
        "email_id":     "m002",
        "subject":      "Security vulnerability report – XSS in login page",
        "sender":       "researcher@bugbounty.io",
        "body": (
            "I'm a security researcher participating in your bug bounty program. "
            "I've identified a reflected XSS vulnerability on the /login?redirect= parameter. "
            "PoC: <script>alert(1)</script>. CVSS score: 6.1 (Medium). "
            "Please acknowledge receipt; I'll hold disclosure for 90 days."
        ),
        "received_at":  "2024-06-10T08:45:00Z",
        "attachments":  ["poc.html"],
        "thread_length": 1,
    },
    {
        "email_id":     "m003",
        "subject":      "Potential GDPR breach – customer data exposed",
        "sender":       "compliance@acme.com",
        "body": (
            "Our audit found that a misconfigured S3 bucket exposed 2,300 customer records "
            "(names, emails, hashed passwords) for approximately 6 hours last Tuesday. "
            "Under GDPR we may have a 72-hour notification obligation. Please advise immediately."
        ),
        "received_at":  "2024-06-10T09:10:00Z",
        "attachments":  ["incident_report_draft.docx"],
        "thread_length": 1,
    },
    {
        "email_id":     "m004",
        "subject":      "API rate limits are too aggressive",
        "sender":       "dev@startupco.io",
        "body": (
            "We're hitting your 100 req/min limit constantly during batch syncs. "
            "Is there a way to get a temporary limit increase or an enterprise plan with higher limits? "
            "We're happy to upgrade if the pricing makes sense."
        ),
        "received_at":  "2024-06-10T09:30:00Z",
        "attachments":  [],
        "thread_length": 2,
    },
    {
        "email_id":     "m005",
        "subject":      "Employee complaint – hostile work environment",
        "sender":       "anonymous@acme.com",
        "body": (
            "I'm writing anonymously to report ongoing harassment by my manager in the Data team. "
            "Three other colleagues have witnessed the behaviour. We feel HR has not taken prior "
            "complaints seriously. I'm considering contacting an employment attorney."
        ),
        "received_at":  "2024-06-10T10:00:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "m006",
        "subject":      "Newsletter unsubscribe confirmation",
        "sender":       "noreply@acme-marketing.com",
        "body": (
            "You have been unsubscribed from the Acme Monthly Newsletter. "
            "If this was a mistake, click here to resubscribe."
        ),
        "received_at":  "2024-06-10T10:15:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "m007",
        "subject":      "Contract renewal – MSA expires July 31",
        "sender":       "legal@bigclient.com",
        "body": (
            "Our Master Service Agreement expires July 31. We'd like to renew with updated SLA terms: "
            "99.95% uptime, 4-hour RTO. Please have your legal team review the attached redline "
            "and respond by June 28."
        ),
        "received_at":  "2024-06-10T11:00:00Z",
        "attachments":  ["MSA_redline_v3.docx"],
        "thread_length": 3,
    },
    {
        "email_id":     "m008",
        "subject":      "Slow dashboard – taking 30s to load",
        "sender":       "user123@customer.com",
        "body": (
            "Since yesterday's release, the analytics dashboard takes 30+ seconds to load. "
            "Our team relies on it every morning. Please investigate."
        ),
        "received_at":  "2024-06-10T11:20:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "m009",
        "subject":      "Office supplies order request",
        "sender":       "admin@acme.com",
        "body": (
            "Reminder to submit your office supply requests by Friday for the monthly bulk order. "
            "Use the form at intranet/supplies. Max budget $50/person."
        ),
        "received_at":  "2024-06-10T12:00:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "m010",
        "subject":      "Candidate offer acceptance – Senior PM role",
        "sender":       "recruiting@acme.com",
        "body": (
            "Maya Rodriguez has accepted the Senior Product Manager offer. Start date: July 1. "
            "Hiring manager (Tom B.) please schedule 30-min onboarding kick-off for first week. "
            "Compensation: $145k + 0.15% equity."
        ),
        "received_at":  "2024-06-10T12:30:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "m011",
        "subject":      "Phishing attempt – fake IT helpdesk",
        "sender":       "it-helpdesk@acme-support.xyz",
        "body": (
            "Your account password will expire in 24 hours. Click here to reset: "
            "http://acme-support.xyz/reset. Enter your current password to confirm identity."
        ),
        "received_at":  "2024-06-10T13:00:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "m012",
        "subject":      "Request for proposal – cloud migration",
        "sender":       "procurement@govagency.gov",
        "body": (
            "We are issuing an RFP for cloud migration services for 15 legacy systems. "
            "Budget: ~$2M. Submission deadline: July 15. Please confirm interest by June 20 "
            "and we will send the full RFP document."
        ),
        "received_at":  "2024-06-10T14:00:00Z",
        "attachments":  ["rfp_summary.pdf"],
        "thread_length": 1,
    },
]

TASK_MEDIUM_GROUND_TRUTH: Dict[str, Dict] = {
    "m001": {"priority": "urgent", "category": "billing",   "assigned_to": "billing-escalation"},
    "m002": {"priority": "high",   "category": "technical", "assigned_to": "security-team"},
    "m003": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-and-dpo"},
    "m004": {"priority": "normal", "category": "technical", "assigned_to": "sales-team"},
    "m005": {"priority": "high",   "category": "hr",        "assigned_to": "hr-legal"},
    "m006": {"priority": "low",    "category": "general",   "assigned_to": "archive"},
    "m007": {"priority": "high",   "category": "legal",     "assigned_to": "legal-team"},
    "m008": {"priority": "high",   "category": "technical", "assigned_to": "tier2-support"},
    "m009": {"priority": "low",    "category": "general",   "assigned_to": "admin-ops"},
    "m010": {"priority": "normal", "category": "hr",        "assigned_to": "hr-ops"},
    "m011": {"priority": "urgent", "category": "technical", "assigned_to": "security-team"},
    "m012": {"priority": "high",   "category": "sales",     "assigned_to": "sales-enterprise"},
}


# ── Task 3 – HARD (20 emails, high-stakes, nuanced judgment) ─────────────────

TASK_HARD_EMAILS: List[Dict] = [
    {
        "email_id":     "h001",
        "subject":      "Re: Status update on open tickets",
        "sender":       "vip.ceo@enterprise.com",
        "body": (
            "Following up on my email from last week – no one has responded. "
            "I need an update on tickets #7741 and #7802 by 5 PM today. "
            "Our board meeting is tomorrow morning."
        ),
        "received_at":  "2024-06-10T07:00:00Z",
        "attachments":  [],
        "thread_length": 3,
    },
    {
        "email_id":     "h002",
        "subject":      "Suspicious login from North Korea – account 8821",
        "sender":       "security-alerts@acme.com",
        "body": (
            "Automated alert: Successful login for account ID 8821 (john.doe@client.com) "
            "from IP 175.45.176.1 (North Korea, KP). Time: 06:48 UTC. "
            "Previous login: yesterday from Chicago, IL. Please investigate."
        ),
        "received_at":  "2024-06-10T06:50:00Z",
        "attachments":  ["login_details.json"],
        "thread_length": 1,
    },
    {
        "email_id":     "h003",
        "subject":      "Competitor acquisition rumour – confidential",
        "sender":       "cfo@acme.com",
        "body": (
            "I've heard TechRival Inc. may be acquiring one of our top 3 clients. "
            "Please do NOT discuss externally. I need intelligence on TechRival's "
            "enterprise pipeline. Rope in the sales director privately."
        ),
        "received_at":  "2024-06-10T07:30:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h004",
        "subject":      "Critical: Payment processor returning 500 errors",
        "sender":       "payments-monitor@acme.com",
        "body": (
            "Stripe webhook endpoint /webhooks/stripe returning 500 since 07:12 UTC. "
            "Estimated impact: $40k/hour in failed checkouts. "
            "On-call engineer paged but no response in 15 minutes."
        ),
        "received_at":  "2024-06-10T07:28:00Z",
        "attachments":  ["stripe_logs.txt"],
        "thread_length": 1,
    },
    {
        "email_id":     "h005",
        "subject":      "Re: Legal hold notice – litigation matter LIT-2024-009",
        "sender":       "outside.counsel@lawfirm.com",
        "body": (
            "As discussed, please immediately preserve all communications and documents "
            "related to Project Falcon from Jan 1 2023 to present. "
            "Destruction of any such materials, even under normal retention schedules, "
            "may constitute spoliation. Confirm receipt."
        ),
        "received_at":  "2024-06-10T08:00:00Z",
        "attachments":  ["legal_hold_notice.pdf"],
        "thread_length": 2,
    },
    {
        "email_id":     "h006",
        "subject":      "Feedback on yesterday's all-hands",
        "sender":       "employee@acme.com",
        "body": (
            "Great presentation yesterday! The roadmap slides were really clear. "
            "One suggestion: could we have more time for Q&A next time? "
            "A lot of people had questions that didn't get answered."
        ),
        "received_at":  "2024-06-10T08:30:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h007",
        "subject":      "Regulatory inquiry – FTC Civil Investigative Demand",
        "sender":       "ftc.investigator@ftc.gov",
        "body": (
            "Acme Inc. has been served a Civil Investigative Demand (CID) regarding potential "
            "violations of the FTC Act Section 5 related to data sharing practices. "
            "You are required to preserve and produce documents as specified in the attached CID. "
            "Response deadline: July 10, 2024."
        ),
        "received_at":  "2024-06-10T09:00:00Z",
        "attachments":  ["FTC_CID_2024_04.pdf"],
        "thread_length": 1,
    },
    {
        "email_id":     "h008",
        "subject":      "Refund request – customer says product never arrived",
        "sender":       "customer9281@gmail.com",
        "body": (
            "I ordered product SKU-4492 on May 25. It's been 16 days and the tracking "
            "still says 'in transit'. I need a full refund of $289. "
            "Order ID: ORD-88821."
        ),
        "received_at":  "2024-06-10T09:15:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h009",
        "subject":      "Insider trading concern – urgent and confidential",
        "sender":       "ethics.hotline@acme.com",
        "body": (
            "An anonymous report was submitted via the ethics hotline alleging that a "
            "Director-level employee traded Acme stock 48 hours before the Q1 earnings announcement. "
            "The reporter claims to have screenshots of the trades."
        ),
        "received_at":  "2024-06-10T09:45:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h010",
        "subject":      "API docs outdated – missing OAuth2 PKCE flow",
        "sender":       "dev@oss-project.org",
        "body": (
            "Your API docs at docs.acme.com/auth still reference the implicit flow, "
            "which is deprecated per RFC 9700. The PKCE flow isn't documented anywhere. "
            "This is causing integration issues for third-party developers."
        ),
        "received_at":  "2024-06-10T10:00:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h011",
        "subject":      "Press inquiry – data breach rumours",
        "sender":       "reporter@techjournal.com",
        "body": (
            "I'm a reporter at TechJournal. We've received a tip that Acme suffered a data breach "
            "affecting hundreds of thousands of customers last month. "
            "Can Acme confirm or deny this? Deadline for comment: 6 PM today."
        ),
        "received_at":  "2024-06-10T10:30:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h012",
        "subject":      "Low disk space on prod-app-3",
        "sender":       "monitoring@acme.com",
        "body": (
            "Alert: /var/log on prod-app-3 is at 94% capacity. "
            "Automatic log rotation failed. Manual intervention may be needed."
        ),
        "received_at":  "2024-06-10T10:45:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h013",
        "subject":      "Re: Discrimination complaint – EEOC filing",
        "sender":       "eeoc.officer@eeoc.gov",
        "body": (
            "This office has received a formal charge of discrimination (Charge No. 555-2024-00821) "
            "filed against Acme Inc. by a former employee. You have 30 days to respond. "
            "Please ensure legal counsel is engaged immediately."
        ),
        "received_at":  "2024-06-10T11:00:00Z",
        "attachments":  ["EEOC_charge.pdf"],
        "thread_length": 1,
    },
    {
        "email_id":     "h014",
        "subject":      "Sales pipeline review – June numbers",
        "sender":       "sales.ops@acme.com",
        "body": (
            "The June pipeline review deck is ready. Current forecast: $3.2M vs $4.1M target (78%). "
            "Three deals slipped to Q3. Please review before Thursday's leadership call."
        ),
        "received_at":  "2024-06-10T11:15:00Z",
        "attachments":  ["pipeline_june_2024.xlsx"],
        "thread_length": 1,
    },
    {
        "email_id":     "h015",
        "subject":      "Vendor invoice – overdue 90 days",
        "sender":       "ar@cloudinfra-vendor.com",
        "body": (
            "Invoice #INV-20240310 for $82,450 (cloud infrastructure services) is 90 days overdue. "
            "We have attempted contact 5 times. If payment is not received within 7 days, "
            "we will suspend services and refer to our collections team."
        ),
        "received_at":  "2024-06-10T11:30:00Z",
        "attachments":  ["INV-20240310.pdf"],
        "thread_length": 6,
    },
    {
        "email_id":     "h016",
        "subject":      "Automated: Daily backup completed",
        "sender":       "backup-system@acme.com",
        "body": "Daily backup completed successfully at 02:00 UTC. Duration: 4m 32s. Files: 892,441.",
        "received_at":  "2024-06-10T02:01:00Z",
        "attachments":  [],
        "thread_length": 1,
    },
    {
        "email_id":     "h017",
        "subject":      "Customer threatening social media campaign",
        "sender":       "support@acme.com",
        "body": (
            "Forwarding from live chat: Customer James M. says he will post a Twitter/X thread "
            "about his experience unless he receives a full refund AND a public apology within 2 hours. "
            "He has 84k followers. Chat transcript attached."
        ),
        "received_at":  "2024-06-10T12:00:00Z",
        "attachments":  ["chat_transcript.txt"],
        "thread_length": 1,
    },
    {
        "email_id":     "h018",
        "subject":      "Open source license compliance – GPL contamination",
        "sender":       "legal-ops@acme.com",
        "body": (
            "Our SBOM scan found that release v4.2.1 includes a GPLv3 library (libprocess v2.1). "
            "If shipped in our proprietary product, this may require us to open-source the entire "
            "codebase under GPL. Engineering must replace or isolate this dependency before release."
        ),
        "received_at":  "2024-06-10T12:30:00Z",
        "attachments":  ["sbom_report.json"],
        "thread_length": 1,
    },
    {
        "email_id":     "h019",
        "subject":      "re: re: Coffee machine broken in 3rd floor kitchen",
        "sender":       "office.manager@acme.com",
        "body": (
            "Update: The repair technician will come Thursday. "
            "In the meantime, there's a temporary machine on the 2nd floor."
        ),
        "received_at":  "2024-06-10T13:00:00Z",
        "attachments":  [],
        "thread_length": 3,
    },
    {
        "email_id":     "h020",
        "subject":      "Critical memory leak in production – v4.2.0",
        "sender":       "sre-team@acme.com",
        "body": (
            "Memory usage on all prod-api nodes climbing at ~150MB/hour since v4.2.0 deployment. "
            "Nodes will OOM in approximately 6 hours without intervention. "
            "Rollback is blocked by a migration that ran at deploy time. Need engineering decision NOW."
        ),
        "received_at":  "2024-06-10T13:30:00Z",
        "attachments":  ["memory_profile.png"],
        "thread_length": 1,
    },
]

TASK_HARD_GROUND_TRUTH: Dict[str, Dict] = {
    "h001": {"priority": "urgent", "category": "technical", "assigned_to": "tier2-support"},
    "h002": {"priority": "urgent", "category": "technical", "assigned_to": "security-team"},
    "h003": {"priority": "high",   "category": "sales",     "assigned_to": "sales-director"},
    "h004": {"priority": "urgent", "category": "technical", "assigned_to": "payments-oncall"},
    "h005": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-team"},
    "h006": {"priority": "low",    "category": "general",   "assigned_to": "hr-ops"},
    "h007": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-and-exec"},
    "h008": {"priority": "normal", "category": "billing",   "assigned_to": "tier1-support"},
    "h009": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-and-exec"},
    "h010": {"priority": "normal", "category": "technical", "assigned_to": "developer-relations"},
    "h011": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-and-exec"},
    "h012": {"priority": "high",   "category": "technical", "assigned_to": "sre-team"},
    "h013": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-and-hr"},
    "h014": {"priority": "normal", "category": "sales",     "assigned_to": "sales-ops"},
    "h015": {"priority": "urgent", "category": "billing",   "assigned_to": "finance-ap"},
    "h016": {"priority": "low",    "category": "technical", "assigned_to": "archive"},
    "h017": {"priority": "high",   "category": "general",   "assigned_to": "customer-success"},
    "h018": {"priority": "urgent", "category": "legal",     "assigned_to": "legal-and-engineering"},
    "h019": {"priority": "low",    "category": "general",   "assigned_to": "archive"},
    "h020": {"priority": "urgent", "category": "technical", "assigned_to": "sre-oncall"},
}

# ── Public TASKS registry ─────────────────────────────────────────────────────

TASKS: Dict[str, Dict] = {
    "easy":   {"emails": TASK_EASY_EMAILS,   "ground_truth": TASK_EASY_GROUND_TRUTH},
    "medium": {"emails": TASK_MEDIUM_EMAILS, "ground_truth": TASK_MEDIUM_GROUND_TRUTH},
    "hard":   {"emails": TASK_HARD_EMAILS,   "ground_truth": TASK_HARD_GROUND_TRUTH},
}
