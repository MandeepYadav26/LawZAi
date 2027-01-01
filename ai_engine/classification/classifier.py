"""Classify citizen legal queries into LowZAI modules, categories, vehicle types, and jurisdictions."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ai_engine.text_processing.processor import normalize_typos


@dataclass
class QueryClassification:
    """Detected legal domain and filtering hints for a user question."""

    module: str
    category: str
    category_slug: str
    jurisdiction: str
    vehicle_type: str | None
    confidence: float
    secondary_categories: list[str] = field(default_factory=list)
    cross_module: bool = False


TRAFFIC_CATEGORY_RULES: list[tuple[str, str, tuple[str, ...]]] = [
    ("Helmet & Safety", "helmet-safety", ("helmet", "headgear", "pillion", "bina helmet", "turban", "child helmet", "safety harness", "cmvr 138", "194d")),
    ("Glass & Visibility", "glass-visibility", ("black film", "tinted", "sun control", "sun film", "curtain", "kaali film", "kali film", "windshield", "vlt", "rule 100")),
    ("Number Plates", "number-plates", ("hsrp", "number plate", "fancy plate", "registration plate", "fuel sticker", "rule 50")),
    ("Vehicle Modifications", "vehicle-modifications", ("exhaust", "silencer", "horn", "pressure horn", "headlight", "led", "suspension", "tyre", "modified", "modification")),
    ("Driving Violations", "driving-violations", ("wrong side", "wrong way", "rash driving", "overspeed", "overspeeding", "speed", "drunk", "drink and drive", "alcohol", "daaru", "sharab", "galat side", "183", "184", "185")),
    ("Parking", "parking", ("parking", "no parking", "footpath", "towing", "tow away", "clamping", "122", "127", "177a")),
    ("Traffic Signals", "traffic-signals", ("red light", "signal", "signal jump", "u-turn", "u turn", "lane", "lal batti", "179")),
    ("Vehicle Documents", "vehicle-documents", ("licence", "license", "dl", "rc", "bina rc", "section 192", "section 181", "section 196", "insurance", "digilocker", "mparivahan")),
    ("Pollution", "pollution", ("smoke", "emission", "noise", "pollution", "puc", "cmvr 115", "rule 115", "190")),
    ("Motorcycle Rules", "motorcycle-rules", ("triple riding", "triple seat", "teen sawari", "motorcycle", "bike", "two wheeler", "194c")),
    ("Car Rules", "car-rules", ("seat belt", "seatbelt", "car", "four wheeler", "194b")),
    ("Commercial Vehicles", "commercial-vehicles", ("commercial", "truck", "bus", "overload", "overloading", "extra tonne", "excess passengers", "fitness certificate", "goods vehicle", "permit", "section 194")),
    ("Road Safety", "road-safety", ("mobile", "phone", "overtaking", "racing", "street racing", "section 189", "ambulance", "emergency vehicle", "194e", "194f", "good samaritan", "juvenile driving", "minor drives", "199a", "134a")),
    ("Other Violations", "other-violations", ("hit and run", "accident duty", "section 134", "section 187", "traffic obstruction")),
]

INDIAN_LAW_RULES: list[tuple[str, str, tuple[str, ...]]] = [
    ("Criminal Laws", "criminal_laws", ("bns", "ipc", "murder", "hatya", "302", "attempt to murder", "307", "organised crime", "snatching", "chain snatching", "robbery", "loot", "ndps", "drugs", "arms act", "theft", "chori", "cheating", "420", "defamation", "intimidation", "threatening", "threat", "blackmail", "beating", "assault", "dhamki", "negligence", "accident death", "criminal", "stalking", "rape", "balatkar", "section 281", "section 106", "section 103", "section 109", "section 111", "section 115", "section 117", "section 64", "section 74", "section 78", "section 303", "section 304", "section 309", "section 316", "section 318", "section 351", "section 356", "section 85")),
    ("Women's Rights", "womens_rights", ("domestic violence", "domestic abuse", "husband beating", "gharelu hinsa", "dowry", "dahej", "posh", "harassment", "women", "stridhan", "pwdva")),
    ("Men's Rights", "mens_rights", ("men's rights", "false fir", "498a", "arnesh kumar", "quash fir", "482 crpc", "bnss 528", "maintenance", "alimony", "arrest safeguard")),
    ("Children's Rights", "childrens_rights", ("child", "pocso", "juvenile justice", "child marriage", "bal vivah", "child labour", "bal majdoori", "cwc", "jjb")),
    ("Consumer Protection Laws", "consumer_laws", ("consumer", "defective", "defective product", "fake product", "online delivery", "expired food", "adulteration", "refund", "ecommerce", "e-commerce", "service deficiency", "consumer complaint", "fssai", "legal metrology", "mrp", "above mrp", "overcharging")),
    ("Property & Land Laws", "property_laws", ("property sale", "registry", "registration act", "rera", "builder delay", "flat possession", "kabza", "illegal possession", "specific relief", "ancestral property", "hindu succession", "coparcenary", "land acquisition", "solatium", "rfctlarr", "tenant", "kirayedar", "landlord", "makan malik", "lease notice", "security deposit", "rent", "eviction", "zameen")),
    ("Cybercrime & IT Laws", "cyber_laws", ("cyber", "dpdp", "dpdpa", "data protection", "data breach", "66c", "66d", "66e", "66f", "67a", "67b", "csam", "section 79", "hack", "hacked", "hacking", "phishing", "online fraud", "online scam", "online thagi", "identity theft", "impersonation", "fake profile", "instagram", "social media", "blackmail", "digital arrest", "fake police call", "deepfake", "sextortion", "private image", "took my photo", "password", "it act", "privacy", "otp scam", "otp fraud", "1930")),
    ("Constitutional Rights", "constitutional_laws", ("constitution", "article 14", "article 19", "article 21", "article 22", "article 32", "article 226", "fundamental right", "writ", "habeas corpus", "mandamus")),
    ("Employment & Labour Laws", "employment_laws", ("salary", "unpaid salary", "salary delay", "salary not paid", "not paying salary", "wages", "payment of wages", "code on wages", "gratuity", "maternity leave", "26 weeks", "5 years", "pf", "epf", "epfo", "termination", "wrongful termination", "fired", "boss", "sacked", "laid off", "labour", "employment")),
    ("Banking & Financial Laws", "banking_laws", ("cheque bounce", "cheque", "section 138", "sarfaesi", "npa", "rbi ombudsman", "integrated ombudsman", "14448", "bank", "atm", "failed transaction", "cash not dispensed", "auto reversal", "t+5", "t+1", "upi failed", "wrong upi", "accidental payment", "utr", "imps", "neft", "credit card", "debit card", "unsolicited card", "zero liability", "unauthorized transaction", "unauthorised transaction", "dicgc", "deposit insurance", "5 lakh", "property documents", "property papers", "loan closed", "loan default", "cibil", "credit score", "credit report", "loan", "rbi", "upi fraud", "ni act", "drt")),
    ("Marriage & Divorce Laws", "family_laws", ("marriage", "divorce", "mutual consent", "13b", "special marriage", "court marriage", "hindu marriage", "triple talaq", "talaq", "senior citizen", "parents maintenance", "gift deed", "section 23")),
    ("Education Laws", "education_laws", ("education", "rte", "capitation fee", "school admission", "ews", "ragging", "anti ragging", "college ragging", "1800-180-5522", "ugc", "marksheet", "withholding marksheet", "original certificate", "degree", "e-samadhaan", "college", "university")),
    ("Intellectual Property Laws", "intellectual_property", ("copyright", "trademark", "patent", "piracy", "intellectual property", "section 63")),
    ("Business & Corporate Laws", "corporate_laws", ("companies act", "director duty", "csr", "msme", "45 days", "udyam", "llp", "contract breach", "startup", "competition act")),
    ("Taxation Laws", "taxation_laws", ("income tax", "itr", "234f", "gst", "cgst", "tds", "taxation")),
    ("Environmental Laws", "environmental_laws", ("environment", "ngt", "spcb", "cpcb", "epa 1986", "wildlife", "waste", "noise pollution", "loud music", "loudspeaker")),
    ("Medical & Healthcare Laws", "medical_laws", ("medical negligence", "hospital", "doctor", "jacob mathew", "mtp", "abortion", "24 weeks", "mental healthcare", "pcpndt", "patient rights")),
    ("Agricultural Laws", "agricultural_laws", ("farmer", "agriculture", "ppvfr", "seed rights", "msp", "apmc", "crop", "kisan", "forest rights")),
    ("Police & Legal Procedures", "legal_procedures", ("fir", "zero fir", "efir", "e-fir", "bail", "jamanat", "anticipatory bail", "bnss 482", "crpc 438", "dk basu", "lok adalat", "nalsa", "free legal aid", "lawyer", "advocate", "jail", "prison", "arrest", "giraftar", "police", "bnss", "crpc", "bsa", "electronic evidence", "whatsapp proof", "65b", "magistrate", "24 hours")),
    ("Government & Public Services", "government_services", ("rti", "right to information", "pio", "cpio", "cic", "public authority", "lokpal", "lokayukta", "rpwd", "disability quota", "divyang")),
]

STATE_KEYWORDS: dict[str, str] = {
    "delhi": "Delhi",
    "maharashtra": "Maharashtra",
    "mumbai": "Maharashtra",
    "pune": "Maharashtra",
    "karnataka": "Karnataka",
    "bengaluru": "Karnataka",
    "bangalore": "Karnataka",
    "tamil nadu": "Tamil Nadu",
    "chennai": "Tamil Nadu",
    "uttar pradesh": "Uttar Pradesh",
    "noida": "Uttar Pradesh",
    "lucknow": "Uttar Pradesh",
    "gujarat": "Gujarat",
    "rajasthan": "Rajasthan",
    "west bengal": "West Bengal",
    "kolkata": "West Bengal",
    "telangana": "Telangana",
    "hyderabad": "Telangana",
    "kerala": "Kerala",
    "haryana": "Haryana",
    "gurugram": "Haryana",
    "punjab": "Punjab",
}


_STATE_COMPILED: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])"), state_name)
    for kw, state_name in STATE_KEYWORDS.items()
)
_TRAFFIC_COMPILED: tuple[tuple[str, str, tuple[re.Pattern[str], ...]], ...] = tuple(
    (
        name,
        slug,
        tuple(re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])") for kw in kws),
    )
    for name, slug, kws in TRAFFIC_CATEGORY_RULES
)
_INDIAN_COMPILED: tuple[tuple[str, str, tuple[re.Pattern[str], ...]], ...] = tuple(
    (
        name,
        slug,
        tuple(re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])") for kw in kws),
    )
    for name, slug, kws in INDIAN_LAW_RULES
)
_TWO_WHEELER_RE = re.compile(
    r"(?<![a-z0-9])(?:bike|motorcycle|scooter|two wheeler|two-wheeler|helmet|triple riding|teen sawari)(?![a-z0-9])"
)
_FOUR_WHEELER_RE = re.compile(
    r"(?<![a-z0-9])(?:car|four wheeler|four-wheeler|seat belt|seatbelt|black film|tinted)(?![a-z0-9])"
)
_COMMERCIAL_RE = re.compile(
    r"(?<![a-z0-9])(?:truck|bus|commercial|transport|permit)(?![a-z0-9])"
)


class LegalQueryClassifier:
    """Pre-compiled rule + keyword classifier for fast, transparent LowZAI routing."""

    def classify(self, query: str) -> QueryClassification:
        lowered = normalize_typos(query.lower())

        jurisdiction = "India"
        for pattern, state_name in _STATE_COMPILED:
            if pattern.search(lowered):
                jurisdiction = state_name
                break

        vehicle_type: str | None = None
        if _TWO_WHEELER_RE.search(lowered):
            vehicle_type = "Two-Wheeler"
        elif _FOUR_WHEELER_RE.search(lowered):
            vehicle_type = "Four-Wheeler"
        elif _COMMERCIAL_RE.search(lowered):
            vehicle_type = "Commercial"

        traffic_matches = self._ranked_matches(lowered, _TRAFFIC_COMPILED)
        indian_matches = self._ranked_matches(lowered, _INDIAN_COMPILED)

        best_traffic = traffic_matches[0] if traffic_matches else ("", "", 0)
        best_indian = indian_matches[0] if indian_matches else ("", "", 0)
        cross_module = best_traffic[2] > 0 and best_indian[2] > 0

        if best_traffic[2] > 0 and best_traffic[2] >= best_indian[2]:
            secondary = [m[0] for m in traffic_matches[1:2]] + [m[0] for m in indian_matches[:2]]
            return QueryClassification(
                module="traffic_law",
                category=best_traffic[0],
                category_slug=best_traffic[1],
                jurisdiction=jurisdiction,
                vehicle_type=vehicle_type,
                confidence=min(0.95, 0.55 + 0.15 * best_traffic[2]),
                secondary_categories=secondary,
                cross_module=cross_module,
            )

        if best_indian[2] > 0:
            secondary = [m[0] for m in indian_matches[1:2]] + [m[0] for m in traffic_matches[:2]]
            return QueryClassification(
                module="indian_law",
                category=best_indian[0],
                category_slug=best_indian[1],
                jurisdiction=jurisdiction,
                vehicle_type=None,
                confidence=min(0.95, 0.55 + 0.15 * best_indian[2]),
                secondary_categories=secondary,
                cross_module=cross_module,
            )

        return QueryClassification(
            module="general",
            category="General Indian Law",
            category_slug="",
            jurisdiction=jurisdiction,
            vehicle_type=vehicle_type,
            confidence=0.35,
        )

    @staticmethod
    def _ranked_matches(
        lowered_query: str,
        rules: tuple[tuple[str, str, tuple[re.Pattern[str], ...]], ...],
    ) -> list[tuple[str, str, int]]:
        matched: list[tuple[str, str, int]] = []
        for name, slug, patterns in rules:
            hits = sum(1 for pat in patterns if pat.search(lowered_query))
            if hits > 0:
                matched.append((name, slug, hits))
        matched.sort(key=lambda item: item[2], reverse=True)
        return matched
