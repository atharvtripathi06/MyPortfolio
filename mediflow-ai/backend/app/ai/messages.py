"""Localised assistant copy (English, Hindi, Kannada)."""
from __future__ import annotations

from datetime import date

WEEKDAYS = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "kn": ["ಸೋಮವಾರ", "ಮಂಗಳವಾರ", "ಬುಧವಾರ", "ಗುರುವಾರ", "ಶುಕ್ರವಾರ", "ಶನಿವಾರ", "ಭಾನುವಾರ"],
}
MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "hi": ["जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
    "kn": ["ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ", "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್", "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"],
}


def format_date_label(day: date, language: str = "en") -> str:
    lang = language if language in WEEKDAYS else "en"
    return f"{WEEKDAYS[lang][day.weekday()]}, {day.day} {MONTHS[lang][day.month - 1]} {day.year}"


MESSAGES: dict[str, dict[str, str]] = {
    "greeting": {
        "en": "Hello! I'm MediFlow, the hospital reception assistant. I can help you find a doctor, check availability, book, reschedule or cancel an appointment, and answer hospital questions. How can I help?",
        "hi": "नमस्ते! मैं मेडीफ्लो हूं, अस्पताल की रिसेप्शन सहायक। मैं डॉक्टर खोजने, उपलब्धता देखने, अपॉइंटमेंट बुक, बदलने या रद्द करने और अस्पताल की जानकारी देने में मदद कर सकती हूं। बताइए, क्या मदद चाहिए?",
        "kn": "ನಮಸ್ಕಾರ! ನಾನು ಮೆಡಿಫ್ಲೋ, ಆಸ್ಪತ್ರೆಯ ಸ್ವಾಗತ ಸಹಾಯಕಿ. ವೈದ್ಯರನ್ನು ಹುಡುಕಲು, ಲಭ್ಯತೆ ಪರಿಶೀಲಿಸಲು, ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಕಾಯ್ದಿರಿಸಲು, ಬದಲಾಯಿಸಲು ಅಥವಾ ರದ್ದು ಮಾಡಲು ಮತ್ತು ಆಸ್ಪತ್ರೆಯ ಮಾಹಿತಿ ನೀಡಲು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ಹೇಳಿ, ಏನು ಬೇಕು?",
    },
    "ask_department": {
        "en": "Which department would you like to visit? You can choose Cardiology, Neurology, Orthopaedics, Dermatology, Paediatrics or General Medicine.",
        "hi": "आप किस विभाग में जाना चाहेंगे? कार्डियोलॉजी, न्यूरोलॉजी, ऑर्थोपेडिक्स, डर्मेटोलॉजी, पीडियाट्रिक्स या सामान्य चिकित्सा चुन सकते हैं।",
        "kn": "ನೀವು ಯಾವ ವಿಭಾಗಕ್ಕೆ ಬರಲು ಬಯಸುತ್ತೀರಿ? ಕಾರ್ಡಿಯಾಲಜಿ, ನ್ಯೂರೋಲಜಿ, ಆರ್ಥೋಪೆಡಿಕ್ಸ್, ಡರ್ಮಟಾಲಜಿ, ಪೀಡಿಯಾಟ್ರಿಕ್ಸ್ ಅಥವಾ ಸಾಮಾನ್ಯ ವೈದ್ಯಕೀಯ ಆಯ್ಕೆ ಮಾಡಬಹುದು.",
    },
    "ask_doctor": {
        "en": "Do you have a preferred doctor in {department}, or should I find the earliest available doctor?",
        "hi": "{department} में कोई पसंदीदा डॉक्टर है, या सबसे जल्दी उपलब्ध डॉक्टर ढूंढूं?",
        "kn": "{department} ನಲ್ಲಿ ನಿಮಗೆ ಇಷ್ಟವಾದ ವೈದ್ಯರಿದ್ದಾರೆಯೇ, ಅಥವಾ ಬೇಗ ಲಭ್ಯವಿರುವ ವೈದ್ಯರನ್ನು ಹುಡುಕಲೇ?",
    },
    "any_doctor": {"en": "Any available doctor", "hi": "कोई भी उपलब्ध डॉक्टर", "kn": "ಯಾವುದೇ ಲಭ್ಯ ವೈದ್ಯರು"},
    "ask_date": {
        "en": "Which date works for you? You can say today, tomorrow, or a date such as 30 November.",
        "hi": "आपके लिए कौन सी तारीख ठीक है? आज, कल या 30 नवंबर जैसी तारीख बता सकते हैं।",
        "kn": "ನಿಮಗೆ ಯಾವ ದಿನಾಂಕ ಅನುಕೂಲ? ಇಂದು, ನಾಳೆ ಅಥವಾ 30 ನವೆಂಬರ್ ಎಂದು ಹೇಳಬಹುದು.",
    },
    "slots_intro": {
        "en": "Available appointments for {department} on {date}:",
        "hi": "{date} को {department} के लिए उपलब्ध अपॉइंटमेंट:",
        "kn": "{date} ರಂದು {department} ನಲ್ಲಿ ಲಭ್ಯವಿರುವ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ಗಳು:",
    },
    "next_slots_intro": {
        "en": "There are no slots on {date}. The next available times are on {next_date}:",
        "hi": "{date} को कोई स्लॉट नहीं है। अगली उपलब्ध तारीख {next_date} है:",
        "kn": "{date} ರಂದು ಸ್ಲಾಟ್ ಇಲ್ಲ. ಮುಂದಿನ ಲಭ್ಯ ದಿನಾಂಕ {next_date}:",
    },
    "no_slots": {
        "en": "I couldn't find an available slot for {department} in the next two weeks. Would you like to try another department or speak to hospital staff?",
        "hi": "{department} के लिए अगले दो हफ्तों में कोई स्लॉट उपलब्ध नहीं है। क्या आप दूसरा विभाग देखना चाहेंगे या अस्पताल के कर्मचारियों से बात करना चाहेंगे?",
        "kn": "{department} ಗಾಗಿ ಮುಂದಿನ ಎರಡು ವಾರಗಳಲ್ಲಿ ಸ್ಲಾಟ್ ಲಭ್ಯವಿಲ್ಲ. ಬೇರೆ ವಿಭಾಗ ನೋಡಬೇಕೇ ಅಥವಾ ಆಸ್ಪತ್ರೆಯ ಸಿಬ್ಬಂದಿಯೊಂದಿಗೆ ಮಾತನಾಡಬೇಕೇ?",
    },
    "ask_slot": {
        "en": "Reply with the option number or a time to choose a slot.",
        "hi": "स्लॉट चुनने के लिए विकल्प का नंबर या समय लिखें।",
        "kn": "ಸ್ಲಾಟ್ ಆಯ್ಕೆ ಮಾಡಲು ಆಯ್ಕೆ ಸಂಖ್ಯೆ ಅಥವಾ ಸಮಯವನ್ನು ಹೇಳಿ.",
    },
    "invalid_slot": {
        "en": "I didn't catch which slot you meant. Please reply with the option number from the list.",
        "hi": "मुझे समझ नहीं आया कि आप कौन सा स्लॉट चुनना चाहते हैं। कृपया सूची में से विकल्प का नंबर बताएं।",
        "kn": "ನೀವು ಯಾವ ಸ್ಲಾಟ್ ಆಯ್ಕೆ ಮಾಡುತ್ತೀರಿ ಎಂದು ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಪಟ್ಟಿಯಲ್ಲಿನ ಆಯ್ಕೆ ಸಂಖ್ಯೆಯನ್ನು ಹೇಳಿ.",
    },
    "ask_name": {
        "en": "May I have the patient's full name?",
        "hi": "कृपया मरीज़ का पूरा नाम बताइए।",
        "kn": "ದಯವಿಟ್ಟು ರೋಗಿಯ ಪೂರ್ತಿ ಹೆಸರು ಹೇಳಿ.",
    },
    "ask_contact": {
        "en": "Thank you, {name}. What phone number or email should we use for the appointment?",
        "hi": "धन्यवाद, {name}। अपॉइंटमेंट के लिए कौन सा फोन नंबर या ईमेल इस्तेमाल करें?",
        "kn": "ಧನ್ಯವಾದ, {name}. ಅಪಾಯಿಂಟ್ಮೆಂಟ್ಗಾಗಿ ಯಾವ ಫೋನ್ ಸಂಖ್ಯೆ ಅಥವಾ ಇಮೇಲ್ ಬಳಸಬೇಕು?",
    },
    "invalid_name": {
        "en": "Please enter the patient's full name (at least two characters).",
        "hi": "कृपया मरीज़ का पूरा नाम लिखें (कम से कम दो अक्षर)।",
        "kn": "ದಯವಿಟ್ಟು ರೋಗಿಯ ಪೂರ್ತಿ ಹೆಸರು ನಮೂದಿಸಿ (ಕನಿಷ್ಠ ಎರಡು ಅಕ್ಷರ).",
    },
    "invalid_contact": {
        "en": "That doesn't look like a valid phone number or email. Please provide a 10-digit mobile number or a valid email address.",
        "hi": "यह मान्य फोन नंबर या ईमेल नहीं लगता। कृपया 10 अंकों का मोबाइल नंबर या मान्य ईमेल दें।",
        "kn": "ಇದು ಸರಿಯಾದ ಫೋನ್ ಸಂಖ್ಯೆ ಅಥವಾ ಇಮೇಲ್ ತೋರುತ್ತಿಲ್ಲ. ದಯವಿಟ್ಟು 10 ಅಂಕಿಯ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ ಅಥವಾ ಸರಿಯಾದ ಇಮೇಲ್ ನೀಡಿ.",
    },
    "confirm_booking": {
        "en": "Please confirm this appointment:\n• Doctor: {doctor}\n• Department: {department}\n• Date: {date}\n• Time: {time}\n• Patient: {name}\n• Contact: {contact}\n\nReply YES to confirm or NO to change something.",
        "hi": "कृपया इस अपॉइंटमेंट की पुष्टि करें:\n• डॉक्टर: {doctor}\n• विभाग: {department}\n• तारीख: {date}\n• समय: {time}\n• मरीज़: {name}\n• संपर्क: {contact}\n\nपुष्टि के लिए हाँ लिखें, बदलने के लिए नहीं।",
        "kn": "ದಯವಿಟ್ಟು ಈ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ದೃಢೀಕರಿಸಿ:\n• ವೈದ್ಯರು: {doctor}\n• ವಿಭಾಗ: {department}\n• ದಿನಾಂಕ: {date}\n• ಸಮಯ: {time}\n• ರೋಗಿ: {name}\n• ಸಂಪರ್ಕ: {contact}\n\nದೃಢೀಕರಿಸಲು ಹೌದು ಎಂದು, ಬದಲಾಯಿಸಲು ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
    },
    "booking_success": {
        "en": "Your appointment is confirmed. Reference {reference}.\n{doctor} · {department}\n{date} at {time}\nPlease keep this reference for rescheduling or cancellation.",
        "hi": "आपका अपॉइंटमेंट पक्का हो गया है। संदर्भ {reference}.\n{doctor} · {department}\n{date}, {time}\nबदलने या रद्द करने के लिए यह संदर्भ संभालकर रखें।",
        "kn": "ನಿಮ್ಮ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ದೃಢೀಕರಿಸಲಾಗಿದೆ. ಉಲ್ಲೇಖ {reference}.\n{doctor} · {department}\n{date}, {time}\nಬದಲಾವಣೆ ಅಥವಾ ರದ್ದತಿಗಾಗಿ ಈ ಉಲ್ಲೇಖವನ್ನು ಇಟ್ಟುಕೊಳ್ಳಿ.",
    },
    "booking_failed": {
        "en": "I couldn't confirm that booking: {error} Nothing has been charged or reserved.",
        "hi": "वह बुकिंग पक्की नहीं हो सकी: {error} कोई शुल्क नहीं लिया गया और स्लॉट आरक्षित नहीं है।",
        "kn": "ಆ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ದೃಢೀಕರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ: {error} ಯಾವುದೇ ಶುಲ್ಕ ತೆಗೆದುಕೊಂಡಿಲ್ಲ ಮತ್ತು ಸ್ಲಾಟ್ ಕಾಯ್ದಿರಿಸಿಲ್ಲ.",
    },
    "slot_taken": {
        "en": "That slot was taken moments ago, so I did not create a booking. Here are the current options:",
        "hi": "वह स्लॉट कुछ समय पहले बुक हो गया, इसलिए मैंने बुकिंग नहीं बनाई। वर्तमान विकल्प ये हैं:",
        "kn": "ಆ ಸ್ಲಾಟ್ ಕೆಲವು ಕ್ಷಣಗಳ ಹಿಂದೆ ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ, ಆದ್ದರಿಂದ ನಾನು ಬುಕಿಂಗ್ ಮಾಡಿಲ್ಲ. ಈಗಿನ ಆಯ್ಕೆಗಳು:",
    },
    "booking_aborted": {
        "en": "No booking was created. I can show different slots or help with something else.",
        "hi": "कोई बुकिंग नहीं बनाई गई। मैं दूसरे स्लॉट दिखा सकती हूं या किसी और चीज़ में मदद कर सकती हूं।",
        "kn": "ಯಾವುದೇ ಬುಕಿಂಗ್ ಮಾಡಿಲ್ಲ. ಬೇರೆ ಸ್ಲಾಟ್ ತೋರಿಸಬಹುದು ಅಥವಾ ಬೇರೆ ಸಹಾಯ ಮಾಡಬಹುದು.",
    },
    "ask_cancel_reference": {
        "en": "Please share the appointment reference (it looks like MF-ABC123).",
        "hi": "कृपया अपॉइंटमेंट संदर्भ बताएं (जैसे MF-ABC123)।",
        "kn": "ದಯವಿಟ್ಟು ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಉಲ್ಲೇಖವನ್ನು ಹೇಳಿ (ಉದಾ. MF-ABC123).",
    },
    "appointment_not_found": {
        "en": "I couldn't find a confirmed appointment with that reference. Please check the reference and try again.",
        "hi": "उस संदर्भ से कोई पक्का अपॉइंटमेंट नहीं मिला। कृपया संदर्भ जांचें और फिर कोशिश करें।",
        "kn": "ಆ ಉಲ್ಲೇಖದೊಂದಿಗೆ ದೃಢೀಕೃತ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಉಲ್ಲೇಖ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    },
    "cancel_confirm": {
        "en": "I found this appointment:\n{doctor} · {department}\n{date} at {time}\nReference {reference}\n\nReply YES to cancel it, or NO to keep it.",
        "hi": "यह अपॉइंटमेंट मिला:\n{doctor} · {department}\n{date}, {time}\nसंदर्भ {reference}\n\nरद्द करने के लिए हाँ लिखें, रखने के लिए नहीं।",
        "kn": "ಈ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಸಿಕ್ಕಿದೆ:\n{doctor} · {department}\n{date}, {time}\nಉಲ್ಲೇಖ {reference}\n\nರದ್ದು ಮಾಡಲು ಹೌದು, ಉಳಿಸಲು ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
    },
    "cancel_success": {
        "en": "Appointment {reference} has been cancelled. The slot is now released. Is there anything else I can help with?",
        "hi": "अपॉइंटमेंट {reference} रद्द कर दिया गया है। स्लॉट अब खाली है। क्या और कुछ मदद चाहिए?",
        "kn": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್ {reference} ರದ್ದು ಮಾಡಲಾಗಿದೆ. ಸ್ಲಾಟ್ ಈಗ ಲಭ್ಯವಿದೆ. ಇನ್ನೇನಾದರೂ ಸಹಾಯ ಬೇಕೇ?",
    },
    "cancel_aborted": {
        "en": "Your appointment was not cancelled. Is there anything else I can help with?",
        "hi": "आपका अपॉइंटमेंट रद्द नहीं किया गया। क्या और कुछ मदद चाहिए?",
        "kn": "ನಿಮ್ಮ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ರದ್ದು ಮಾಡಿಲ್ಲ. ಇನ್ನೇನಾದರೂ ಸಹಾಯ ಬೇಕೇ?",
    },
    "ask_reschedule_reference": {
        "en": "Please share the appointment reference you'd like to reschedule (for example MF-ABC123).",
        "hi": "कृपया उस अपॉइंटमेंट का संदर्भ बताएं जिसे बदलना है (जैसे MF-ABC123)।",
        "kn": "ಬದಲಾಯಿಸಬೇಕಾದ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಉಲ್ಲೇಖವನ್ನು ಹೇಳಿ (ಉದಾ. MF-ABC123).",
    },
    "reschedule_current": {
        "en": "Current appointment:\n{doctor} · {department}\n{date} at {time}\nReference {reference}\n\nWhich new date would you like?",
        "hi": "वर्तमान अपॉइंटमेंट:\n{doctor} · {department}\n{date}, {time}\nसंदर्भ {reference}\n\nआप कौन सी नई तारीख चाहेंगे?",
        "kn": "ಪ್ರಸ್ತುತ ಅಪಾಯಿಂಟ್ಮೆಂಟ್:\n{doctor} · {department}\n{date}, {time}\nಉಲ್ಲೇಖ {reference}\n\nಯಾವ ಹೊಸ ದಿನಾಂಕ ಬೇಕು?",
    },
    "reschedule_confirm": {
        "en": "Move appointment {reference} to {doctor} on {date} at {time}? Reply YES to confirm or NO to keep the current slot.",
        "hi": "अपॉइंटमेंट {reference} को {date}, {time} पर {doctor} के साथ बदलें? पुष्टि के लिए हाँ, वर्तमान स्लॉट रखने के लिए नहीं।",
        "kn": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್ {reference} ಅನ್ನು {date}, {time} ಗೆ {doctor} ಜೊತೆ ಬದಲಾಯಿಸಬೇಕೇ? ದೃಢೀಕರಿಸಲು ಹೌದು, ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
    },
    "reschedule_success": {
        "en": "Appointment {reference} has been moved to {date} at {time} with {doctor}. The previous slot is released.",
        "hi": "अपॉइंटमेंट {reference} अब {date}, {time} पर {doctor} के साथ है। पिछला स्लॉट खाली कर दिया गया है।",
        "kn": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್ {reference} ಈಗ {date}, {time} ಗೆ {doctor} ಜೊತೆ ಬದಲಾಗಿದೆ. ಹಿಂದಿನ ಸ್ಲಾಟ್ ಬಿಡುಗಡೆಯಾಗಿದೆ.",
    },
    "reschedule_aborted": {
        "en": "No changes were made to your appointment.",
        "hi": "आपके अपॉइंटमेंट में कोई बदलाव नहीं किया गया।",
        "kn": "ನಿಮ್ಮ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ನಲ್ಲಿ ಯಾವುದೇ ಬದಲಾವಣೆ ಮಾಡಿಲ್ಲ.",
    },
    "faq_not_found": {
        "en": "I don't have approved hospital information about that, so I won't guess. I can connect you with hospital staff or help with an appointment.",
        "hi": "इस बारे में मेरे पास अस्पताल की स्वीकृत जानकारी नहीं है, इसलिए मैं अनुमान नहीं लगाऊंगी। मैं आपको अस्पताल के कर्मचारियों से जोड़ सकती हूं या अपॉइंटमेंट में मदद कर सकती हूं।",
        "kn": "ಈ ಬಗ್ಗೆ ನನ್ನಲ್ಲಿ ಅನುಮೋದಿತ ಆಸ್ಪತ್ರೆ ಮಾಹಿತಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ಊಹಿಸುವುದಿಲ್ಲ. ಆಸ್ಪತ್ರೆಯ ಸಿಬ್ಬಂದಿಗೆ ಸಂಪರ್ಕ ಕಲ್ಪಿಸಬಹುದು ಅಥವಾ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ನಲ್ಲಿ ಸಹಾಯ ಮಾಡಬಹುದು.",
    },
    "unknown": {
        "en": "I can help with appointments, doctors, departments and approved hospital information. Could you rephrase, or choose one of the options below?",
        "hi": "मैं अपॉइंटमेंट, डॉक्टर, विभाग और अस्पताल की स्वीकृत जानकारी में मदद कर सकती हूं। कृपया दोबारा बताएं या नीचे दिया विकल्प चुनें।",
        "kn": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್, ವೈದ್ಯರು, ವಿಭಾಗಗಳು ಮತ್ತು ಅನುಮೋದಿತ ಆಸ್ಪತ್ರೆ ಮಾಹಿತಿಯಲ್ಲಿ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಹೇಳಿ ಅಥವಾ ಕೆಳಗಿನ ಆಯ್ಕೆ ಆರಿಸಿ.",
    },
    "handoff_offer": {
        "en": "Would you like me to create a request for the hospital reception team?",
        "hi": "क्या आप अस्पताल की रिसेप्शन टीम के लिए अनुरोध बनाना चाहेंगे?",
        "kn": "ಆಸ್ಪತ್ರೆಯ ಸ್ವಾಗತ ತಂಡಕ್ಕೆ ವಿನಂತಿ ರಚಿಸಬೇಕೇ?",
    },
    "handoff_created": {
        "en": "I've created request {reference} for the reception team. It is now visible on the staff dashboard. I can't guarantee an immediate response, and this is not an emergency service.",
        "hi": "मैंने रिसेप्शन टीम के लिए अनुरोध {reference} बनाया है। यह अब स्टाफ डैशबोर्ड पर दिख रहा है। मैं तुरंत जवाब की गारंटी नहीं दे सकती, और यह आपातकालीन सेवा नहीं है।",
        "kn": "ಸ್ವಾಗತ ತಂಡಕ್ಕೆ ವಿನಂತಿ {reference} ರಚಿಸಿದ್ದೇನೆ. ಅದು ಈಗ ಸಿಬ್ಬಂದಿ ಡ್ಯಾಶ್ಬೋರ್ಡ್ನಲ್ಲಿ ಕಾಣುತ್ತದೆ. ತಕ್ಷಣ ಪ್ರತಿಕ್ರಿಯೆಯ ಖಾತರಿ ಇಲ್ಲ, ಇದು ತುರ್ತು ಸೇವೆ ಅಲ್ಲ.",
    },
    "handoff_existing": {
        "en": "Your request {reference} is already open and visible on the staff dashboard. I can't guarantee an immediate response.",
        "hi": "आपका अनुरोध {reference} पहले से खुला है और स्टाफ डैशबोर्ड पर दिख रहा है। मैं तुरंत जवाब की गारंटी नहीं दे सकती।",
        "kn": "ನಿಮ್ಮ ವಿನಂತಿ {reference} ಈಗಾಗಲೇ ತೆರೆದಿದೆ ಮತ್ತು ಸಿಬ್ಬಂದಿ ಡ್ಯಾಶ್ಬೋರ್ಡ್ನಲ್ಲಿ ಕಾಣುತ್ತದೆ. ತಕ್ಷಣ ಪ್ರತಿಕ್ರಿಯೆಯ ಖಾತರಿ ಇಲ್ಲ.",
    },
    "escalation_note_created": {
        "en": "A priority request ({reference}) has been added to the staff dashboard for the reception team. This is not a substitute for emergency services.",
        "hi": "रिसेप्शन टीम के लिए स्टाफ डैशबोर्ड पर एक प्राथमिकता अनुरोध ({reference}) जोड़ा गया है। यह आपातकालीन सेवाओं का विकल्प नहीं है।",
        "kn": "ಸ್ವಾಗತ ತಂಡಕ್ಕಾಗಿ ಸಿಬ್ಬಂದಿ ಡ್ಯಾಶ್ಬೋರ್ಡ್ಗೆ ಆದ್ಯತೆಯ ವಿನಂತಿ ({reference}) ಸೇರಿಸಲಾಗಿದೆ. ಇದು ತುರ್ತು ಸೇವೆಗಳಿಗೆ ಪರ್ಯಾಯವಲ್ಲ.",
    },
    "escalation_note_existing": {
        "en": "Your earlier request ({reference}) is already visible on the staff dashboard.",
        "hi": "आपका पिछला अनुरोध ({reference}) पहले से स्टाफ डैशबोर्ड पर दिख रहा है।",
        "kn": "ನಿಮ್ಮ ಹಿಂದಿನ ವಿನಂತಿ ({reference}) ಈಗಾಗಲೇ ಸಿಬ್ಬಂದಿ ಡ್ಯಾಶ್ಬೋರ್ಡ್ನಲ್ಲಿ ಕಾಣುತ್ತದೆ.",
    },
    "departments_intro": {
        "en": "Here are our departments. Tap one to see its doctors.",
        "hi": "ये हमारे विभाग हैं। डॉक्टर देखने के लिए किसी एक पर टैप करें।",
        "kn": "ನಮ್ಮ ವಿಭಾಗಗಳು ಇಲ್ಲಿವೆ. ವೈದ್ಯರನ್ನು ನೋಡಲು ಒಂದನ್ನು ಆಯ್ಕೆ ಮಾಡಿ.",
    },
    "doctors_intro": {
        "en": "Here are the doctors{in_department}.",
        "hi": "ये डॉक्टर हैं{in_department}।",
        "kn": "ಇಲ್ಲಿದ್ದಾರೆ ವೈದ್ಯರು{in_department}.",
    },
    "in_department": {
        "en": " in {department}",
        "hi": " — {department} विभाग",
        "kn": " — {department} ವಿಭಾಗ",
    },
    "doctor_line": {
        "en": "{name} — {specialization}, {experience} years, ₹{fee}",
        "hi": "{name} — {specialization}, {experience} वर्ष, ₹{fee}",
        "kn": "{name} — {specialization}, {experience} ವರ್ಷ, ₹{fee}",
    },
    "department_info": {
        "en": "{name}\n{description}\nLocation: {location}\nPhone: {phone}",
        "hi": "{name}\n{description}\nस्थान: {location}\nफोन: {phone}",
        "kn": "{name}\n{description}\nಸ್ಥಳ: {location}\nಫೋನ್: {phone}",
    },
    "contact_hospital": {
        "en": "You can reach {hospital} at {phone}. Address: {address}. For appointments I'm available 24/7 here.",
        "hi": "आप {hospital} से {phone} पर संपर्क कर सकते हैं। पता: {address}। अपॉइंटमेंट के लिए मैं यहां 24/7 उपलब्ध हूं।",
        "kn": "ನೀವು {hospital} ಅನ್ನು {phone} ನಲ್ಲಿ ಸಂಪರ್ಕಿಸಬಹುದು. ವಿಳಾಸ: {address}. ಅಪಾಯಿಂಟ್ಮೆಂಟ್ಗಾಗಿ ನಾನು ಇಲ್ಲಿ 24/7 ಲಭ್ಯ.",
    },
    "escalated_status": {
        "en": "Your request {reference} is still visible on the staff dashboard. I can also keep helping with appointments.",
        "hi": "आपका अनुरोध {reference} अभी भी स्टाफ डैशबोर्ड पर है। मैं अपॉइंटमेंट में भी मदद कर सकती हूं।",
        "kn": "ನಿಮ್ಮ ವಿನಂತಿ {reference} ಇನ್ನೂ ಸಿಬ್ಬಂದಿ ಡ್ಯಾಶ್ಬೋರ್ಡ್ನಲ್ಲಿದೆ. ಅಪಾಯಿಂಟ್ಮೆಂಟ್ನಲ್ಲೂ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.",
    },
    "repeated_unclear": {
        "en": "I'm still not sure what you need. I've created request {reference} for the reception team so a person can help.",
        "hi": "मुझे अभी भी समझ नहीं आया कि आपको क्या चाहिए। मैंने रिसेप्शन टीम के लिए अनुरोध {reference} बनाया है ताकि कोई व्यक्ति मदद कर सके।",
        "kn": "ನಿಮಗೆ ಏನು ಬೇಕು ಎಂದು ಇನ್ನೂ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಸಿಬ್ಬಂದಿ ಸಹಾಯಕ್ಕಾಗಿ ಸ್ವಾಗತ ತಂಡಕ್ಕೆ ವಿನಂತಿ {reference} ರಚಿಸಿದ್ದೇನೆ.",
    },
    "invalid_reference": {
        "en": "That reference doesn't look right. It should look like MF-ABC123.",
        "hi": "वह संदर्भ सही नहीं लगता। यह MF-ABC123 जैसा होना चाहिए।",
        "kn": "ಆ ಉಲ್ಲೇಖ ಸರಿಯಾಗಿ ಕಾಣುತ್ತಿಲ್ಲ. ಅದು MF-ABC123 ನಂತೆ ಇರಬೇಕು.",
    },
    "choose_option": {
        "en": "Please choose one of the options below.",
        "hi": "कृपया नीचे दिए विकल्पों में से एक चुनें।",
        "kn": "ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಆಯ್ಕೆಗಳಲ್ಲಿ ಒಂದನ್ನು ಆರಿಸಿ.",
    },
}

QUICK_REPLIES = {
    "en": {
        "book": "Book appointment", "availability": "Check availability", "cancel": "Cancel appointment",
        "reschedule": "Reschedule", "departments": "Departments", "doctors": "Find a doctor",
        "hours": "Hospital hours", "human": "Talk to staff", "yes": "Yes", "no": "No",
        "today": "Today", "tomorrow": "Tomorrow", "any": "Any available doctor",
        "restart": "Start over", "main": "Main menu",
    },
    "hi": {
        "book": "अपॉइंटमेंट बुक करें", "availability": "उपलब्धता देखें", "cancel": "अपॉइंटमेंट रद्द करें",
        "reschedule": "अपॉइंटमेंट बदलें", "departments": "विभाग", "doctors": "डॉक्टर खोजें",
        "hours": "अस्पताल का समय", "human": "कर्मचारी से बात करें", "yes": "हाँ", "no": "नहीं",
        "today": "आज", "tomorrow": "कल", "any": "कोई भी उपलब्ध डॉक्टर",
        "restart": "फिर से शुरू करें", "main": "मुख्य मेनू",
    },
    "kn": {
        "book": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಕಾಯ್ದಿರಿಸಿ", "availability": "ಲಭ್ಯತೆ ಪರಿಶೀಲಿಸಿ", "cancel": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ರದ್ದು",
        "reschedule": "ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಬದಲಾಯಿಸಿ", "departments": "ವಿಭಾಗಗಳು", "doctors": "ವೈದ್ಯರನ್ನು ಹುಡುಕಿ",
        "hours": "ಆಸ್ಪತ್ರೆ ಸಮಯ", "human": "ಸಿಬ್ಬಂದಿ ಜೊತೆ ಮಾತನಾಡಿ", "yes": "ಹೌದು", "no": "ಇಲ್ಲ",
        "today": "ಇಂದು", "tomorrow": "ನಾಳೆ", "any": "ಯಾವುದೇ ಲಭ್ಯ ವೈದ್ಯರು",
        "restart": "ಮತ್ತೆ ಪ್ರಾರಂಭಿಸಿ", "main": "ಮುಖ್ಯ ಮೆನು",
    },
}

LANGUAGE_NAMES = {
    "en": {"en": "English", "hi": "हिन्दी", "kn": "ಕನ್ನಡ"},
    "hi": {"en": "अंग्रेज़ी", "hi": "हिन्दी", "kn": "कन्नड़"},
    "kn": {"en": "ಇಂಗ್ಲಿಷ್", "hi": "ಹಿಂದಿ", "kn": "ಕನ್ನಡ"},
}


def t(key: str, language: str = "en", **kwargs) -> str:
    lang = language if language in MESSAGES.get(key, {}) else "en"
    template = MESSAGES.get(key, {}).get(lang) or MESSAGES.get(key, {}).get("en", key)
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template


def quick(language: str, *keys: str) -> list[str]:
    lang = language if language in QUICK_REPLIES else "en"
    return [QUICK_REPLIES[lang][key] for key in keys if key in QUICK_REPLIES[lang]]


def department_name(department, language: str) -> str:
    if language == "hi" and department.name_hi:
        return department.name_hi
    if language == "kn" and department.name_kn:
        return department.name_kn
    return department.name
