"""General side-by-side comparison builder for LowZAI legal difference queries."""

from __future__ import annotations

import re
from typing import Any

from ai_engine.retrieval.retriever import RetrievalResult

# Verified statutory distinctions for classic same-record Indian law pairs.
# Keyed by frozenset of canonical aliases so "A vs B" and "B vs A" both match.
_CURATED_PAIRS: list[tuple[frozenset[str], frozenset[str], str, str, list[tuple[str, str, str]], str]] = [
    (
        frozenset({"fir", "regular fir", "normal fir", "standard fir"}),
        frozenset({"zero fir", "0 fir"}),
        "FIR (Regular FIR)",
        "Zero FIR",
        [
            ("Governing Law", "BNSS, 2023 — Section 173 (formerly CrPC Section 154)", "BNSS, 2023 — Section 173 (statutory recognition from 1 July 2024)"),
            ("Where It Is Filed", "Filed at the police station that has territorial jurisdiction over where the crime occurred", "Can be filed at ANY police station in India, regardless of where the crime occurred"),
            ("FIR Serial Number", "Assigned a regular FIR number immediately by the jurisdictional police station", "Registered initially with serial number '0' (Zero) before transfer"),
            ("Transfer Step", "No transfer needed — investigation starts at the same station", "Police must forward it to the jurisdictional police station for investigation"),
            ("Can Police Refuse?", "No, if the complaint discloses a cognizable offence", "No — refusal can be escalated to the SP or Magistrate under BNSS"),
            ("Copy to Informant", "Free copy must be given to the informant", "Free copy must be given to the informant"),
        ],
        "A **regular FIR** must be registered at the police station having jurisdiction over the crime scene, whereas a **Zero FIR** can be lodged at **any police station** in India and is then transferred to the jurisdictional station.",
    ),
    (
        frozenset({"fir", "regular fir", "normal fir"}),
        frozenset({"efir", "e-fir", "e fir", "electronic fir", "online fir"}),
        "FIR (In-Person)",
        "e-FIR (Electronic FIR)",
        [
            ("Governing Law", "BNSS, 2023 — Section 173", "BNSS, 2023 — Section 173(1)(ii)"),
            ("Mode of Filing", "Oral or written directly at the police station", "Submitted electronically through official police portal/communication"),
            ("Signature Requirement", "Signed on record at the time of registration", "Must be **signed by the informant within 3 days** to take formal effect"),
            ("Copy to Informant", "Free copy provided to the informant", "Free copy provided to the informant"),
        ],
        "A regular **FIR** is recorded and signed directly at the police station, while an **e-FIR** is submitted electronically and must be signed by the informant **within 3 days**.",
    ),
    (
        frozenset({"zero fir", "0 fir"}),
        frozenset({"efir", "e-fir", "e fir", "electronic fir", "online fir"}),
        "Zero FIR",
        "e-FIR",
        [
            ("Governing Law", "BNSS, 2023 — Section 173", "BNSS, 2023 — Section 173(1)(ii)"),
            ("Core Purpose", "Removes territorial jurisdiction barrier — file at any police station", "Allows electronic/online initiation of a cognizable offence report"),
            ("Key Procedure", "Registered with number '0', then transferred to jurisdictional station", "Submitted electronically; informant must **sign within 3 days**"),
            ("Copy to Informant", "Free copy must be given to the informant", "Free copy must be given to the informant"),
        ],
        "**Zero FIR** removes the police-station jurisdiction restriction, whereas **e-FIR** lets citizens submit the report electronically (requiring signature within **3 days**).",
    ),
    (
        frozenset({"article 32", "art 32"}),
        frozenset({"article 226", "art 226"}),
        "Article 32 (Supreme Court Writ)",
        "Article 226 (High Court Writ)",
        [
            ("Court", "Supreme Court of India", "High Courts of States/UTs"),
            ("Nature of Right", "Itself a **Fundamental Right** under Part III of the Constitution", "Constitutional **discretionary power** (not itself a Fundamental Right)"),
            ("Scope of Writs", "Only for enforcement of **Fundamental Rights**", "Wider: **Fundamental Rights** as well as **other legal rights** ('for any other purpose')"),
            ("Jurisdiction", "Pan-India jurisdiction", "Within the High Court's territorial jurisdiction"),
        ],
        "**Article 32** approaches the **Supreme Court** strictly for Fundamental Rights, whereas **Article 226** approaches a **High Court** and covers both Fundamental Rights and other legal rights.",
    ),
    (
        frozenset({"ipc", "old ipc"}),
        frozenset({"bns", "new bns"}),
        "IPC, 1860 (Legacy)",
        "BNS, 2023 (Current Law)",
        [
            ("Status", "Repealed / replaced effective **1 July 2024**", "In force across India from **1 July 2024**"),
            ("Purpose", "Legacy substantive criminal code defining offences & punishments", "Updated substantive criminal code defining offences & punishments"),
            ("Key Changes", "Old section numbers (e.g., 302 murder, 420 cheating, 379 theft, 498A cruelty)", "Re-numbered & updated (e.g., 103 murder, 318 cheating, 303 theft, 85 cruelty; new snatching Sec 304; community service options)"),
        ],
        "**BNS, 2023** replaced the **IPC, 1860** from **1 July 2024**, introducing updated section numbers, new offences like snatching (Section 304), and modern penalties including community service.",
    ),
    (
        frozenset({"crpc", "old crpc"}),
        frozenset({"bnss", "new bnss"}),
        "CrPC, 1973 (Legacy)",
        "BNSS, 2023 (Current Law)",
        [
            ("Status", "Repealed / replaced effective **1 July 2024**", "In force across India from **1 July 2024**"),
            ("Purpose", "Legacy criminal procedure code (FIR, arrest, bail, trial)", "Updated criminal procedure code (FIR, Zero FIR, e-FIR, arrest, bail, trial)"),
            ("Notable Section Map", "FIR Sec 154 · Maintenance Sec 125 · Anticipatory Bail Sec 438 · Quashing Sec 482", "FIR/Zero FIR Sec 173 · Maintenance Sec 144 · Anticipatory Bail Sec 482 · Quashing Sec 528"),
        ],
        "**BNSS, 2023** replaced **CrPC, 1973** from **1 July 2024**, formally codifying Zero FIR and e-FIR (Section 173) and updating key section numbers (note: **Section 482** changed from quashing to anticipatory bail).",
    ),
    (
        frozenset({"iea", "indian evidence act", "evidence act", "65b", "section 65b"}),
        frozenset({"bsa", "bharatiya sakshya adhiniyam", "bsa 63", "section 63 bsa"}),
        "Indian Evidence Act, 1872 (Legacy)",
        "BSA, 2023 (Current Law)",
        [
            ("Status", "Repealed / replaced effective **1 July 2024**", "In force across India from **1 July 2024**"),
            ("Electronic Evidence", "Section 65B certificate framework", "**Section 63** electronic/digital records admissibility framework"),
            ("Scope", "Traditional & legacy electronic evidence rules", "Modernized for WhatsApp chats, emails, server logs, CCTV, and digital records"),
        ],
        "**BSA, 2023** replaced the **Indian Evidence Act, 1872** from **1 July 2024**; electronic evidence certificates now fall under **Section 63 BSA** instead of Section 65B IEA.",
    ),
    (
        frozenset({"crpc 482", "section 482 crpc", "482 crpc"}),
        frozenset({"bnss 482", "section 482 bnss", "482 bnss"}),
        "CrPC Section 482 (Old)",
        "BNSS Section 482 (New)",
        [
            ("Act Status", "Old law — replaced on **1 July 2024**", "Current law — in force from **1 July 2024**"),
            ("What It Covers", "**Inherent powers of High Court** (e.g., quashing false FIRs)", "**Anticipatory bail** (pre-arrest bail)"),
            ("Equivalent Pair", "Now **BNSS Section 528**", "Formerly **CrPC Section 438**"),
        ],
        "Be careful with the number **482**: old **CrPC 482** was High Court inherent/quashing power (now **BNSS 528**), whereas new **BNSS 482** is **anticipatory bail** (formerly **CrPC 438**).",
    ),
    (
        frozenset({"theft", "chori", "section 303", "bns 303"}),
        frozenset({"snatching", "chain snatching", "section 304", "bns 304"}),
        "Theft (BNS Sec 303)",
        "Snatching (BNS Sec 304)",
        [
            ("BNS Section", "Section 303 (formerly IPC 379)", "**Section 304** (newly introduced distinct offence under BNS)"),
            ("How It Happens", "Dishonestly taking movable property **without consent**", "Sudden, quick, or forcible grabbing of property (like a chain/mobile) from a person"),
            ("Key Distinction", "May happen stealthily without direct physical grab from the victim", "Involves sudden/forcible physical snatching from the victim's possession"),
        ],
        "**Theft (Section 303)** is dishonest taking of property without consent (often stealthy), while **Snatching (Section 304)** is a new distinct BNS offence for suddenly or forcibly grabbing items like a phone or chain.",
    ),
    (
        frozenset({"theft", "chori", "section 303", "bns 303"}),
        frozenset({"robbery", "loot", "section 309", "bns 309"}),
        "Theft (BNS Sec 303)",
        "Robbery (BNS Sec 309)",
        [
            ("BNS Section", "Section 303 (formerly IPC 379)", "Section 309 (formerly IPC 390/392)"),
            ("Use of Force / Fear", "No violence, death/hurt threat, or wrongful restraint", "Includes **theft or extortion accompanied by death, hurt, wrongful restraint, or fear thereof**"),
            ("Severity", "Lower punishment than robbery (includes community service for minor first-time cases)", "Graver offence with stricter imprisonment penalties"),
        ],
        "**Robbery (Section 309)** is aggravated theft/extortion involving violence, hurt, wrongful restraint, or immediate fear of harm, unlike ordinary **theft (Section 303)**.",
    ),
    (
        frozenset({"snatching", "chain snatching", "section 304", "bns 304"}),
        frozenset({"robbery", "loot", "section 309", "bns 309"}),
        "Snatching (BNS Sec 304)",
        "Robbery (BNS Sec 309)",
        [
            ("BNS Section", "Section 304 (new BNS offence)", "Section 309 (formerly IPC 390/392)"),
            ("Core Element", "Sudden/quick/forcible grab of movable property from a person", "Theft/extortion causing or putting the victim in fear of death, hurt, or wrongful restraint"),
            ("Severity", "Intermediate distinct offence between theft and robbery", "More serious offence carrying heavier imprisonment"),
        ],
        "**Snatching (Section 304)** covers sudden/forcible grabbing without necessarily crossing into full **Robbery (Section 309)** (which involves hurt, restraint, or threat of death/harm).",
    ),
    (
        frozenset({"murder", "hatya", "section 103", "bns 103"}),
        frozenset({"attempt to murder", "section 109", "bns 109"}),
        "Murder (BNS Sec 103)",
        "Attempt to Murder (BNS Sec 109)",
        [
            ("BNS Section", "Section 103 (formerly IPC 302)", "Section 109 (formerly IPC 307)"),
            ("Outcome", "Victim **dies** as a result of the act", "Act done with intent/knowledge to cause murder, even though **victim survives**"),
            ("Core Legal Focus", "Completed offence of culpable homicide amounting to murder", "Intention + overt act capable of causing death"),
        ],
        "**Murder (Section 103)** applies when the victim dies; **Attempt to Murder (Section 109)** applies when an act is done with intent/knowledge to kill but death does not occur.",
    ),
    (
        frozenset({"gratuity", "gratuity act"}),
        frozenset({"maternity", "maternity leave", "maternity benefit"}),
        "Gratuity (Payment of Gratuity Act, 1972)",
        "Maternity Benefit (Maternity Benefit Act, 1961)",
        [
            ("Governing Section", "Section 4(1)", "Section 5(3) (amended 2017)"),
            ("Who Qualifies", "Employees completing **5 years** of continuous service (waived on death/disablement)", "Eligible women employees (up to 2 surviving children for 26-week slab)"),
            ("Benefit", "Statutory lump-sum exit/retirement benefit", "**26 weeks** paid maternity leave (12 weeks for third/subsequent child)"),
        ],
        "**Gratuity** is a long-service benefit payable after **5 years** (on exit/retirement/death), while **Maternity Benefit** provides **26 weeks of paid leave** for eligible women employees.",
    ),
    (
        frozenset({"hurt", "simple hurt", "section 115", "bns 115"}),
        frozenset({"grievous hurt", "section 117", "bns 117"}),
        "Voluntarily Causing Hurt (BNS Sec 115)",
        "Grievous Hurt (BNS Sec 117)",
        [
            ("BNS Section", "Section 115 (formerly IPC 323)", "Section 117 (formerly IPC 325)"),
            ("Nature of Injury", "Bodily pain, disease, or infirmity of a less severe nature", "Serious listed injuries (e.g., fracture, permanent impairment, severe endangerment)"),
            ("Severity", "Lower punishment than grievous hurt", "Higher imprisonment and fine"),
        ],
        "**Hurt (Section 115)** covers ordinary bodily pain/minor injury, whereas **Grievous Hurt (Section 117)** covers serious statutory injuries carrying harsher punishment.",
    ),
    (
        frozenset({"driving licence", "driving license", "licence", "license", "dl", "section 181"}),
        frozenset({"insurance", "section 196"}),
        "Driving Licence (MV Act Sec 181)",
        "Motor Insurance (MV Act Sec 196)",
        [
            ("Governing Section", "Section 181", "Section 196"),
            ("What It Covers", "Authorizes the **driver** to drive that class of vehicle", "Provides mandatory **third-party financial cover** for the vehicle"),
            ("Digital Copy", "Accepted via DigiLocker / mParivahan", "Accepted via DigiLocker / mParivahan"),
        ],
        "**Driving Licence (Section 181)** proves the driver is legally authorized to drive, while **Insurance (Section 196)** covers mandatory vehicle third-party liability.",
    ),
    (
        frozenset({"rc", "registration certificate", "section 192"}),
        frozenset({"puc", "pollution certificate", "pollution under control", "cmvr rule 115"}),
        "Registration Certificate / RC (MV Act Sec 192)",
        "PUC Certificate (CMVR Rule 115 / Sec 190(2))",
        [
            ("Governing Law", "Motor Vehicles Act — Section 192 (read with Sec 39)", "CMVR Rule 115 & MV Act Section 190(2)"),
            ("What It Proves", "Vehicle is legally **registered** with the RTO", "Vehicle meets prescribed **air emission standards**"),
            ("Digital Copy", "Valid in DigiLocker / mParivahan", "Valid in DigiLocker / mParivahan"),
        ],
        "**RC (Section 192)** proves lawful RTO vehicle registration, whereas **PUC (CMVR Rule 115)** certifies emission compliance.",
    ),
    (
        frozenset({"legal metrology", "mrp", "above mrp"}),
        frozenset({"fssai", "food safety", "food safety act"}),
        "Legal Metrology Act, 2009",
        "Food Safety & Standards Act, 2006 (FSSAI)",
        [
            ("Core Focus", "Accurate **weights, measures, net quantity, and MRP** on packaged goods", "**Food safety standards**, licensing, storage, and adulteration prevention"),
            ("Enforcing Authority", "State Legal Metrology Departments", "FSSAI & State Food Safety Commissioners"),
            ("Penalty Scope", "Fines/compounding for short weight or overcharging above MRP", "Fines, licence suspension, and prosecution/imprisonment for unsafe food"),
        ],
        "**Legal Metrology** governs accurate weights, measures, and MRP on packages, while **FSSAI** regulates food quality, safety, and adulteration.",
    ),
    (
        frozenset({"atm", "atm failed", "failed atm", "atm transaction", "atm failed transaction"}),
        frozenset({"upi", "upi failed", "failed upi", "upi transaction", "upi failed transaction"}),
        "Failed ATM Transaction (RBI TAT)",
        "Failed UPI Transaction (RBI TAT)",
        [
            ("Governing Circular", "RBI DPSS.CO.PD No.629/2019-20", "RBI DPSS.CO.PD No.629/2019-20"),
            ("Auto-Reversal Limit", "**T + 5 calendar days** (cash not dispensed, account debited)", "**T + 1 day** for P2P (person-to-person); **T + 5 days** for merchant/P2M"),
            ("Delay Compensation", "**₹100 per day** automatic (*suo motu*) credit beyond T+5", "**₹100 per day** automatic (*suo motu*) credit beyond T+1 / T+5"),
            ("Escalation", "Bank Nodal Officer → RBI Ombudsman (cms.rbi.org.in / 14448)", "Bank Nodal Officer → RBI Ombudsman (cms.rbi.org.in / 14448)"),
        ],
        "Both carry an automatic **₹100/day** delay compensation from the bank, but failed **ATM** withdrawals allow **T+5 days** while failed **UPI (P2P)** transfers allow only **T+1 day** (merchant P2M: T+5 days).",
    ),
]


def _norm_label(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip()).replace("license", "licence")


def find_curated_comparison(
    side_a: str,
    side_b: str,
) -> tuple[str, str, list[tuple[str, str, str]], str] | None:
    """Match a comparison pair against verified statutory distinctions."""
    na = _norm_label(side_a)
    nb = _norm_label(side_b)
    for group_1, group_2, label_1, label_2, rows, takeaway in _CURATED_PAIRS:
        if na in group_1 and nb in group_2:
            return label_1, label_2, rows, takeaway
        if na in group_2 and nb in group_1:
            swapped = [(aspect, val_2, val_1) for aspect, val_1, val_2 in rows]
            return label_2, label_1, swapped, takeaway
    return None


def _short_cell(text: str, max_len: int = 155) -> str:
    cleaned = re.sub(r"\s+", " ", str(text or "")).replace("|", "/").strip()
    if not cleaned:
        return "Not specified in record"
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def _title_side(side: str) -> str:
    s = side.strip()
    if s.isupper() or len(s) <= 4:
        return s.upper()
    return s[:1].upper() + s[1:]


def format_curated_table(
    label_a: str,
    label_b: str,
    rows: list[tuple[str, str, str]],
    takeaway: str,
) -> str:
    lines = [
        f"**Difference: {label_a} vs {label_b}**",
        "",
        f"| Aspect | {label_a} | {label_b} |",
        "| --- | --- | --- |",
    ]
    for aspect, val_a, val_b in rows:
        lines.append(f"| **{aspect}** | {val_a} | {val_b} |")
    lines.append("")
    lines.append(f"**Key Difference:** {takeaway}")
    return "\n".join(lines)


def format_two_doc_comparison(
    side_a: str,
    side_b: str,
    hit_a: RetrievalResult,
    hit_b: RetrievalResult,
) -> str:
    """Build a crisp side-by-side comparison markdown table from two distinct records."""
    ma = hit_a.metadata
    mb = hit_b.metadata
    la = _title_side(side_a)
    lb = _title_side(side_b)

    pen_a = str((ma.get("penalties") or {}).get("first_offense") or "Not specified")
    pen_b = str((mb.get("penalties") or {}).get("first_offense") or "Not specified")
    exc_a = str(ma.get("exceptions") or "").strip()
    exc_b = str(mb.get("exceptions") or "").strip()
    jud_a = "; ".join(ma.get("judgments") or [])
    jud_b = "; ".join(mb.get("judgments") or [])

    rows: list[tuple[str, str, str]] = [
        ("Applicable Law", _short_cell(ma.get("act", ""), 110), _short_cell(mb.get("act", ""), 110)),
        ("Section / Rule", _short_cell(ma.get("section", ""), 95), _short_cell(mb.get("section", ""), 95)),
        ("Category", _short_cell(ma.get("category", ""), 60), _short_cell(mb.get("category", ""), 60)),
        ("What It Covers", _short_cell(ma.get("summary", ""), 160), _short_cell(mb.get("summary", ""), 160)),
        ("Penalty / Effect", _short_cell(pen_a, 140), _short_cell(pen_b, 140)),
    ]
    if exc_a or exc_b:
        rows.append(("Exceptions", _short_cell(exc_a or "None listed", 130), _short_cell(exc_b or "None listed", 130)))
    if jud_a or jud_b:
        rows.append(("Court Ruling", _short_cell(jud_a or "None cited", 120), _short_cell(jud_b or "None cited", 120)))

    same_act = str(ma.get("act", "")).split("(")[0].strip().lower() == str(mb.get("act", "")).split("(")[0].strip().lower()
    if same_act:
        takeaway = (
            f"Both fall under **{str(ma.get('act', '')).split('(')[0].strip()}**, "
            f"but **{la}** is governed by **{ma.get('section')}** while **{lb}** is governed by **{mb.get('section')}** with distinct scope and penalties."
        )
    else:
        takeaway = (
            f"**{la}** falls under **{ma.get('act')} ({ma.get('section')})**, "
            f"whereas **{lb}** falls under **{mb.get('act')} ({mb.get('section')})**."
        )

    return format_curated_table(la, lb, rows, takeaway)


def _extract_matching_clause(text: str, term: str) -> str:
    """Pull the sentence/clause in a legal text most specifically describing `term`."""
    term_l = term.lower().strip()
    words = [w for w in re.findall(r"[a-z0-9]+", term_l) if len(w) >= 2]
    if not words:
        return ""
    clauses = re.split(r"(?<=[.;])\s+", text)
    best_clause = ""
    best_score = 0
    for clause in clauses:
        cl = clause.lower()
        score = 3 if term_l in cl else 0
        score += sum(1 for w in words if re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", cl))
        if score > best_score:
            best_score = score
            best_clause = clause.strip()
    return best_clause if best_score > 0 else ""


def format_same_doc_comparison(
    side_a: str,
    side_b: str,
    hit: RetrievalResult,
) -> str:
    """Extract side-specific clauses from a single combined record when no curated pair exists."""
    meta: dict[str, Any] = hit.metadata
    parts = [
        *[str(s).strip().rstrip(".") for s in (meta.get("subsections") or []) if str(s).strip()],
        str(meta.get("summary") or "").strip(),
        str(meta.get("legal_text") or "").strip(),
    ]
    blob = ". ".join(p for p in parts if p)
    clause_a = _extract_matching_clause(blob, side_a)
    clause_b = _extract_matching_clause(blob, side_b)
    la = _title_side(side_a)
    lb = _title_side(side_b)

    if clause_a or clause_b:
        rows = [
            ("Governing Provision", _short_cell(f"{meta.get('act')} — {meta.get('section')}", 130), _short_cell(f"{meta.get('act')} — {meta.get('section')}", 130)),
            ("What It Covers", _short_cell(clause_a or f"Part of {meta.get('section')}", 170), _short_cell(clause_b or f"Part of {meta.get('section')}", 170)),
            ("Penalty / Effect", _short_cell((meta.get("penalties") or {}).get("first_offense", "Not specified"), 140), _short_cell((meta.get("penalties") or {}).get("first_offense", "Not specified"), 140)),
        ]
        takeaway = (
            f"Both **{la}** and **{lb}** are covered under **{meta.get('act')} — {meta.get('section')}**, "
            "each addressing the distinct statutory rule shown above."
        )
        return format_curated_table(la, lb, rows, takeaway)

    return (
        f"**Comparison: {la} vs {lb}**\n\n"
        f"Both terms relate to **{meta.get('act')} — {meta.get('section')}**:\n"
        f"{meta.get('summary')}\n\n"
        f"For a finer line-by-line statutory distinction between **{la}** and **{lb}**, "
        "check the full text on **India Code (indiacode.nic.in)** or rephrase with the exact section numbers."
    )
