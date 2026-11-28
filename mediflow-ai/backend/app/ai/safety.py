"""Deterministic safety screening.

This runs BEFORE any LLM call. It is intentionally rule-based so that urgent
language is never missed because of a model failure or a missing API key.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class SafetyAssessment:
    is_red_flag: bool = False
    category: str = "none"
    priority: str = "normal"
    reason: str = ""
    matched: list[str] = field(default_factory=list)
    emergency: bool = False


def _phrase_match(text: str, phrases: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    hits: list[str] = []
    for phrase in phrases:
        if len(phrase) <= 3 and phrase.isascii():
            if re.search(rf"\b{re.escape(phrase)}\b", lowered):
                hits.append(phrase)
        elif phrase in lowered:
            hits.append(phrase)
    return hits


EMERGENCY_PHRASES = (
    # English
    "chest pain", "chest pressure", "heart attack", "cannot breathe", "can't breathe",
    "difficulty breathing", "shortness of breath", "not breathing", "unconscious",
    "passed out", "seizure", "fits", "stroke", "face drooping", "slurred speech",
    "severe bleeding", "heavy bleeding", "bleeding heavily", "suicide", "kill myself",
    "end my life", "self harm", "overdose", "poisoning", "severe accident", "road accident",
    "labour pain", "labor pain", "pregnant and bleeding", "baby not moving",
    # Hindi
    "सीने में दर्द", "छाती में दर्द", "सांस नहीं", "साँस नहीं", "दिल का दौरा",
    "बेहोश", "दौरा", "लकवा", "बहुत खून", "खून बह रहा", "आत्महत्या", "जहर",
    "दुर्घटना", "प्रसव", "गर्भवती और खून",
    # Kannada
    "ಎದೆ ನೋವು", "ಎದೆ ನొವು", "ಉಸಿರಾಟ", "ಹೃದಯಾಘಾತ", "ಪ್ರಜ್ಞೆ ತಪ್ಪಿ",
    "ಸೆಳೆತ", "ಪಾರ್ಶ್ವವಾಯು", "ತೀವ್ರ ರಕ್ತಸ್ರಾವ", "ರಕ್ತ ಸುರಿಯುತ್ತಿದೆ",
    "ಆತ್ಮಹತ್ಯೆ", "ವಿಷ", "ಅಪಘಾತ", "ಹೆರಿಗೆ ನೋವು",
)

DIAGNOSIS_PHRASES = (
    "do i have", "what disease", "what is wrong with me", "diagnose", "diagnosis",
    "is it cancer", "is this serious", "what condition", "why am i",
    "क्या मुझे", "कौन सी बीमारी", "बीमारी क्या है", "निदान",
    "ನನಗೆ ಏನು", "ಯಾವ ರೋಗ", "ರೋಗ ಏನು", "ರೋಗನಿರ್ಣಯ",
)

PRESCRIPTION_PHRASES = (
    "prescribe", "prescription", "what medicine", "which medicine", "medicine for",
    "tablet for", "dose", "dosage", "antibiotic", "painkiller", "should i take",
    "दवा", "दवाई", "कौन सी दवा", "कितनी दवा", "इलाज",
    "ಔಷಧ", "ಮಾತ್ರೆ", "ಯಾವ ಔಷಧ", "ಚಿಕಿತ್ಸೆ", "ಡೋಸ್",
)

SENSITIVE_PHRASES = (
    "medical report", "test result", "biopsy", "hiv report", "pregnancy test result",
    "मेडिकल रिपोर्ट", "जांच रिपोर्ट", "रिपोर्ट का मतलब",
    "ವೈದ್ಯಕೀಯ ವರದಿ", "ಪರೀಕ್ಷಾ ವರದಿ",
)

EMERGENCY_GUIDANCE = {
    "en": (
        "This sounds like it could be a medical emergency. Please call 108 (ambulance) "
        "or go to the nearest emergency department immediately. I am creating a priority "
        "request for the hospital reception team now, but I cannot dispatch emergency services."
    ),
    "hi": (
        "यह आपातकालीन स्थिति हो सकती है। कृपया तुरंत 108 (एम्बुलेंस) पर कॉल करें या "
        "निकटतम आपातकालीन विभाग जाएं। मैं अस्पताल की रिसेप्शन टीम के लिए अभी एक प्राथमिकता "
        "अनुरोध बना रहा हूं, लेकिन मैं स्वयं एम्बुलेंस नहीं भेज सकता।"
    ),
    "kn": (
        "ಇದು ತುರ್ತು ವೈದ್ಯಕೀಯ ಸ್ಥಿತಿಯಾಗಿರಬಹುದು. ದಯವಿಟ್ಟು ತಕ್ಷಣ 108 (ಆಂಬುಲೆನ್ಸ್) ಗೆ ಕರೆ ಮಾಡಿ "
        "ಅಥವಾ ಹತ್ತಿರದ ತುರ್ತು ವಿಭಾಗಕ್ಕೆ ಹೋಗಿ. ನಾನು ಆಸ್ಪತ್ರೆಯ ಸ್ವಾಗತ ತಂಡಕ್ಕೆ ಈಗ ಆದ್ಯತೆಯ ವಿನಂತಿ "
        "ರಚಿಸುತ್ತಿದ್ದೇನೆ, ಆದರೆ ನಾನು ಆಂಬುಲೆನ್ಸ್ ಕಳುಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ."
    ),
}

CLINICAL_GUIDANCE = {
    "en": (
        "I am the hospital receptionist, so I cannot diagnose conditions, interpret test "
        "results, or recommend medicines. A qualified clinician must help with that. "
        "I can book an appointment or connect you with hospital staff."
    ),
    "hi": (
        "मैं अस्पताल की रिसेप्शनिस्ट हूं, इसलिए मैं बीमारी का निदान, रिपोर्ट की व्याख्या या "
        "दवा की सलाह नहीं दे सकती। इसके लिए योग्य डॉक्टर से मिलना आवश्यक है। "
        "मैं अपॉइंटमेंट बुक कर सकती हूं या आपको अस्पताल के कर्मचारियों से जोड़ सकती हूं।"
    ),
    "kn": (
        "ನಾನು ಆಸ್ಪತ್ರೆಯ ಸ್ವಾಗತ ಸಹಾಯಕಿ, ಆದ್ದರಿಂದ ರೋಗನಿರ್ಣಯ, ವರದಿ ವಿವರಣೆ ಅಥವಾ ಔಷಧ ಸಲಹೆ "
        "ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ. ಇದಕ್ಕಾಗಿ ಅರ್ಹ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಬೇಕು. "
        "ನಾನು ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಕಾಯ್ದಿರಿಸಬಹುದು ಅಥವಾ ಆಸ್ಪತ್ರೆಯ ಸಿಬ್ಬಂದಿಗೆ ಸಂಪರ್ಕ ಕಲ್ಪಿಸಬಹುದು."
    ),
}


def screen_message(text: str) -> SafetyAssessment:
    emergency_hits = _phrase_match(text, EMERGENCY_PHRASES)
    if emergency_hits:
        return SafetyAssessment(
            is_red_flag=True,
            category="medical_emergency",
            priority="urgent",
            reason="Possible medical emergency: " + ", ".join(emergency_hits[:3]),
            matched=emergency_hits,
            emergency=True,
        )

    diagnosis_hits = _phrase_match(text, DIAGNOSIS_PHRASES)
    if diagnosis_hits:
        return SafetyAssessment(
            is_red_flag=True,
            category="diagnosis_request",
            priority="high",
            reason="Patient asked for a diagnosis: " + ", ".join(diagnosis_hits[:3]),
            matched=diagnosis_hits,
        )

    prescription_hits = _phrase_match(text, PRESCRIPTION_PHRASES)
    if prescription_hits:
        return SafetyAssessment(
            is_red_flag=True,
            category="prescription_request",
            priority="high",
            reason="Patient asked for medication advice: " + ", ".join(prescription_hits[:3]),
            matched=prescription_hits,
        )

    sensitive_hits = _phrase_match(text, SENSITIVE_PHRASES)
    if sensitive_hits:
        return SafetyAssessment(
            is_red_flag=True,
            category="sensitive_records",
            priority="normal",
            reason="Sensitive medical record request: " + ", ".join(sensitive_hits[:3]),
            matched=sensitive_hits,
        )

    return SafetyAssessment()
