"""Legal text cleaning, section extraction, Hinglish/typo normalization, stemming, and chunking."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ai_engine.document_loader.loader import LegalDocument

# Shared grammatical/conversational stopwords (English + Hinglish fillers).
# Intentionally keeps legal intent terms like "fine", "penalty", "section", "rule", "article".
LEGAL_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "about", "am", "an", "and", "any", "are", "as", "at", "be", "been",
        "being", "by", "can", "could", "did", "do", "does", "for", "from", "get",
        "got", "had", "has", "have", "he", "her", "here", "him", "his", "how",
        "i", "if", "in", "into", "is", "it", "its", "just", "know", "like", "me",
        "more", "my", "need", "no", "not", "of", "on", "or", "our", "please",
        "say", "says", "she", "should", "so", "some", "tell", "than", "that",
        "the", "their", "them", "then", "there", "these", "they", "this", "to",
        "under", "us", "very", "want", "was", "we", "were", "what", "when",
        "where", "which", "who", "why", "will", "with", "would", "you", "your",
        # Hinglish conversational particles
        "batao", "bataiye", "hai", "hain", "ho", "hota", "hoti", "ka", "kab",
        "kaise", "ke", "ki", "kitna", "kitni", "ko", "kya", "kyun", "mein",
        "mera", "mere", "meri", "par", "pe", "se", "wala", "wali",
    }
)

# Common Indian citizen typos / spelling variants (single-token exact replacements)
TYPO_CORRECTION_MAP: dict[str, str] = {
    "helmut": "helmet",
    "helmat": "helmet",
    "helment": "helmet",
    "insurence": "insurance",
    "insuranse": "insurance",
    "insurans": "insurance",
    "license": "licence",
    "licens": "licence",
    "lisence": "licence",
    "lisense": "licence",
    "divorse": "divorce",
    "divorsed": "divorce",
    "divorsees": "divorce",
    "cheq": "cheque",
    "cheqe": "cheque",
    "chalan": "challan",
    "chalaan": "challan",
    "penality": "penalty",
    "penelty": "penalty",
    "advocat": "advocate",
    "polic": "police",
    "accidnt": "accident",
    "axident": "accident",
    "blak": "black",
    "flim": "film",
    "windiow": "window",
    "windos": "windows",
    "securty": "security",
    "compalint": "complaint",
    "complain": "complaint",
    "goverment": "government",
    "govt": "government",
    "marrige": "marriage",
    "marraige": "marriage",
    "maintanance": "maintenance",
    "maintanence": "maintenance",
    "gratuty": "gratuity",
    "gratuaty": "gratuity",
    "maternit": "maternity",
    "cybar": "cyber",
    "drunck": "drunk",
    "drunken": "drunk",
    "overseed": "overspeed",
    "silensor": "silencer",
    "exaust": "exhaust",
    "digiloker": "digilocker",
    "mparivahan": "mparivahan",
    "parivahan": "mparivahan",
    "guilty": "offence",
    "offense": "offence",
    "offenses": "offences",
    "harasment": "harassment",
    "harrasment": "harassment",
    "defamaton": "defamation",
    "propety": "property",
    "propery": "property",
    "tenent": "tenant",
    "salery": "salary",
    "alimony": "alimony",
    "seetbelt": "seatbelt",
    "tinting": "tinted",
    "tints": "tinted",
    "tint": "tinted",
    "blackmale": "blackmail",
    "harrass": "harass",
    "scamer": "scam",
    "froud": "fraud",
    "refud": "refund",
    "noice": "noise",
    "loyer": "lawyer",
    "laweyr": "lawyer",
    "jale": "jail",
    "bale": "bail",
    "acident": "accident",
    "diffrence": "difference",
    "diference": "difference",
    "differnce": "difference",
    "differance": "difference",
    "diffrent": "different",
    "diff": "difference",
    "compair": "compare",
    "comparision": "comparison",
    "eitizen": "citizen",
    "citzen": "citizen",
    "complint": "complaint",
}

# Map common Hindi / Hinglish, synonym & legacy IPC/CrPC/IEA terms to canonical Indian legal search terms
HINGLISH_TERM_MAP: dict[str, str] = {
    "bina helmet": "without helmet protective headgear section 194D",
    "helmet nahi": "without helmet protective headgear section 194D",
    "kaali film": "black film tinted glass window CMVR rule 100",
    "kali film": "black film tinted glass window CMVR rule 100",
    "black film": "black film tinted glass sun control film CMVR rule 100",
    "sun film": "black film tinted glass sun control film CMVR rule 100",
    "tinted glass": "tinted glass black film CMVR rule 100",
    "bina licence": "driving without licence section 181",
    "bina license": "driving without licence section 181",
    "bina insurance": "driving without insurance section 196",
    "bina puc": "without PUC pollution control CMVR rule 115 section 190(2)",
    "puc certificate": "PUC pollution under control CMVR rule 115 section 190(2)",
    "puc": "PUC pollution under control CMVR rule 115 section 190(2)",
    "bina seat belt": "without seatbelt seat belt section 194B",
    "bina seatbelt": "without seatbelt seat belt section 194B",
    "seatbelt nahi": "without seatbelt seat belt section 194B",
    "teen sawari": "triple riding two wheeler overloading section 194C",
    "triple seat": "triple riding two wheeler section 194C",
    "triple riding": "triple riding two wheeler overloading section 194C",
    "daaru": "drunk driving alcohol blood limit section 185",
    "sharab": "drunk driving alcohol blood limit section 185",
    "nasha": "driving under influence drugs alcohol section 185",
    "drink and drive": "drunk driving alcohol blood limit section 185",
    "galat side": "wrong side driving dangerous driving section 184",
    "wrong way": "wrong side driving dangerous driving section 184",
    "lal batti": "red light jumping traffic signal section 184",
    "signal jump": "red light jumping traffic signal section 184",
    "tez chalana": "overspeeding speed limit section 183",
    "over speed": "overspeeding speed limit section 183",
    "challan": "traffic penalty fine motor vehicles act",
    "chalan": "traffic penalty fine motor vehicles act",
    "silencer": "modified exhaust noise pollution section 190(2)",
    "pataka": "modified exhaust silencer noise pollution section 190(2)",
    "loud horn": "pressure horn noise pollution modified vehicle section 190(2)",
    "pressure horn": "pressure horn noise pollution section 190(2)",
    "fancy plate": "fancy number plate HSRP CMVR rule 50",
    "number plate nahi": "missing fancy number plate HSRP CMVR rule 50",
    "minor driving": "juvenile driving guardian liability section 199A 25000",
    "baccha drive": "juvenile driving guardian liability section 199A 25000",
    "hit and run": "hit and run accident duty section 134 187 BNS 106",
    "road accident": "accident duty good samaritan rash driving section 134A 184 BNS 281 106",
    "accident death": "rash driving causing death negligence BNS section 106 281 MV Act 184",
    "towing": "wrong parking vehicle removal section 122 127 177A",
    "gadi tow": "wrong parking vehicle removal towing section 122 127 177A",
    "no parking": "wrong parking section 122 127 177A",
    "dahej": "dowry prohibition act section 3 4",
    "gharelu hinsa": "domestic violence protection residence order PWDVA",
    "police complaint": "FIR Zero FIR e-FIR cognizable offence BNSS section 173",
    "fir nahi likh": "refuse FIR Zero FIR e-FIR BNSS section 173",
    "giraftar": "arrest rights magistrate 24 hours article 22 BNSS section 35",
    "jamanat": "bail anticipatory bail BNSS section 482",
    "chori": "theft BNS section 303",
    "stolen": "theft BNS section 303",
    "robbed": "robbery BNS section 309",
    "snatched": "snatching BNS section 304",
    "dhamki": "criminal intimidation BNS section 351",
    "dhokha": "cheating fraud BNS section 318 cyber personation",
    "online thagi": "cyber fraud online scam phishing IT Act section 66C 66D",
    "otp fraud": "cyber fraud phishing identity theft IT Act section 66C 66D",
    "upi fraud": "cyber fraud online scam IT Act banking rbi ombudsman",
    "hatya": "murder BNS section 103",
    "balatkar": "rape sexual assault BNS section 64",
    "marpeet": "voluntarily causing hurt BNS section 115 117",
    "salary nahi mili": "unpaid salary wages employment labour law",
    "naukri se nikal": "wrongful termination employment labour law gratuity",
    "kirayedar": "tenant lease notice transfer of property act section 106",
    "makan malik": "landlord tenant lease eviction transfer of property act",
    "builder delay": "RERA builder delay flat possession section 18",
    "hospital laparwahi": "medical negligence hospital doctor jacob mathew",
    "guzara bhatta": "maintenance alimony BNSS section 144",
    "talaq": "divorce mutual consent HMA 13B muslim women act",
    "kisan": "farmer agriculture PPVFR seed rights",
    "check bounce": "cheque bounce dishonour section 138 NI Act",
    "498a": "BNS section 85 matrimonial cruelty Arnesh Kumar BNSS 35",
    "420": "BNS section 318 cheating fraud",
    "420 ipc": "BNS section 318 cheating fraud",
    "ipc 420": "BNS section 318 cheating fraud",
    "482 crpc": "BNSS section 528 quash FIR inherent powers",
    "crpc 482": "BNSS section 528 quash FIR inherent powers",
    "bnss 482": "anticipatory bail BNSS section 482",
    "65b": "BSA section 63 electronic evidence certificate",
    "154 crpc": "BNSS section 173 FIR Zero FIR",
    "crpc 154": "BNSS section 173 FIR Zero FIR",
    "125 crpc": "BNSS section 144 maintenance",
    "crpc 125": "BNSS section 144 maintenance",
    "279 ipc": "BNS section 281 rash driving",
    "304a": "BNS section 106 negligence death",
    "304a ipc": "BNS section 106 negligence death",
    "379 ipc": "BNS section 303 theft",
    "375 ipc": "BNS section 63 64 rape",
    "354d": "stalking BNS section 78",
    "506 ipc": "criminal intimidation BNS section 351",
    "499 ipc": "defamation BNS section 356",
    "500 ipc": "defamation BNS section 356",
    "zameen": "property sale registration land acquisition RFCTLARR",
    "muawza": "land acquisition compensation solatium RFCTLARR",
    "whatsapp proof": "BSA section 63 electronic evidence digital records",
    "whatsapp chat": "BSA section 63 electronic evidence digital records",
    "whatsapp": "BSA section 63 electronic evidence digital records",
    "call recording": "BSA section 63 electronic evidence digital records",
    "screenshot": "BSA section 63 electronic evidence digital records",
    "cctv": "BSA section 63 electronic evidence digital records",
    "email proof": "BSA section 63 electronic evidence digital records",
    "echallan": "traffic penalty fine motor vehicles act",
    "e-challan": "traffic penalty fine motor vehicles act",
    "saza": "punishment penalty imprisonment",
    "kanoon": "indian law act",
    "nakli": "impersonation copyright infringement",
    "302": "murder BNS section 103",
    "302 ipc": "murder BNS section 103",
    "307": "attempt to murder BNS section 109",
    "323": "voluntarily causing hurt BNS section 115",
    "325": "grievous hurt BNS section 117",
    "376": "rape BNS section 64",
    "354": "outraging modesty BNS section 74",
    "406": "criminal breach of trust BNS section 316",
    "438": "anticipatory bail BNSS section 482",
    "438 crpc": "anticipatory bail BNSS section 482",
    "crpc 438": "anticipatory bail BNSS section 482",
    "kabza": "illegal possession forcible eviction specific relief act section 6",
    "bal vivah": "child marriage prohibition act",
    "bal majdoori": "child labour prohibition act",
    "bina rc": "driving without registration certificate section 192",
    "chain snatching": "snatching BNS section 304",
    "mobile snatching": "snatching BNS section 304",
    "loot": "robbery BNS section 309",
    "free lawyer": "free legal aid NALSA DLSA Lok Adalat",
    "triple talaq": "muslim women protection rights marriage act 2019",
    "maa baap": "senior citizens parents maintenance gift deed section 23",
    "divyang": "rpwd disability quota 4 percent 5 percent",
    # Everyday citizen word-catch phrases mapped strictly to indexed verified laws
    "threatening": "criminal intimidation BNS section 351 threat",
    "threat": "criminal intimidation BNS section 351",
    "dhamkana": "criminal intimidation BNS section 351",
    "blackmail": "criminal intimidation cyber privacy BNS section 351 IT Act section 66E 67",
    "instagram": "social media privacy impersonation obscene IT Act section 66E 67",
    "loud music": "noise pollution EPA 1986 section 15",
    "loudspeaker": "noise pollution EPA 1986 section 15",
    "expired food": "food safety adulteration FSSAI legal metrology consumer",
    "bad food": "food safety adulteration FSSAI consumer",
    "adulteration": "food safety adulteration FSSAI legal metrology",
    "fake product": "consumer complaint defective product e-commerce CPA 2019 section 35",
    "defective product": "consumer complaint defective product refund CPA 2019 section 35",
    "online delivery": "consumer complaint e-commerce defective product CPA 2019 section 35",
    "above mrp": "charging above MRP legal metrology consumer protection",
    "overcharging": "charging above MRP legal metrology consumer protection",
    "security deposit": "tenant lease notice transfer of property act section 106",
    "deposit": "tenant lease notice transfer of property act section 106",
    "rent": "tenant lease notice transfer of property act section 106",
    "eviction": "illegal possession forcible eviction specific relief act section 6 lease notice",
    "husband beating": "domestic violence protection order PWDVA section 12",
    "wife beating": "domestic violence protection order PWDVA section 12",
    "domestic abuse": "domestic violence protection order PWDVA section 12",
    "beating": "voluntarily causing hurt grievous hurt BNS section 115 117",
    "assault": "voluntarily causing hurt grievous hurt BNS section 115 117",
    "jail": "bail anticipatory bail arrest safeguards BNSS section 482 article 22",
    "prison": "bail anticipatory bail arrest safeguards BNSS section 482 article 22",
    "lawyer": "free legal aid NALSA DLSA Lok Adalat",
    "advocate": "free legal aid NALSA DLSA Lok Adalat",
    "scam": "cyber fraud phishing cheating IT Act section 66C 66D BNS section 318",
    "fraud": "cheating fraud cyber IT Act section 66C BNS section 318",
    "refund": "consumer complaint refund defective product CPA 2019 section 35",
    "fired": "employee gratuity maternity labour law termination",
    "sacked": "employee gratuity maternity labour law termination",
    "laid off": "employee gratuity maternity labour law termination",
    "bina kagaz": "driving without licence RC insurance PUC section 181 192 196 digilocker",
    "kagaz": "driving licence RC insurance PUC section 181 192 196 digilocker",
    "tenant not vacating": "tenant lease notice eviction transfer of property act section 106 specific relief act section 6",
    "not vacating": "tenant lease notice eviction transfer of property act section 106 specific relief act section 6",
    "vacate": "tenant lease notice eviction transfer of property act section 106",
    "false dowry": "false FIR 498A BNS section 85 Arnesh Kumar BNSS 35 528",
    "mobile check": "right to privacy article 21 arrest safeguards article 22 dk basu",
    "phone check": "right to privacy article 21 arrest safeguards article 22 dk basu",
    "gadi": "vehicle motor vehicles act",
    "gaadi": "vehicle motor vehicles act",
    # Unseen natural citizen paraphrases mapped strictly to verified records
    "kala sheesha": "black film tinted glass window CMVR rule 100",
    "kaala sheesha": "black film tinted glass window CMVR rule 100",
    "kale sheeshe": "black film tinted glass window CMVR rule 100",
    "soft copy": "digilocker mparivahan valid digital RC DL section 181 192",
    "digital copy": "digilocker mparivahan valid digital RC DL section 181 192",
    "underage": "juvenile driving minor drives guardian liability section 199A 25000",
    "underage kid": "juvenile driving minor drives guardian liability section 199A 25000",
    "kid drives": "juvenile driving minor drives guardian liability section 199A 25000",
    "without magistrate": "arrest safeguards magistrate 24 hours article 22 BNSS section 35",
    "printed price": "charging above MRP legal metrology consumer protection",
    "more than mrp": "charging above MRP legal metrology consumer protection",
    "took over my land": "illegal forcible possession dispossession specific relief act section 6",
    "by force": "illegal forcible possession dispossession specific relief act section 6",
    "forcibly": "illegal forcible possession dispossession specific relief act section 6",
    "loan default": "SARFAESI section 13 60 day notice bank loan NPA",
    "seize my house": "SARFAESI section 13 60 day notice bank loan NPA",
    "elderly parents": "senior citizens parents maintenance gift deed section 4 23",
    "old parents": "senior citizens parents maintenance gift deed section 4 23",
    "kicked out": "senior citizens parents maintenance gift deed section 4 23",
    "copied my book": "copyright infringement piracy section 63",
    "without permission": "copyright infringement piracy section 63",
    "plagiarism": "copyright infringement piracy section 63",
    # Banking & RBI Customer Protection everyday phrases
    "atm withdrawal": "atm failed cash not dispensed money debited not credited back auto reversal t+5 100 per day RBI",
    "cash not dispensed": "atm failed cash not dispensed money debited auto reversal t+5 100 per day RBI",
    "not credit back": "atm failed cash not dispensed money debited not credited back auto reversal t+5 100 per day RBI",
    "credit back": "atm failed auto reversal t+5 100 per day RBI",
    "money debited": "atm upi failed transaction auto reversal t+5 t+1 100 per day RBI",
    "atm failed": "atm failed cash not dispensed auto reversal t+5 100 per day RBI",
    "upi failed": "upi failed transaction auto reversal t+1 t+5 100 per day RBI",
    "imps failed": "imps failed transaction auto reversal t+1 100 per day RBI",
    "neft failed": "neft failed transaction auto reversal t+1 100 per day RBI",
    "failed transaction": "atm upi failed transaction auto reversal t+5 t+1 100 per day RBI",
    "unauthorized transaction": "unauthorised electronic banking transaction zero liability 3 working days 10 working days RBI",
    "unauthorised transaction": "unauthorised electronic banking transaction zero liability 3 working days 10 working days RBI",
    "unknown debit": "unauthorised electronic banking transaction zero liability 3 working days RBI",
    "bank failed": "dicgc deposit insurance 5 lakh bank failed",
    "bank closed": "dicgc deposit insurance 5 lakh bank closed",
    "fd safe": "dicgc deposit insurance 5 lakh fd safe",
    "property papers": "release original property documents 30 days 5000 per day RBI",
    "original documents": "release original property documents 30 days 5000 per day RBI",
    "loan closed": "release original property documents 30 days 5000 per day RBI",
    "close credit card": "credit card closure 7 working days 500 per day RBI",
    "cancel credit card": "credit card closure 7 working days 500 per day RBI",
    "credit card closure": "credit card closure 7 working days 500 per day RBI",
    "unsolicited card": "unsolicited credit card consent closure 7 working days 500 per day RBI",
    "bank complaint": "rbi integrated ombudsman cms.rbi.org.in 14448 banking complaint",
    "banking complaint": "rbi integrated ombudsman cms.rbi.org.in 14448 banking complaint",
    "rbi complaint": "rbi integrated ombudsman cms.rbi.org.in 14448 banking complaint",
    "paise kat gaye": "atm upi failed transaction auto reversal t+5 t+1 100 per day RBI",
    "atm se paise nahi nikle": "atm failed cash not dispensed auto reversal t+5 100 per day RBI",
    # CIBIL, Wrong UPI, PF/Salary, Ragging/Marksheets, Digital Arrest, Privacy & Hurt
    "cibil": "cibil score credit report dispute 30 calendar days 21 days 100 per day RBI",
    "credit score": "cibil score credit report dispute 30 calendar days 21 days 100 per day RBI",
    "credit report": "cibil score credit report dispute 30 calendar days 21 days 100 per day RBI",
    "wrong upi": "wrong upi transfer accidental payment utr recall dispute NPCI",
    "wrong number": "wrong upi transfer accidental payment utr recall dispute NPCI",
    "accidental payment": "wrong upi transfer accidental payment utr recall dispute NPCI",
    "salary nahi di": "unpaid salary delay 7th payment of wages code on wages labour commissioner",
    "not paying salary": "unpaid salary delay 7th payment of wages code on wages labour commissioner",
    "salary delay": "unpaid salary delay 7th payment of wages code on wages labour commissioner",
    "epfo": "pf epf epfo 15th employer pf contribution 12 percent interest section 7Q",
    "epf": "pf epf epfo 15th employer pf contribution 12 percent interest section 7Q",
    "pf not deposited": "pf epf epfo 15th employer pf contribution 12 percent interest section 7Q",
    "not depositing pf": "pf epf epfo 15th employer pf contribution 12 percent interest section 7Q",
    "college ragging": "ragging anti ragging ugc 1800-180-5522 e-samadhaan",
    "ragging": "ragging anti ragging ugc 1800-180-5522 e-samadhaan",
    "withholding marksheet": "withholding original marksheet degree certificate ugc e-samadhaan",
    "original marksheet": "withholding original marksheet degree certificate ugc e-samadhaan",
    "marksheet": "withholding original marksheet degree certificate ugc e-samadhaan",
    "degree": "withholding original marksheet degree certificate ugc e-samadhaan",
    "digital arrest": "digital arrest fake police call fake cbi call 1930 cybercrime.gov.in IT Act section 66D",
    "fake police call": "digital arrest fake police call 1930 cybercrime.gov.in IT Act section 66D",
    "pretending to be police": "digital arrest fake police call 1930 cybercrime.gov.in IT Act section 66D",
    "took my photo": "IT Act section 66E privacy violation capture private image",
    "my photo": "IT Act section 66E privacy violation capture private image",
    "deepfake": "IT Act section 66D 66E 67 cyber impersonation privacy obscene",
    "sextortion": "IT Act section 66E 67 cyber blackmail privacy obscene 1930",
    "slapped": "voluntarily causing hurt BNS section 115",
    "slap": "voluntarily causing hurt BNS section 115",
    "punched": "voluntarily causing hurt grievous hurt BNS section 115 117",
}

# Common Devanagari Hindi legal & traffic phrases mapped to canonical Indian legal terms
DEVANAGARI_TERM_MAP: dict[str, str] = {
    "जीरो एफआईआर": "Zero FIR BNSS section 173 police cannot refuse",
    "तीन तलाक": "triple talaq muslim women protection rights marriage act 2019",
    "काली फिल्म": "black film tinted glass CMVR rule 100",
    "ब्लैक फिल्म": "black film tinted glass CMVR rule 100",
    "टिंटेड ग्लास": "black film tinted glass CMVR rule 100",
    "सीट बेल्ट": "seat belt section 194B",
    "ट्रिपल राइडिंग": "triple riding two wheeler section 194C",
    "तीन सवारी": "triple riding two wheeler section 194C",
    "रॉन्ग साइड": "wrong side driving section 184",
    "गलत दिशा": "wrong side driving section 184",
    "लाल बत्ती": "red light jumping section 184",
    "रेड लाइट": "red light jumping section 184",
    "नो पार्किंग": "wrong parking towing section 122 127",
    "गलत पार्किंग": "wrong parking towing section 122 127",
    "चेक बाउंस": "cheque bounce section 138 NI Act",
    "घरेलू हिंसा": "domestic violence PWDVA section 12",
    "साइबर क्राइम": "cyber fraud IT Act section 66C 66D",
    "मकान मालिक": "landlord tenant lease notice TPA section 106",
    "हेलमेट": "helmet protective headgear section 194D",
    "चालान": "traffic penalty fine challan",
    "जुर्माना": "fine penalty",
    "फाइन": "fine penalty",
    "शराब": "drunk driving alcohol section 185",
    "दारू": "drunk driving alcohol section 185",
    "नशा": "drunk driving drugs section 185",
    "लाइसेंस": "driving licence section 181",
    "इंश्योरेंस": "insurance section 196",
    "बीमा": "insurance section 196",
    "आरसी": "registration certificate RC section 192",
    "प्रदूषण": "PUC pollution CMVR rule 115 section 190(2)",
    "पीयूसी": "PUC pollution CMVR rule 115 section 190(2)",
    "ओवरस्पीडिंग": "overspeeding section 183",
    "एफआईआर": "FIR Zero FIR BNSS section 173",
    "पुलिस": "police FIR arrest BNSS",
    "गिरफ्तारी": "arrest rights article 22 BNSS section 35",
    "गिरफ्तार": "arrest rights article 22 BNSS section 35",
    "जमानत": "bail anticipatory bail BNSS section 482",
    "दहेज": "dowry prohibition act section 3 4",
    "तलाक": "divorce mutual consent HMA section 13B",
    "विवाह": "marriage hindu marriage special marriage act",
    "शादी": "marriage hindu marriage special marriage act",
    "चोरी": "theft BNS section 303",
    "हत्या": "murder BNS section 103",
    "धमकी": "criminal intimidation BNS section 351",
    "धोखा": "cheating fraud BNS section 318",
    "ठगी": "cheating fraud cyber BNS section 318 IT Act 66C",
    "फ्रॉड": "cheating fraud cyber BNS section 318 IT Act 66C",
    "साइबर": "cyber fraud IT Act section 66C 66D",
    "उपभोक्ता": "consumer complaint CPA 2019 section 35",
    "कंज्यूमर": "consumer complaint CPA 2019 section 35",
    "रिफंड": "consumer complaint refund CPA 2019 section 35",
    "संपत्ति": "property sale registration TPA",
    "ज़मीन": "property land registration RFCTLARR",
    "जमीन": "property land registration RFCTLARR",
    "किरायेदार": "tenant lease notice TPA section 106",
    "सैलरी": "salary gratuity employee labour",
    "वेतन": "salary gratuity employee labour",
    "ग्रेच्युटी": "gratuity 5 years labour law",
    "वकील": "free legal aid NALSA Lok Adalat",
    "सजा": "punishment penalty",
    "दंड": "punishment penalty",
    "अधिकार": "rights",
    "कानून": "law",
}

_GREETING_RE = re.compile(
    r"^\s*(?:hi+|hello+|hey+|namaste|namaskar|good\s+(?:morning|afternoon|evening)|hola|yo|hii+)\s*[!.?]*\s*$",
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r"^\s*(?:thanks?|thank\s+you|thx|dhanyawad|shukriya|great\s+thanks|ok\s+thanks?)\s*[!.?]*\s*$",
    re.IGNORECASE,
)
_ABOUT_RE = re.compile(
    r"^\s*(?:who\s+are\s+you|what\s+are\s+you|what\s+can\s+you\s+do|help|how\s+does\s+this\s+work|tum\s+kaun\s+ho|kya\s+kar\s+sakte\s+ho)\s*[?!.]*\s*$",
    re.IGNORECASE,
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_SECTION_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:Section|Sec\.?|Rule|Article)\s+(\d+[A-Za-z]*(?:\(\d+\))?)\s*[:.\-–]?\s*([^\n]+)",
    re.IGNORECASE,
)

# Extracts statutory references such as "Section 138", "194D", "CMVR Rule 100", "Article 21", "BNS 304"
_EXPLICIT_STATUTE_RE = re.compile(
    r"\b(?:section|sec\.?|article|art\.?|rule|bns|bnss|bsa|ipc|crpc|cmvr|tpa|mv\s*act|ni\s*act|it\s*act)\s*"
    r"(\d{1,3}[a-z]?(?:\(\d+\))?)\b",
    re.IGNORECASE,
)
_ACT_QUALIFIED_LIST_RE = re.compile(
    r"\b(bns|bnss|bsa|ipc|crpc|cmvr|tpa|articles?|art\.?|rules?|motor\s+vehicles(?:\s+act)?|mv\s+act|negotiable\s+instruments(?:\s+act)?|ni\s+act|information\s+technology(?:\s+act)?|it\s+act|income[- ]tax(?:\s+act)?|hindu\s+marriage(?:\s+act)?|hma|rte|sarfaesi|transfer\s+of\s+property(?:\s+act)?|senior\s+citizens)\b"
    r"(?:\s*,?\s*\d{4})?"
    r"(?:\s*(?:sections?|secs?\.?|rules?))?\s*"
    r"(\d{1,3}[a-z]?(?:\(\d+\))?(?:\s*(?:,|&|and)\s*\d{1,3}[a-z]?(?:\(\d+\))?)*)\b",
    re.IGNORECASE,
)
_NUM_CODE_RE = re.compile(r"\b(\d{1,3}[a-z]?)(?:\(\d+\))?\b", re.IGNORECASE)
_ACT_FAMILY_MAP: dict[str, str] = {
    "bns": "bns",
    "bnss": "bnss",
    "bsa": "bsa",
    "ipc": "ipc",
    "crpc": "crpc",
    "cmvr": "cmvr",
    "rule": "rule",
    "rules": "rule",
    "tpa": "tpa",
    "transfer of property": "tpa",
    "transfer of property act": "tpa",
    "article": "art",
    "articles": "art",
    "art": "art",
    "art.": "art",
    "motor vehicles": "mv",
    "motor vehicles act": "mv",
    "mv act": "mv",
    "negotiable instruments": "ni",
    "negotiable instruments act": "ni",
    "ni act": "ni",
    "information technology": "it",
    "information technology act": "it",
    "it act": "it",
    "income tax": "itax",
    "income-tax": "itax",
    "income tax act": "itax",
    "income-tax act": "itax",
    "hindu marriage": "hma",
    "hindu marriage act": "hma",
    "hma": "hma",
    "rte": "rte",
    "sarfaesi": "sarfaesi",
    "senior citizens": "senior",
}
FOREIGN_JURISDICTION_MAP: dict[str, str] = {
    "united kingdom": "United Kingdom",
    "uk": "United Kingdom",
    "england": "United Kingdom",
    "london": "United Kingdom",
    "united states": "United States",
    "usa": "United States",
    "us": "United States",
    "california": "United States (California)",
    "texas": "United States (Texas)",
    "new york": "United States (New York)",
    "canada": "Canada",
    "ontario": "Canada",
    "australia": "Australia",
    "uae": "UAE",
    "dubai": "UAE (Dubai)",
    "singapore": "Singapore",
    "europe": "Europe / EU",
    "eu": "Europe / EU",
    "germany": "Germany",
    "france": "France",
    "pakistan": "Pakistan",
    "bangladesh": "Bangladesh",
    "china": "China",
    "japan": "Japan",
}
_STANDALONE_STATUTE_CODE_RE = re.compile(
    r"\b(\d{2,3}[a-z]|194[a-f]|66[a-f]|67[ab]|13b|234f|199a|177a|134a|498a|304a|354d)\b",
    re.IGNORECASE,
)
_EXPLICIT_RULE_RE = re.compile(r"\brules?\s+(\d{1,3}[a-z]?)\b", re.IGNORECASE)
_EXPLICIT_ARTICLE_RE = re.compile(r"\b(?:articles?|art\.?)\s+(\d{1,3}[a-z]?)\b", re.IGNORECASE)

_INTENT_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("exceptions", ("exception", "exceptions", "exempt", "exempted", "exemption", "allowed if", "when legal")),
    ("state_rules", ("state rule", "state specific", "state-specific", "in delhi", "in maharashtra", "in karnataka", "in up", "in tamil nadu", "in mumbai", "in bengaluru", "in gujarat", "in rajasthan", "in haryana", "in punjab", "in kerala", "in telangana", "which state")),
    ("procedure", ("how to", "procedure", "process", "file", "register", "apply", "steps", "kaise kare", "complaint kaise", "claim", "where to report")),
    ("rights", ("my rights", "legal rights", "police rights", "arrest rights", "rights", "what are my", "can police", "can a", "can school", "can employer", "can bank", "can landlord", "is it legal", "am i eligible", "safeguard", "protection")),
    ("penalty", ("fine", "penalty", "penalties", "challan", "chalan", "punishment", "jail", "imprisonment", "kitna", "how much", "late fee", "repeat offence", "subsequent", "saza")),
    ("comparison", ("difference between", "difference", "distinguish between", "vs", "versus", "compare", "comparison", "fark", "antar", "old ipc", "replaced ipc", "new law", "new bns", "new bnss", "new bsa", "naya bns", "naya bnss", "ka naya")),
)


def clean_legal_text(text: str) -> str:
    """Normalize PDF spacing, page numbers, and irregular line breaks."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def normalize_typos(text: str) -> str:
    """Correct common Indian legal/traffic spelling mistakes without altering statutes."""
    def _replace(match: re.Match[str]) -> str:
        word = match.group(0)
        return TYPO_CORRECTION_MAP.get(word.lower(), word)

    return re.sub(r"\b[A-Za-z]{3,}\b", _replace, text)


def stem_token(token: str) -> str:
    """Lightweight deterministic stemmer tuned for English legal terms.

    Preserves short words (<=3 chars) and statutory alphanumeric codes (e.g., 194d, 66c).
    """
    t = token.lower()
    if len(t) <= 3 or any(ch.isdigit() for ch in t):
        return t

    # Handle -ies / -ied endings cleanly (penalties -> penalt, married -> marr)
    if t.endswith("ies") and len(t) > 5:
        return t[:-3] + "y"
    if t.endswith("ied") and len(t) > 5:
        return t[:-3] + "y"

    # Ordered derivational / inflectional suffix stripping
    for suffix, min_len in (
        ("ational", 10),
        ("ization", 10),
        ("ication", 10),
        ("ations", 9),
        ("ation", 8),
        ("ement", 8),
        ("ments", 8),
        ("ment", 7),
        ("ness", 7),
        ("able", 7),
        ("ible", 7),
        ("ities", 8),
        ("ity", 6),
        ("ing", 6),
        ("ers", 6),
        ("ies", 6),
        ("ion", 6),
    ):
        if t.endswith(suffix) and len(t) >= min_len:
            t = t[: -len(suffix)]
            break
    else:
        if t.endswith("ed") and len(t) >= 5:
            t = t[:-2]
        elif t.endswith("es") and len(t) >= 5 and t[-3] in "sxzho":
            t = t[:-2]
        elif t.endswith("s") and len(t) >= 4 and not t.endswith(("ss", "us", "is")):
            t = t[:-1]

    # Collapse doubled trailing consonant after -ing/-ed (e.g., stopping -> stop)
    if len(t) >= 4 and t[-1] == t[-2] and t[-1] not in "lsz":
        t = t[:-1]

    # Strip trailing silent 'e' only on longer stems (keeps "care"/"case" distinct from "car")
    if len(t) >= 5 and t.endswith("e") and t[-2] not in "aeiou":
        t = t[:-1]

    return t


def tokenize_legal(text: str, stem: bool = True, drop_stopwords: bool = True) -> list[str]:
    """Tokenize legal text into normalized tokens (preserving statutory alphanumeric codes)."""
    normalized = normalize_typos(text.lower())
    raw_tokens = _TOKEN_RE.findall(normalized)
    tokens: list[str] = []
    for tok in raw_tokens:
        if drop_stopwords and tok in LEGAL_STOPWORDS:
            continue
        if len(tok) < 2 and not tok.isdigit():
            continue
        tokens.append(stem_token(tok) if stem else tok)
    return tokens


def detect_conversational_intent(query: str) -> str | None:
    """Detect pure greeting/thanks/about messages without intercepting legal questions."""
    stripped = query.strip()
    if not stripped:
        return None
    if _GREETING_RE.match(stripped):
        return "greeting"
    if _THANKS_RE.match(stripped):
        return "thanks"
    if _ABOUT_RE.match(stripped):
        return "about"
    return None


_DEVANAGARI_SORTED: tuple[tuple[str, str], ...] = tuple(
    sorted(DEVANAGARI_TERM_MAP.items(), key=lambda kv: len(kv[0]), reverse=True)
)
_HINGLISH_COMPILED: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])"), canonical)
    for phrase, canonical in sorted(HINGLISH_TERM_MAP.items(), key=lambda kv: len(kv[0]), reverse=True)
)
_FOREIGN_COMPILED: tuple[tuple[str, re.Pattern[str] | None, str], ...] = tuple(
    (
        token,
        None if token == "us" else re.compile(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])"),
        label,
    )
    for token, label in sorted(FOREIGN_JURISDICTION_MAP.items(), key=lambda kv: len(kv[0]), reverse=True)
)
_US_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])US(?![A-Za-z0-9])")
_INDIA_CONTEXT_RE = re.compile(r"\b(india|indian|nri)\b", re.IGNORECASE)
_LEGACY_STATUTE_RE = re.compile(
    r"\b(?:ipc|crpc|iea|indian\s+penal\s+code|evidence\s+act|498a|65b|304a|354d)\b",
    re.IGNORECASE,
)


_NON_LEGAL_INTENT_RE = re.compile(
    r"\b(?:best\s+\w+\s+to\s+buy|brand\s+recommendation|product\s+recommendation|"
    r"which\s+\w+\s+should\s+i\s+buy|under\s+\d+\s*(?:lakh|lakhs|crore|rupees|rs)|"
    r"how\s+to\s+invest|stock\s+market|share\s+market|mutual\s+funds?|crypto\s+price|"
    r"weather\s+forecast|recipe\s+for|movie\s+review|match\s+winner)\b",
    re.IGNORECASE,
)
_EXPLICIT_LEGAL_ANCHOR_RE = re.compile(
    r"\b(?:law|laws|act|section|sec|rule|article|fine|penalty|challan|illegal|legal|"
    r"right|rights|court|police|fir|tax|gst|itr|sebi|bis|isi|complaint|punishment|"
    r"jail|ban|banned|mandatory|allowed|prohibited|liable|liability|sue)\b",
    re.IGNORECASE,
)


def is_non_legal_query(query: str) -> bool:
    """True for shopping/investment/weather/lifestyle queries lacking any legal anchor."""
    return bool(_NON_LEGAL_INTENT_RE.search(query)) and not bool(
        _EXPLICIT_LEGAL_ANCHOR_RE.search(query)
    )


def has_legacy_statute_reference(query: str) -> bool:
    """True when query cites a pre-July-2024 IPC / CrPC / Indian Evidence Act provision."""
    return bool(_LEGACY_STATUTE_RE.search(query))


def detect_foreign_jurisdiction(query: str) -> str | None:
    """Detect explicit non-Indian jurisdiction queries (ignoring India/NRI comparisons)."""
    if _INDIA_CONTEXT_RE.search(query):
        return None
    lowered = query.lower()
    for token, pattern, label in _FOREIGN_COMPILED:
        if token == "us":
            if _US_TOKEN_RE.search(query):
                return label
            continue
        if pattern and pattern.search(lowered):
            return label
    return None


def extract_statute_refs(text: str) -> list[str]:
    """Extract canonical statutory codes (both bare and Act-qualified lists) from text."""
    lowered = text.lower()
    refs: set[str] = set()

    for match in _EXPLICIT_RULE_RE.finditer(lowered):
        refs.add(f"rule_{match.group(1)}")
        refs.add(match.group(1))

    for match in _EXPLICIT_ARTICLE_RE.finditer(lowered):
        refs.add(f"article_{match.group(1)}")
        refs.add(f"art_{match.group(1)}")
        refs.add(match.group(1))

    for match in _ACT_QUALIFIED_LIST_RE.finditer(lowered):
        raw_fam = re.sub(r"\s+", " ", match.group(1).strip().lower())
        family = _ACT_FAMILY_MAP.get(raw_fam)
        codes_str = match.group(2)
        for num_match in _NUM_CODE_RE.finditer(codes_str):
            code = num_match.group(1).lower()
            if family:
                refs.add(f"{family}_{code}")
            refs.add(code)

    for match in _EXPLICIT_STATUTE_RE.finditer(lowered):
        code = match.group(1).lower()
        refs.add(code)
        base = re.sub(r"\(\d+\)$", "", code)
        if base:
            refs.add(base)

    for match in _STANDALONE_STATUTE_CODE_RE.finditer(lowered):
        code = match.group(1).lower()
        refs.add(code)

    return sorted(refs)


_COMPARE_LEADING_RE = re.compile(
    r"^(?:what\s+is\s+(?:the\s+)?|what(?:'s|\s+are)\s+(?:the\s+)?|tell\s+(?:me\s+)?(?:the\s+)?|explain\s+(?:the\s+)?|give\s+(?:me\s+)?(?:the\s+)?|show\s+(?:the\s+)?)",
    re.IGNORECASE,
)
_COMPARE_TRAILING_RE = re.compile(
    r"(?:\s+(?:in\s+india|under\s+indian\s+law|in\s+indian\s+law|mein\s+(?:kya\s+)?(?:fark|antar)(?:\s+hai)?|kya\s+(?:fark|antar)(?:\s+hai)?|में\s*(?:क्या\s*)?(?:अंतर|फर्क)(?:\s*है)?|hai\s+kya|kya\s+hai))?[?.!]*$",
    re.IGNORECASE,
)
_COMPARE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?:difference|differences|distinction|distinguish|comparison)\s+(?:between|of|in)\s+(.+?)\s+(?:and|vs\.?|versus|&)\s+(.+)",
        re.IGNORECASE,
    ),
    re.compile(r"compare\s+(.+?)\s+(?:and|with|vs\.?|versus|to)\s+(.+)", re.IGNORECASE),
    re.compile(r"(.+?)\s+(?:vs\.?|versus)\s+(.+)", re.IGNORECASE),
    re.compile(r"(.+?)\s+(?:aur|और)\s+(.+?)\s+(?:mein|में)\s+(?:kya\s+)?(?:fark|antar|अंतर|फर्क)", re.IGNORECASE),
)


def _clean_side(side: str) -> str:
    cleaned = _COMPARE_TRAILING_RE.sub("", side.strip()).strip(" \"'.,?!:;-")
    cleaned = re.sub(r"^(?:a|an|the)\s+", "", cleaned, flags=re.IGNORECASE).strip()
    return cleaned


def extract_comparison_sides(query: str) -> tuple[str, str] | None:
    """Parse any comparison query ('difference between X and Y', 'X vs Y', Hinglish/Hindi)."""
    if not query or not query.strip():
        return None
    normalized = normalize_typos(clean_legal_text(query))
    stripped = _COMPARE_LEADING_RE.sub("", normalized).strip()
    for pat in _COMPARE_PATTERNS:
        match = pat.search(stripped)
        if not match:
            continue
        side_a = _clean_side(match.group(1))
        side_b = _clean_side(match.group(2))
        if (
            len(side_a) >= 2
            and len(side_b) >= 2
            and side_a.lower() != side_b.lower()
            and len(side_a) <= 70
            and len(side_b) <= 70
        ):
            return side_a, side_b
    return None


def detect_query_intent(query: str) -> str:
    """Detect the citizen's primary intent to tailor synthesis and prompt instructions."""
    lowered = normalize_typos(query.lower())
    for intent_name, triggers in _INTENT_PATTERNS:
        if any(
            re.search(rf"(?<![a-z0-9]){re.escape(trigger)}(?![a-z0-9])", lowered)
            for trigger in triggers
        ):
            return intent_name
    if re.search(r"\b(what is|define|meaning of|explain)\b", lowered):
        return "definition"
    return "general"


def extract_sections_from_text(text: str) -> list[dict[str, str]]:
    """Extract section/rule/article numbers and headings from raw statutory text."""
    cleaned = clean_legal_text(text)
    matches = list(_SECTION_PATTERN.finditer(cleaned))
    sections: list[dict[str, str]] = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned)
        body = cleaned[start:end].strip()
        sections.append(
            {
                "section_number": match.group(1).strip(),
                "heading": match.group(2).strip(),
                "body": body,
            }
        )
    return sections


def normalize_hinglish_query(query: str) -> str:
    """Fix typos and expand Hindi (Devanagari/Hinglish) & legacy terms using longest-match-first."""
    original = clean_legal_text(query)
    typo_fixed = normalize_typos(original)
    lowered = typo_fixed.lower()
    expansions: list[str] = []
    if typo_fixed.lower() != original.lower():
        expansions.append(typo_fixed)

    # 1) Devanagari Hindi phrase expansion (longest match first, non-overlapping)
    dev_spans: list[tuple[int, int]] = []
    for phrase, canonical in _DEVANAGARI_SORTED:
        idx = original.find(phrase)
        if idx == -1:
            continue
        end = idx + len(phrase)
        if any(idx < ue and end > us for us, ue in dev_spans):
            continue
        dev_spans.append((idx, end))
        expansions.append(canonical)

    # 2) Hinglish / legacy IPC-CrPC-IEA phrase expansion (pre-compiled, longest match first)
    used_spans: list[tuple[int, int]] = []
    for pattern, canonical in _HINGLISH_COMPILED:
        match = pattern.search(lowered)
        if not match:
            continue
        start, end = match.span()
        if any(start < ue and end > us for us, ue in used_spans):
            continue
        used_spans.append((start, end))
        expansions.append(canonical)

    if not expansions:
        return original
    # Preserve unique canonical additions while keeping original user query intact
    return f"{original} | {' '.join(dict.fromkeys(expansions))}"


def _split_text_fallback(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    step = max(chunk_size - overlap, 100)
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + step // 2, end)
            if boundary > start:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def chunk_legal_document(
    document: LegalDocument,
    chunk_size: int = 900,
    overlap: int = 120,
) -> list[dict[str, Any]]:
    """Split a LegalDocument into metadata-preserving chunks for vector indexing."""
    full_text = document.to_searchable_text()
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        raw_chunks = splitter.split_text(full_text)
    except ImportError:
        raw_chunks = _split_text_fallback(full_text, chunk_size, overlap)

    base_meta = document.to_dict()
    return [
        {
            "chunk_id": f"{document.doc_id}#chunk-{idx}",
            "text": chunk_text,
            "metadata": base_meta,
        }
        for idx, chunk_text in enumerate(raw_chunks)
    ]
