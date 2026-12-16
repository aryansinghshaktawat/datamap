"""Shared constants and editable dictionary data."""

from __future__ import annotations

MAX_SAMPLE_ROWS = 1000
MAX_SAMPLE_FILE_BYTES = 2 * 1024 * 1024

ALL_CATEGORIES = [
    "not_personal",
    "identifier",
    "contact",
    "financial",
    "health",
    "children",
    "credential",
    "free_text_pii",
]

PERSONAL_CATEGORIES = [
    "identifier",
    "contact",
    "financial",
    "health",
    "children",
    "credential",
    "free_text_pii",
]

PEOPLE_TABLES = {"users"}
# J1: foreign-key-like references to people are treated as personal data.
PEOPLE_FK_PERSONAL = True

# --- Column-name dictionary (section 8 of PLAN.md) --------------------------------
STRONG_PHRASES: dict[str, list[str]] = {
    "identifier": [
        "full name",
        "first name",
        "last name",
        "middle name",
        "attendee name",
        "customer name",
        "holder name",
        "guardian name",
        "display name",
        "date of birth",
        "birth date",
        "pan no",
        "pan number",
        "voter id",
        "ip address",
    ],
    "contact": [
        "e mail",
        "email address",
        "phone number",
        "mobile number",
        "address line",
        "pin code",
        "postal code",
    ],
    "financial": [
        "card number",
        "card no",
        "bank account",
        "account number",
    ],
    "health": [
        "blood group",
    ],
    "credential": [
        "password hash",
        "api key",
    ],
    "free_text": [],
    "not_personal": [
        "created at",
        "updated at",
        "deleted at",
        "order total",
    ],
}

STRONG_TOKENS: dict[str, set[str]] = {
    "identifier": {
        "dob",
        "birthdate",
        "pan",
        "aadhaar",
        "aadhar",
        "uid",
        "passport",
        "ip",
    },
    "contact": {
        "email",
        "mail",
        "phone",
        "mobile",
        "mob",
        "msisdn",
        "whatsapp",
        "address",
        "addr",
        "street",
        "pincode",
        "zip",
    },
    "financial": {
        "card",
        "cvv",
        "iban",
        "ifsc",
        "upi",
        "vpa",
        "salary",
        "income",
    },
    "health": {
        "medical",
        "health",
        "diagnosis",
        "allergy",
        "allergies",
        "disability",
        "prescription",
        "medication",
    },
    "credential": {
        "password",
        "passwd",
        "pwd",
        "secret",
        "token",
        "otp",
        "salt",
    },
    "free_text": {
        "remarks",
        "notes",
        "note",
        "comment",
        "comments",
        "description",
        "message",
        "body",
        "details",
        "feedback",
        "reason",
        "metadata",
        "payload",
    },
    "not_personal": {
        "timestamp",
        "status",
        "currency",
        "total",
        "amount",
        "price",
        "qty",
        "quantity",
        "stock",
        "count",
        "code",
        "type",
        "kind",
        "action",
        "version",
        "sku",
    },
}

WEAK_TOKENS: dict[str, set[str]] = {
    "identifier": {"name", "user"},
    "contact": {"contact"},
    "financial": {"gstin"},
    "health": set(),
    "credential": {"hash"},
    "free_text": {"subject"},
    "not_personal": set(),
}

CHILDREN_CONTEXT_TOKENS = {"guardian", "parent", "child", "minor", "student", "attendee"}
LOCATION_TOKENS = {"city", "country", "district"}

# Names used only to decide whether a column named "state" holds address states
# (location, not personal alone) or workflow states (not personal).
INDIAN_STATES = {
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya",
    "mizoram", "nagaland", "odisha", "punjab", "rajasthan", "sikkim",
    "tamil nadu", "telangana", "tripura", "uttar pradesh", "uttarakhand",
    "west bengal", "andaman and nicobar islands", "chandigarh",
    "dadra and nagar haveli and daman and diu", "delhi", "jammu and kashmir",
    "ladakh", "lakshadweep", "puducherry",
}
ENTITY_NAME_QUALIFIERS = {
    "event",
    "product",
    "file",
    "company",
    "business",
    "organisation",
    "organization",
    "order",
    "item",
    "vendor",
    "merchant",
}
