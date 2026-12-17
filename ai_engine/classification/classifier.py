"""Classify citizen legal queries into LowZAI modules, categories, vehicle types, and jurisdictions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class QueryClassification:
    """Detected legal domain and filtering hints for a user question."""

    module: str
    category: str
    category_slug: str
    jurisdiction: str
    vehicle_type: str | None
    confidence: float


TRAFFIC_CATEGORY_RULES: list[tuple[str, str, tuple[str, ...]]] = [
    ("Helmet & Safety", "helmet-safety", ("helmet", "headgear", "pillion", "bina helmet", "turban")),
    ("Glass & Visibility", "glass-visibility", ("black film", "tinted", "sun control", "curtain", "kaali film", "kali film", "windshield", "vlt")),
    ("Number Plates", "number-plates", ("hsrp", "number plate", "fancy plate", "registration plate", "fuel sticker")),
    ("Vehicle Modifications", "vehicle-modifications", ("exhaust", "silencer", "horn", "headlight", "led", "suspension", "tyre", "modified", "modification")),
    ("Driving Violations", "driving-violations", ("wrong side", "rash driving", "overspeed", "speed", "drunk", "alcohol", "daaru", "sharab", "galat side")),
    ("Traffic Signals", "traffic-signals", ("red light", "signal", "u-turn", "u turn", "lane", "lal batti")),
    ("Vehicle Documents", "vehicle-documents", ("licence", "license", "dl", "rc", "insurance", "puc", "permit", "digilocker", "mparivahan")),
    ("Parking", "parking", ("parking", "no parking", "footpath", "towing")),
    ("Pollution", "pollution", ("smoke", "emission", "noise", "pollution", "puc")),
    ("Motorcycle Rules", "motorcycle-rules", ("triple riding", "teen sawari", "motorcycle", "bike", "two wheeler")),
    ("Car Rules", "car-rules", ("seat belt", "seatbelt", "car", "four wheeler")),
    ("Commercial Vehicles", "commercial-vehicles", ("commercial", "truck", "overload", "fitness certificate", "goods vehicle", "permit")),
    ("Road Safety", "road-safety", ("mobile", "phone", "overtaking", "racing", "ambulance", "emergency vehicle")),
]

INDIAN_LAW_RULES: list[tuple[str, str, tuple[str, ...]]] = [
    ("Criminal Laws", "criminal_laws", ("bns", "ipc", "murder", "theft", "assault", "negligence", "criminal", "death by negligence", "section 281", "section 106")),
    ("Women's Rights", "womens_rights", ("domestic violence", "dowry", "dahej", "posh", "harassment", "women", "stridhan", "pwdva")),
    ("Men's Rights", "mens_rights", ("men's rights", "false case", "alimony", "custody", "maintenance")),
    ("Children's Rights", "childrens_rights", ("child", "pocso", "juvenile", "minor", "school")),
    ("Consumer Protection Laws", "consumer_laws", ("consumer", "defective", "refund", "ecommerce", "e-commerce", "service deficiency", "complaint")),
    ("Property & Land Laws", "property_laws", ("property", "land", "tenant", "rent", "succession", "inheritance", "registry")),
    ("Cybercrime & IT Laws", "cyber_laws", ("cyber", "hack", "phishing", "online fraud", "identity theft", "impersonation", "it act", "privacy", "otp scam")),
    ("Constitutional Rights", "constitutional_laws", ("constitution", "article 21", "article 22", "article 14", "article 19", "fundamental right", "writ", "habeas corpus")),
    ("Employment & Labour Laws", "employment_laws", ("salary", "wages", "pf", "gratuity", "termination", "labour", "employment")),
    ("Banking & Financial Laws", "banking_laws", ("cheque bounce", "section 138", "bank", "loan", "rbi", "upi", "ni act")),
    ("Marriage & Divorce Laws", "family_laws", ("marriage", "divorce", "mutual consent", "13b", "alimony", "hindu marriage")),
    ("Education Laws", "education_laws", ("education", "rte", "ragging", "college", "university", "fee")),
    ("Intellectual Property Laws", "intellectual_property", ("copyright", "trademark", "patent", "piracy", "ipr")),
    ("Business & Corporate Laws", "corporate_laws", ("company", "companies act", "llp", "director", "startup", "msme", "contract")),
    ("Taxation Laws", "taxation_laws", ("tax", "gst", "income tax", "tds", "itr")),
    ("Environmental Laws", "environmental_laws", ("environment", "ngt", "spcb", "cpcb", "epa 1986", "waste")),
    ("Medical & Healthcare Laws", "medical_laws", ("medical", "hospital", "doctor", "negligence", "patient")),
    ("Agricultural Laws", "agricultural_laws", ("farmer", "agriculture", "msp", "apmc", "crop")),
    ("Police & Legal Procedures", "legal_procedures", ("fir", "zero fir", "efir", "e-fir", "bail", "arrest", "police", "bnss", "crpc", "magistrate", "24 hours")),
    ("Government & Public Services", "government_services", ("rti", "right to information", "pio", "cpio", "cic", "passport", "aadhaar", "pension")),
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


class LegalQueryClassifier:
    """Rule + keyword classifier for fast, transparent LowZAI routing."""

    def classify(self, query: str) -> QueryClassification:
        lowered = query.lower()

        jurisdiction = "India"
        for kw, state_name in STATE_KEYWORDS.items():
            if kw in lowered:
                jurisdiction = state_name
                break

        vehicle_type: str | None = None
        if any(w in lowered for w in ("bike", "motorcycle", "scooter", "two wheeler", "two-wheeler", "helmet", "triple riding", "teen sawari")):
            vehicle_type = "Two-Wheeler"
        elif any(w in lowered for w in ("car", "four wheeler", "four-wheeler", "seat belt", "seatbelt", "black film", "tinted")):
            vehicle_type = "Four-Wheeler"
        elif any(w in lowered for w in ("truck", "bus", "commercial", "transport", "permit")):
            vehicle_type = "Commercial"

        best_traffic = self._best_match(lowered, TRAFFIC_CATEGORY_RULES)
        best_indian = self._best_match(lowered, INDIAN_LAW_RULES)

        if best_traffic[2] > 0 and best_traffic[2] >= best_indian[2]:
            return QueryClassification(
                module="traffic_law",
                category=best_traffic[0],
                category_slug=best_traffic[1],
                jurisdiction=jurisdiction,
                vehicle_type=vehicle_type,
                confidence=min(0.95, 0.55 + 0.15 * best_traffic[2]),
            )

        if best_indian[2] > 0:
            return QueryClassification(
                module="indian_law",
                category=best_indian[0],
                category_slug=best_indian[1],
                jurisdiction=jurisdiction,
                vehicle_type=None,
                confidence=min(0.95, 0.55 + 0.15 * best_indian[2]),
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
    def _best_match(
        lowered_query: str,
        rules: list[tuple[str, str, tuple[str, ...]]],
    ) -> tuple[str, str, int]:
        best_name, best_slug, best_hits = "", "", 0
        for name, slug, keywords in rules:
            hits = sum(1 for kw in keywords if kw in lowered_query)
            if hits > best_hits:
                best_name, best_slug, best_hits = name, slug, hits
        return best_name, best_slug, best_hits
