"""Conservative, curated India-wide navigation sources, reviewed 2026-11-09.

These links are *not* a representation that a user's claim satisfies a legal test.
State-specific laws, limitation and eligibility are deliberately not guessed.
"""

VERIFIED_ON = "2026-11-09"

SOURCES = {
    "nalsa": {
        "id": "nalsa", "kind": "legal_aid",
        "title": "NALSA — Free legal aid and eligibility",
        "url": "https://nalsa.gov.in/legal-aid/",
        "description": "Official information on legal aid, applications and finding legal-services offices.",
    },
    "consumer_law": {
        "id": "consumer_law", "kind": "statute",
        "title": "Consumer Protection Act, 2019 — Department of Consumer Affairs",
        "url": "https://consumeraffairs.gov.in/pages/consumer-protection-acts",
        "description": "Official publication and rules; whether a transaction qualifies needs fact-specific checking.",
    },
    "nch": {
        "id": "nch", "kind": "complaint_channel",
        "title": "National Consumer Helpline — official portal",
        "url": "https://consumerhelpline.gov.in/public/contact",
        "description": "Consumer grievance support at the pre-litigation stage (portal or helpline 1915); it is not a court judgment.",
    },
    "ejagriti": {
        "id": "ejagriti", "kind": "filing_channel",
        "title": "e-Jagriti — Consumer Commission platform",
        "url": "https://e-jagriti.gov.in/",
        "description": "Official consumer complaint filing/tracking; verify commission jurisdiction and procedure.",
    },
    "contract_law": {
        "id": "contract_law", "kind": "statute",
        "title": "Indian Contract Act, 1872 — India Code",
        "url": "https://www.indiacode.nic.in/handle/123456789/2187?col=123456789%2F1362",
        "description": "Official statute reference; contractual remedies turn on agreement and facts.",
    },
    "up_tenancy": {
        "id": "up_tenancy", "kind": "state_statute",
        "title": "Uttar Pradesh Regulation of Urban Premises Tenancy Act, 2021 — India Code",
        "url": "https://www.indiacode.nic.in/handle/123456789/21157",
        "description": "Possible state tenancy reference only for qualifying urban premises in UP; coverage must be checked.",
    },
    "labour": {
        "id": "labour", "kind": "information_channel",
        "title": "Chief Labour Commissioner — Online Services",
        "url": "https://clc.gov.in/clc/online-services",
        "description": "Official guidance on labour online services, including SAMADHAN; claims and worker status require checking.",
    },
}

CATEGORIES = {
    "property": {
        "title": "Property & rental",
        "terms": ["landlord", "tenant", "rent", "rental", "security deposit", "evict", "lease", "house", "flat", "property", "possession", "apartment"],
        "source_ids": ["nalsa", "contract_law"],
    },
    "consumer": {
        "title": "Consumer complaint & refund",
        "terms": ["refund", "consumer", "product", "seller", "delivery", "purchase", "shopping", "defective", "merchant", "service provider", "warranty", "return order", "online order"],
        "source_ids": ["nch", "ejagriti", "nalsa"],
    },
    "employment": {
        "title": "Employment & unpaid salary",
        "terms": ["salary", "wages", "employer", "employee", "job", "payroll", "paycheck", "overtime", "termination", "office", "company", "unpaid pay", "pending payment from employer"],
        "source_ids": ["labour", "nalsa"],
    },
    "contract": {
        "title": "Contract & payment",
        "terms": ["contract", "agreement", "invoice", "borrow", "loan", "debt", "client", "vendor", "service fee", "freelance", "breach", "payment due", "unpaid invoice"],
        "source_ids": ["contract_law", "nalsa"],
    },
    "other": {
        "title": "Needs category review",
        "terms": [],
        "source_ids": ["nalsa"],
    },
}

ALLOWED_CATEGORIES = tuple(CATEGORIES)
