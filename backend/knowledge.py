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
        "questions": [
            "What state is the property in, and do you have a written rental or sale agreement?",
            "What amount or property is disputed, and what reason has the other person given?",
            "Do you have receipts, messages, a signed agreement, or photos that support your account?",
        ],
        "steps": [
            "Save the agreement, payment records, notices and relevant messages in date order.",
            "Write a factual request for clarification or resolution to the other party and keep proof of delivery.",
            "Ask a local civil lawyer or legal-aid office to check the applicable state rules and any filing deadline.",
        ],
        "source_ids": ["nalsa", "contract_law"],
    },
    "consumer": {
        "title": "Consumer complaint & refund",
        "terms": ["refund", "consumer", "product", "seller", "delivery", "purchase", "shopping", "defective", "merchant", "service provider", "warranty", "return order", "online order"],
        "questions": [
            "When did you pay or place the order, and what did the seller promise?",
            "Have you already contacted the seller, and what response did they give?",
            "Do you have the invoice, order confirmation, payment receipt and complaint messages?",
        ],
        "steps": [
            "Collect the invoice, order ID, payment proof and messages with the business.",
            "Send a clear written request for the refund, repair or other resolution you seek.",
            "Consider the National Consumer Helpline; check eligibility and procedure before any Consumer Commission filing on e-Jagriti.",
        ],
        "source_ids": ["nch", "ejagriti", "nalsa"],
    },
    "employment": {
        "title": "Employment & unpaid salary",
        "terms": ["salary", "wages", "employer", "employee", "job", "payroll", "paycheck", "overtime", "termination", "office", "company", "unpaid pay", "pending payment from employer"],
        "questions": [
            "What is your role, state of employment, and type of employment agreement?",
            "For which pay periods is money unpaid, and have you asked the employer in writing?",
            "Do you have payslips, attendance records, an offer letter or emails?",
        ],
        "steps": [
            "Preserve your offer letter or contract, payslips, bank records, and written requests to the employer.",
            "Ask the employer or HR in writing for the payment breakdown and a proposed resolution.",
            "Check whether a relevant labour authority or SAMADHAN process applies to your status and claim; seek professional advice on deadlines.",
        ],
        "source_ids": ["labour", "nalsa"],
    },
    "contract": {
        "title": "Contract & payment",
        "terms": ["contract", "agreement", "invoice", "borrow", "loan", "debt", "client", "vendor", "service fee", "freelance", "breach", "payment due", "unpaid invoice"],
        "questions": [
            "What did the parties agree to, and is it recorded in writing?",
            "Which payment or obligation is overdue, and when was it due?",
            "What messages, invoices, receipts or witnesses support your description?",
        ],
        "steps": [
            "Collect the contract, invoices, proof of performance and payment records.",
            "Request the outstanding payment or agreed performance in writing, without asserting unverified legal penalties.",
            "Have a lawyer check whether the agreement, limitation rules and dispute-resolution terms affect your options.",
        ],
        "source_ids": ["contract_law", "nalsa"],
    },
    "other": {
        "title": "Needs category review",
        "terms": [],
        "questions": [
            "Is your issue about property/rent, a consumer purchase, employment pay, or a contract?",
            "Which state is this in, what happened, and when?",
            "What written evidence, notices or deadlines do you have?",
        ],
        "steps": [
            "Preserve a dated account of events and relevant documents.",
            "Identify the state and the type of dispute before selecting a legal route.",
            "Ask an appropriate legal-aid office or qualified lawyer about next steps.",
        ],
        "source_ids": ["nalsa"],
    },
}

ALLOWED_CATEGORIES = tuple(CATEGORIES)
