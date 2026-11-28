"""Synthetic demo dataset. Everything here is fictional.

Run `python -m app.database.seed` for an idempotent seed, or
`python -m app.database.seed --reset` to rebuild the demo database.
"""
from __future__ import annotations

import sys
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.database.session import SessionLocal, engine
from app.models import (
    Appointment,
    AvailabilitySlot,
    Base,
    Conversation,
    ConversationMessage,
    Department,
    Doctor,
    Escalation,
    HospitalFAQ,
    Patient,
    StaffUser,
    utcnow,
)

HOSPITAL_TZ = timezone(timedelta(hours=5, minutes=30))

DEPARTMENTS = [
    {
        "slug": "cardiology",
        "name": "Cardiology",
        "name_hi": "हृदय रोग विभाग",
        "name_kn": "ಹೃದಯರೋಗ ವಿಭಾಗ",
        "description": "Heart health consultations, ECG review, blood-pressure management and cardiac follow-ups.",
        "location": "Block A, 2nd floor",
        "phone": "+91 80 4000 1201",
    },
    {
        "slug": "neurology",
        "name": "Neurology",
        "name_hi": "न्यूरोलॉजी विभाग",
        "name_kn": "ನ್ಯೂರೋಲಜಿ ವಿಭಾಗ",
        "description": "Consultations for headaches, migraine, memory concerns, nerve pain and seizure follow-ups.",
        "location": "Block B, 3rd floor",
        "phone": "+91 80 4000 1202",
    },
    {
        "slug": "orthopaedics",
        "name": "Orthopaedics",
        "name_hi": "अस्थि रोग विभाग",
        "name_kn": "ಮೂಳೆರೋಗ ವಿಭಾಗ",
        "description": "Bone, joint and sports-injury consultations, fracture follow-ups and physiotherapy referrals.",
        "location": "Block C, 1st floor",
        "phone": "+91 80 4000 1203",
    },
    {
        "slug": "dermatology",
        "name": "Dermatology",
        "name_hi": "त्वचा रोग विभाग",
        "name_kn": "ಚರ್ಮರೋಗ ವಿಭಾಗ",
        "description": "Skin, hair and nail consultations, allergy review and chronic skin condition follow-ups.",
        "location": "Block A, 4th floor",
        "phone": "+91 80 4000 1204",
    },
    {
        "slug": "paediatrics",
        "name": "Paediatrics",
        "name_hi": "बाल रोग विभाग",
        "name_kn": "ಮಕ್ಕಳರೋಗ ವಿಭಾಗ",
        "description": "Child health check-ups, vaccination schedules, growth monitoring and newborn follow-ups.",
        "location": "Block D, Ground floor",
        "phone": "+91 80 4000 1205",
    },
    {
        "slug": "general-medicine",
        "name": "General Medicine",
        "name_hi": "सामान्य चिकित्सा विभाग",
        "name_kn": "ಸಾಮಾನ್ಯ ವೈದ್ಯಕೀಯ ವಿಭಾಗ",
        "description": "General consultations for fever, infections, routine health checks and specialist referrals.",
        "location": "Block B, Ground floor",
        "phone": "+91 80 4000 1206",
    },
]

DOCTORS = [
    {
        "name": "Dr. Ananya Rao", "slug": "ananya-rao", "department": "cardiology",
        "specialization": "Interventional Cardiology", "qualifications": "MBBS, MD, DM (Cardiology)",
        "bio": "Senior cardiologist focused on preventive heart care and post-procedure follow-ups.",
        "languages": "English, Hindi, Kannada", "experience_years": 14, "consultation_fee": 900,
        "appointment_duration_minutes": 30, "available_days": "0,1,2,3,4,5,6",
    },
    {
        "name": "Dr. Vikram Menon", "slug": "vikram-menon", "department": "cardiology",
        "specialization": "Heart Failure & Echocardiography", "qualifications": "MBBS, MD, DNB",
        "bio": "Cardiologist with a special interest in echocardiography and hypertension.",
        "languages": "English, Malayalam, Hindi", "experience_years": 11, "consultation_fee": 800,
        "appointment_duration_minutes": 30, "available_days": "1,2,3,4,5",
    },
    {
        "name": "Dr. Priya Nair", "slug": "priya-nair", "department": "neurology",
        "specialization": "Headache & Epilepsy", "qualifications": "MBBS, MD, DM (Neurology)",
        "bio": "Neurologist treating migraine, epilepsy and nerve-related pain.",
        "languages": "English, Malayalam, Kannada", "experience_years": 12, "consultation_fee": 850,
        "appointment_duration_minutes": 30, "available_days": "0,1,2,3,4,5,6",
    },
    {
        "name": "Dr. Arjun Kulkarni", "slug": "arjun-kulkarni", "department": "neurology",
        "specialization": "Stroke & Movement Disorders", "qualifications": "MBBS, MD, DM",
        "bio": "Neurologist with experience in stroke rehabilitation and movement disorders.",
        "languages": "English, Hindi, Marathi", "experience_years": 9, "consultation_fee": 800,
        "appointment_duration_minutes": 45, "available_days": "1,3,4",
    },
    {
        "name": "Dr. Kavya Reddy", "slug": "kavya-reddy", "department": "orthopaedics",
        "specialization": "Joint Replacement & Sports Injury", "qualifications": "MBBS, MS (Orthopaedics)",
        "bio": "Orthopaedic surgeon focused on knee and shoulder rehabilitation.",
        "languages": "English, Telugu, Kannada", "experience_years": 13, "consultation_fee": 750,
        "appointment_duration_minutes": 30, "available_days": "0,1,2,3,4",
    },
    {
        "name": "Dr. Rohit Sharma", "slug": "rohit-sharma", "department": "orthopaedics",
        "specialization": "Spine & Fracture Care", "qualifications": "MBBS, MS, Fellowship in Spine",
        "bio": "Orthopaedic consultant for back pain and fracture follow-ups.",
        "languages": "English, Hindi", "experience_years": 10, "consultation_fee": 700,
        "appointment_duration_minutes": 30, "available_days": "1,2,4,5",
    },
    {
        "name": "Dr. Meera Iyer", "slug": "meera-iyer", "department": "dermatology",
        "specialization": "Clinical Dermatology & Allergy", "qualifications": "MBBS, MD (Dermatology)",
        "bio": "Dermatologist treating eczema, acne, hair loss and skin allergies.",
        "languages": "English, Tamil, Kannada", "experience_years": 8, "consultation_fee": 650,
        "appointment_duration_minutes": 20, "available_days": "0,2,3,4,5",
    },
    {
        "name": "Dr. Sameer Khan", "slug": "sameer-khan", "department": "dermatology",
        "specialization": "Cosmetic & Procedural Dermatology", "qualifications": "MBBS, DDVL",
        "bio": "Dermatologist with an interest in procedural and cosmetic skin care.",
        "languages": "English, Hindi, Urdu", "experience_years": 7, "consultation_fee": 700,
        "appointment_duration_minutes": 20, "available_days": "1,3,5",
    },
    {
        "name": "Dr. Nandini Rao", "slug": "nandini-rao", "department": "paediatrics",
        "specialization": "General Paediatrics & Newborn Care", "qualifications": "MBBS, MD (Paediatrics)",
        "bio": "Paediatrician supporting newborn care, growth checks and vaccinations.",
        "languages": "English, Kannada, Hindi", "experience_years": 12, "consultation_fee": 600,
        "appointment_duration_minutes": 25, "available_days": "0,1,2,3,4,5,6",
    },
    {
        "name": "Dr. Aditya Desai", "slug": "aditya-desai", "department": "paediatrics",
        "specialization": "Paediatric Respiratory Care", "qualifications": "MBBS, DCH, DNB",
        "bio": "Paediatric consultant for asthma, allergies and recurrent respiratory infections.",
        "languages": "English, Hindi, Gujarati", "experience_years": 9, "consultation_fee": 650,
        "appointment_duration_minutes": 25, "available_days": "1,2,4,5",
    },
    {
        "name": "Dr. Shalini Gupta", "slug": "shalini-gupta", "department": "general-medicine",
        "specialization": "Internal Medicine & Preventive Care", "qualifications": "MBBS, MD (Internal Medicine)",
        "bio": "Physician for routine health checks, infections and chronic condition follow-ups.",
        "languages": "English, Hindi, Kannada", "experience_years": 15, "consultation_fee": 500,
        "appointment_duration_minutes": 20, "available_days": "0,1,2,3,4,5,6",
    },
    {
        "name": "Dr. Manoj Patil", "slug": "manoj-patil", "department": "general-medicine",
        "specialization": "Diabetes & Lifestyle Medicine", "qualifications": "MBBS, MD",
        "bio": "General physician focused on diabetes, thyroid and lifestyle-related care.",
        "languages": "English, Marathi, Hindi", "experience_years": 10, "consultation_fee": 550,
        "appointment_duration_minutes": 20, "available_days": "0,1,2,3,4,5,6",
    },
]

FAQS = [
    ("hours", "What are the hospital timings?",
     "Our outpatient department (OPD) is open Monday to Saturday, 8:00 AM to 8:00 PM. The emergency department is open 24 hours, every day. Sunday OPD is limited to the general medicine walk-in clinic from 9:00 AM to 1:00 PM.",
     "OPD hours Monday to Saturday 8 AM to 8 PM. Emergency open 24/7. Sunday general medicine walk-in 9 AM to 1 PM.",
     "आउटपेशेंट विभाग (OPD) सोमवार से शनिवार, सुबह 8:00 से रात 8:00 तक खुला है। आपातकालीन विभाग 24 घंटे, हर दिन खुला है। रविवार को केवल सामान्य चिकित्सा वॉक-इन क्लिनिक सुबह 9:00 से दोपहर 1:00 तक है।",
     "ಒಪಿಡಿ ಸೋಮವಾರದಿಂದ ಶನಿವಾರ ಬೆಳಗ್ಗೆ 8 ರಿಂದ ರಾತ್ರಿ 8 ರವರೆಗೆ ತೆರೆದಿದೆ. ತುರ್ತು ವಿಭಾಗ 24/7 ತೆರೆದಿದೆ. ಭಾನುವಾರ ಸಾಮಾನ್ಯ ವೈದ್ಯಕೀಯ ವಾಕ್-ಇನ್ ಕ್ಲಿನಿಕ್ ಬೆಳಗ್ಗೆ 9 ರಿಂದ ಮಧ್ಯಾಹ್ನ 1 ರವರೆಗೆ.",
     "hours,timing,open,close,opening,sunday,opd,समय,खुला,बंद,रविवार,सोमवार,ಸಮಯ,ತೆರೆದ,ಮುಚ್ಚ,ಭಾನುವಾರ,ಒಪಿಡಿ"),
    ("location", "Where is the hospital located?",
     "MediFlow General Hospital is at 12 Health Avenue, Bengaluru 560001. It is a fictional address used for this demonstration. The main entrance is on Health Avenue, opposite the Metro station. All blocks are connected by the ground-floor corridor.",
     "MediFlow General Hospital, 12 Health Avenue, Bengaluru 560001 (demonstration address). Main entrance is opposite the Metro station.",
     "मेडीफ्लो जनरल अस्पताल, 12 हेल्थ एवेन्यू, बेंगलुरु 560001 (प्रदर्शन पता)। मुख्य प्रवेश द्वार मेट्रो स्टेशन के सामने है।",
     "ಮೆಡಿಫ್ಲೋ ಜನರಲ್ ಆಸ್ಪತ್ರೆ, 12 ಹೆಲ್ತ್ ಅವೆನ್ಯೂ, ಬೆಂಗಳೂರು 560001 (ಪ್ರದರ್ಶನ ವಿಳಾಸ). ಮುಖ್ಯ ಪ್ರವೇಶ ಮೆಟ್ರೋ ನಿಲ್ದಾಣದ ಎದುರು.",
     "location,address,where,metro,direction,पता,स्थान,कहाँ,ವಿಳಾಸ,ಎಲ್ಲಿ"),
    ("appointments", "How do I book an appointment?",
     "You can book through me here, 24/7, in English, Hindi or Kannada. I will show real available slots, collect the patient name and a contact number, and confirm the booking. You can also call the reception on +91 80 4000 1234 during OPD hours. Every confirmed booking gets an MF- reference.",
     "Book here 24/7 in English, Hindi or Kannada, or call reception on +91 80 4000 1234 during OPD hours. Confirmed bookings receive an MF- reference.",
     "यहां 24/7 अंग्रेज़ी, हिंदी या कन्नड़ में बुक करें, या ओपीडी समय में +91 80 4000 1234 पर कॉल करें। पक्की बुकिंग को MF- संदर्भ मिलता है।",
     "ಇಲ್ಲಿ 24/7 ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ ಅಥವಾ ಕನ್ನಡದಲ್ಲಿ ಕಾಯ್ದಿರಿಸಿ, ಅಥವಾ ಒಪಿಡಿ ಸಮಯದಲ್ಲಿ +91 80 4000 1234 ಗೆ ಕರೆ ಮಾಡಿ. ದೃಢೀಕೃತ ಬುಕಿಂಗ್ಗೆ MF- ಉಲ್ಲೇಖ ಸಿಗುತ್ತದೆ.",
     "appointment,book,booking,reference,अपॉइंटमेंट,बुक,संदर्भ,ಅಪಾಯಿಂಟ್ಮೆಂಟ್,ಬುಕ್,ಉಲ್ಲೇಖ"),
    ("visiting", "What are the visiting hours?",
     "General ward visiting hours are 10:00 AM to 12:00 PM and 5:00 PM to 7:00 PM. Only one visitor per patient is allowed at a time. The ICU has restricted visiting from 5:00 PM to 6:00 PM and requires nurse approval. Children under 12 may not visit inpatient wards.",
     "General wards: 10 AM to 12 PM and 5 PM to 7 PM, one visitor at a time. ICU: 5 PM to 6 PM with nurse approval. Children under 12 may not visit inpatient wards.",
     "सामान्य वार्ड: सुबह 10 से दोपहर 12 और शाम 5 से 7, एक समय में एक आगंतुक। आईसीयू: शाम 5 से 6, नर्स की अनुमति आवश्यक। 12 वर्ष से छोटे बच्चे भर्ती वार्ड में नहीं जा सकते।",
     "ಸಾಮಾನ್ಯ ವಾರ್ಡ್: ಬೆಳಗ್ಗೆ 10 ರಿಂದ ಮಧ್ಯಾಹ್ನ 12 ಮತ್ತು ಸಂಜೆ 5 ರಿಂದ 7, ಒಮ್ಮೆಗೆ ಒಬ್ಬ ಸಂದರ್ಶಕ. ಐಸಿಯು: ಸಂಜೆ 5 ರಿಂದ 6, ನರ್ಸ್ ಅನುಮತಿ ಅಗತ್ಯ. 12 ವರ್ಷದೊಳಗಿನ ಮಕ್ಕಳಿಗೆ ಪ್ರವೇಶ ಇಲ್ಲ.",
     "visiting,visitor,hours,icu,ward,मिलने,आगंतुक,समय,वार्ड,ಭೇಟಿ,ಸಂದರ್ಶಕ,ಸಮಯ,ವಾರ್ಡ್"),
    ("emergency", "What should I do in an emergency?",
     "The emergency department is open 24/7 on the ground floor of Block A. For an ambulance, call 108 immediately. If you are on campus, inform the security desk at the main gate. MediFlow AI cannot dispatch an ambulance or provide emergency treatment advice.",
     "Emergency is open 24/7, Block A ground floor. Call 108 for an ambulance. MediFlow AI cannot dispatch emergency services or give treatment advice.",
     "आपातकालीन विभाग ब्लॉक A के भूतल पर 24/7 खुला है। एम्बुलेंस के लिए तुरंत 108 पर कॉल करें। मेडीफ्लो AI एम्बुलेंस नहीं भेज सकता और इलाज की सलाह नहीं दे सकता।",
     "ತುರ್ತು ವಿಭಾಗ ಬ್ಲಾಕ್ A ನೆಲಮಹಡಿಯಲ್ಲಿ 24/7 ತೆರೆದಿದೆ. ಆಂಬುಲೆನ್ಸ್ಗಾಗಿ ತಕ್ಷಣ 108 ಗೆ ಕರೆ ಮಾಡಿ. ಮೆಡಿಫ್ಲೋ AI ಆಂಬುಲೆನ್ಸ್ ಕಳುಹಿಸಲು ಅಥವಾ ಚಿಕಿತ್ಸಾ ಸಲಹೆ ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ.",
     "emergency,ambulance,108,urgent,accident,आपातकाल,एम्बुलेंस,तुरंत,ದುರಂತ,ತುರ್ತು,ಆಂಬುಲೆನ್ಸ್"),
    ("pharmacy", "Is there a pharmacy in the hospital?",
     "Yes. The outpatient pharmacy is on the ground floor of Block B and is open 24 hours. It accepts cash, cards and UPI. Prescription medicines are dispensed only against a valid prescription from a registered clinician.",
     "Yes, the pharmacy is on Block B ground floor and open 24 hours. Cash, cards and UPI accepted. Prescription medicines require a valid prescription.",
     "हां, फार्मेसी ब्लॉक B के भूतल पर है और 24 घंटे खुली है। नकद, कार्ड और UPI स्वीकार किए जाते हैं। दवा के लिए वैध प्रिस्क्रिप्शन आवश्यक है।",
     "ಹೌದು, ಫಾರ್ಮಸಿ ಬ್ಲಾಕ್ B ನೆಲಮಹಡಿಯಲ್ಲಿ 24 ಗಂಟೆ ತೆರೆದಿದೆ. ನಗದು, ಕಾರ್ಡ್ ಮತ್ತು UPI ಸ್ವೀಕರಿಸಲಾಗುತ್ತದೆ. ಔಷಧಕ್ಕೆ ಮಾನ್ಯ ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಅಗತ್ಯ.",
     "pharmacy,medicine,chemist,drug,फार्मेसी,दवा,फार्मसಿ,ಔಷಧ,ಫಾರ್ಮಸಿ"),
    ("insurance", "Do you accept health insurance?",
     "Cashless admission is available for empanelled insurers. Please bring your policy card and a government photo ID. The insurance help desk is on the ground floor of Block A, 9:00 AM to 6:00 PM, Monday to Saturday. Final coverage is always confirmed by the insurer, not by MediFlow AI.",
     "Cashless admission for empanelled insurers. Bring your policy card and photo ID. Insurance desk: Block A ground floor, 9 AM to 6 PM, Mon-Sat. Final coverage is confirmed by the insurer.",
     "सूचीबद्ध बीमाकर्ताओं के लिए कैशलेस भर्ती उपलब्ध है। पॉलिसी कार्ड और फोटो आईडी लाएं। बीमा डेस्क: ब्लॉक A भूतल, सुबह 9 से शाम 6, सोम-शनि। अंतिम कवरेज बीमाकर्ता तय करता है।",
     "ಪಟ್ಟಿಯಲ್ಲಿರುವ ವಿಮಾದಾರರಿಗೆ ಕ್ಯಾಶ್ಲೆಸ್ ದಾಖಲಾತಿ ಇದೆ. ಪಾಲಿಸಿ ಕಾರ್ಡ್ ಮತ್ತು ಫೋಟೋ ಐಡಿ ತನ್ನಿ. ವಿಮೆ ಡೆಸ್ಕ್: ಬ್ಲಾಕ್ A ನೆಲಮಹಡಿ, ಬೆಳಗ್ಗೆ 9 ರಿಂದ ಸಂಜೆ 6, ಸೋಮ-ಶನಿ. ಅಂತಿಮ ಕವರೇಜ್ ವಿಮಾದಾರರಿಂದ ದೃಢೀಕರಣ.",
     "insurance,cashless,policy,claim,bima,बीमा,पॉलिसी,विमೆ,ವಿಮೆ,ಪಾಲಿಸಿ"),
    ("reports", "How do I collect my test reports?",
     "Most laboratory reports are ready within 24 to 48 hours. Collect printed reports from the diagnostics counter on Block B ground floor with your receipt and photo ID. Reports are not discussed over chat. Please book a follow-up with the treating doctor to review results.",
     "Most lab reports are ready in 24-48 hours. Collect them from the Block B diagnostics counter with your receipt and photo ID. Reports are not interpreted over chat; book a doctor follow-up.",
     "अधिकांश लैब रिपोर्ट 24-48 घंटों में तैयार होती हैं। ब्लॉक B भूतल के डायग्नोस्टिक्स काउंटर से रसीद और फोटो आईडी के साथ लें। चैट पर रिपोर्ट की व्याख्या नहीं की जाती; डॉक्टर से फॉलो-अप बुक करें।",
     "ಹೆಚ್ಚಿನ ಲ್ಯಾಬ್ ವರದಿಗಳು 24-48 ಗಂಟೆಗಳಲ್ಲಿ ಸಿದ್ಧ. ಬ್ಲಾಕ್ B ನೆಲಮಹಡಿಯ ಡಯಾಗ್ನೋಸ್ಟಿಕ್ಸ್ ಕೌಂಟರ್ನಲ್ಲಿ ರಸೀದಿ ಮತ್ತು ಫೋಟೋ ಐಡಿ ಜೊತೆ ಪಡೆಯಿರಿ. ಚಾಟ್ನಲ್ಲಿ ವರದಿ ವಿವರಣೆ ನೀಡಲಾಗುವುದಿಲ್ಲ; ವೈದ್ಯರ ಫಾಲೋ-ಅಪ್ ಕಾಯ್ದಿರಿಸಿ.",
     "report,reports,lab,test,result,रिपोर्ट,जांच,ಲ್ಯಾಬ್,ವರದಿ,ಪರೀಕ್ಷೆ"),
    ("parking", "Is parking available?",
     "Basement parking is available in Block C. The first two hours are free with a validated appointment or hospital receipt. Subsequent hours are charged at ₹30 per hour. Valet assistance is available at the main entrance from 8:00 AM to 8:00 PM.",
     "Basement parking in Block C. First two hours free with a validated appointment or receipt; then ₹30 per hour. Valet at the main entrance, 8 AM to 8 PM.",
     "ब्लॉक C में बेसमेंट पार्किंग उपलब्ध है। मान्य अपॉइंटमेंट या रसीद के साथ पहले दो घंटे मुफ्त, फिर ₹30 प्रति घंटा। मुख्य प्रवेश पर सुबह 8 से रात 8 तक वैलेट सेवा।",
     "ಬ್ಲಾಕ್ C ನಲ್ಲಿ ಬೇಸ್ಮೆಂಟ್ ಪಾರ್ಕಿಂಗ್ ಇದೆ. ಮಾನ್ಯ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಅಥವಾ ರಸೀದಿ ಜೊತೆ ಮೊದಲ ಎರಡು ಗಂಟೆ ಉಚಿತ, ನಂತರ ₹30 ಪ್ರತಿ ಗಂಟೆ. ಮುಖ್ಯ ಪ್ರವೇಶದಲ್ಲಿ ಬೆಳಗ್ಗೆ 8 ರಿಂದ ರಾತ್ರಿ 8 ರವರೆಗೆ ವ್ಯಾಲೆ ಸೇವೆ.",
     "parking,car,basement,valet,पार्किंग,गाड़ी,ಪಾರ್ಕಿಂಗ್,ಕಾರ್"),
    ("contact", "How can I contact the hospital?",
     "Reception: +91 80 4000 1234. Appointments and general enquiries: reception@mediflow.demo. Emergency: 108. The reception desk is in the main lobby, Block A ground floor. Phone lines are staffed 7:00 AM to 9:00 PM; MediFlow AI is available 24/7.",
     "Reception +91 80 4000 1234, reception@mediflow.demo, emergency 108. Reception desk: Block A ground floor. Phone lines 7 AM to 9 PM; MediFlow AI 24/7.",
     "रिसेप्शन: +91 80 4000 1234, reception@mediflow.demo, आपातकाल 108। रिसेप्शन डेस्क: ब्लॉक A भूतल। फोन लाइन सुबह 7 से रात 9; मेडीफ्लो AI 24/7।",
     "ಸ್ವಾಗತ: +91 80 4000 1234, reception@mediflow.demo, ತುರ್ತು 108. ಸ್ವಾಗತ ಡೆಸ್ಕ್: ಬ್ಲಾಕ್ A ನೆಲಮಹಡಿ. ಫೋನ್ ಬೆಳಗ್ಗೆ 7 ರಿಂದ ರಾತ್ರಿ 9; ಮೆಡಿಫ್ಲೋ AI 24/7.",
     "contact,phone,call,email,reception,संपर्क,फोन,ईमेल,ಸಂಪರ್ಕ,ಫೋನ್,ಇಮೇಲ್"),
    ("payment", "What payment methods are accepted?",
     "The hospital accepts cash, debit cards, credit cards and UPI. Cashless insurance is available for empanelled insurers. Consultation fees are payable at the billing counter or at the department reception before the appointment.",
     "Cash, debit card, credit card and UPI are accepted. Cashless insurance for empanelled insurers. Consultation fees are payable at billing or the department reception before the appointment.",
     "नकद, डेबिट कार्ड, क्रेडिट कार्ड और UPI स्वीकार किए जाते हैं। सूचीबद्ध बीमाकर्ताओं के लिए कैशलेस सुविधा। परामर्श शुल्क बिलिंग काउंटर या विभाग रिसेप्शन पर अपॉइंटमेंट से पहले देना होगा।",
     "ನಗದು, ಡೆಬಿಟ್ ಕಾರ್ಡ್, ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಮತ್ತು UPI ಸ್ವೀಕರಿಸಲಾಗುತ್ತದೆ. ಪಟ್ಟಿಯಲ್ಲಿರುವ ವಿಮಾದಾರರಿಗೆ ಕ್ಯಾಶ್ಲೆಸ್. ಸಲಹಾ ಶುಲ್ಕವನ್ನು ಬಿಲ್ಲಿಂಗ್ ಕೌಂಟರ್ ಅಥವಾ ವಿಭಾಗ ಸ್ವಾಗತದಲ್ಲಿ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ಗೆ ಮೊದಲು ಪಾವತಿಸಬೇಕು.",
     "payment,pay,fee,cash,card,upi,billing,भुगतान,शुल्क,पैसा,ಪಾವತಿ,ಶುಲ್ಕ,ಹಣ"),
]

SLOT_TIMES = [(9, 0), (10, 0), (11, 30), (14, 30), (16, 0)]
DEMO_APPOINTMENTS = [
    # (doctor_slug, day_offset, time, patient_name, contact, status, reference, language)
    ("ananya-rao", -3, (10, 0), "Rohan Mehta", "+919800000101", "completed", "MF-DEMO01", "en"),
    ("priya-nair", -3, (11, 30), "Sunita Devi", "+919800000102", "completed", "MF-DEMO02", "hi"),
    ("kavya-reddy", -2, (9, 0), "Imran Pasha", "+919800000103", "completed", "MF-DEMO03", "en"),
    ("meera-iyer", -2, (14, 30), "Lakshmi Hegde", "+919800000104", "completed", "MF-DEMO04", "kn"),
    ("shalini-gupta", -1, (10, 0), "Arun Kumar", "+919800000105", "completed", "MF-DEMO05", "en"),
    ("nandini-rao", -1, (16, 0), "Fatima Sheikh", "+919800000106", "cancelled", "MF-DEMO06", "hi"),
    ("ananya-rao", 0, (16, 0), "Deepa Krishnan", "+919800000107", "confirmed", "MF-DEMO07", "en"),
    ("manoj-patil", 0, (14, 30), "Suresh Babu", "+919800000108", "confirmed", "MF-DEMO08", "kn"),
    ("priya-nair", 0, (10, 0), "Neha Verma", "+919800000109", "completed", "MF-DEMO09", "hi"),
    ("kavya-reddy", 1, (9, 0), "Rahul Jain", "+919800000110", "confirmed", "MF-DEMO10", "en"),
    ("meera-iyer", 1, (11, 30), "Anita Das", "+919800000111", "confirmed", "MF-DEMO11", "en"),
    ("shalini-gupta", 1, (14, 30), "Vikram Singh", "+919800000112", "confirmed", "MF-DEMO12", "hi"),
    ("nandini-rao", 2, (10, 0), "Meghana Rao", "+919800000113", "confirmed", "MF-DEMO13", "kn"),
    ("arjun-kulkarni", 2, (11, 30), "Joseph Mathew", "+919800000114", "cancelled", "MF-DEMO14", "en"),
]


def _local_to_utc(day: date, hour: int, minute: int) -> datetime:
    local = datetime.combine(day, time(hour, minute), tzinfo=HOSPITAL_TZ)
    return local.astimezone(timezone.utc).replace(tzinfo=None)


def _local_today() -> date:
    return datetime.now(HOSPITAL_TZ).date()


def _seed_departments(db: Session) -> dict[str, Department]:
    result: dict[str, Department] = {}
    for item in DEPARTMENTS:
        department = Department(**item)
        db.add(department)
        result[item["slug"]] = department
    db.flush()
    return result


def _seed_doctors(db: Session, departments: dict[str, Department]) -> dict[str, Doctor]:
    result: dict[str, Doctor] = {}
    for item in DOCTORS:
        data = dict(item)
        department_slug = data.pop("department")
        doctor = Doctor(**data, department_id=departments[department_slug].id)
        db.add(doctor)
        result[item["slug"]] = doctor
    db.flush()
    return result


def _seed_slots(db: Session, doctors: dict[str, Doctor]) -> dict[tuple[int, datetime], AvailabilitySlot]:
    today = _local_today()
    slots: dict[tuple[int, datetime], AvailabilitySlot] = {}
    for doctor in doctors.values():
        days = {int(day) for day in doctor.available_days.split(",") if day.strip().isdigit()}
        for offset in range(-7, 14):
            day = today + timedelta(days=offset)
            if day.weekday() not in days:
                continue
            for hour, minute in SLOT_TIMES:
                start = _local_to_utc(day, hour, minute)
                end = start + timedelta(minutes=doctor.appointment_duration_minutes)
                slot = AvailabilitySlot(
                    doctor_id=doctor.id,
                    start_time=start,
                    end_time=end,
                    status="available",
                )
                db.add(slot)
                slots[(doctor.id, start)] = slot
    db.flush()
    return slots


def _seed_faqs(db: Session) -> None:
    # Each tuple carries a long English answer plus a short English summary that is
    # kept for reference; the assistant answers with the long approved version.
    for topic, question_en, answer_en, _short_en, answer_hi, answer_kn, keywords in FAQS:
        db.add(HospitalFAQ(topic=topic, question=question_en, answer=answer_en, language="en", keywords=keywords, source="Hospital information desk (approved)"))
        db.add(HospitalFAQ(topic=topic, question=question_en, answer=answer_hi, language="hi", keywords=keywords, source="Hospital information desk (approved)"))
        db.add(HospitalFAQ(topic=topic, question=question_en, answer=answer_kn, language="kn", keywords=keywords, source="Hospital information desk (approved)"))


def _seed_appointments(db: Session, doctors: dict[str, Doctor], slots: dict[tuple[int, datetime], AvailabilitySlot]) -> None:
    today = _local_today()
    for slug, offset, (hour, minute), name, contact, status, reference, language in DEMO_APPOINTMENTS:
        doctor = doctors[slug]
        start = _local_to_utc(today + timedelta(days=offset), hour, minute)
        slot = slots.get((doctor.id, start))
        if slot is None:
            continue
        patient = db.scalar(select(Patient).where(Patient.contact == contact))
        if patient is None:
            patient = Patient(name=name, contact=contact, preferred_language=language)
            db.add(patient)
            db.flush()
        slot.status = "booked"
        db.add(
            Appointment(
                patient_id=patient.id,
                doctor_id=doctor.id,
                slot_id=slot.id,
                appointment_reference=reference,
                status=status,
                reason="Synthetic demo appointment",
                created_at=start - timedelta(days=1),
                updated_at=start - timedelta(days=1),
                cancelled_at=start - timedelta(days=2) if status == "cancelled" else None,
            )
        )
        if status == "cancelled":
            slot.status = "available"


def _seed_conversations(db: Session, doctors: dict[str, Doctor]) -> None:
    ananya = doctors["ananya-rao"]
    shalini = doctors["shalini-gupta"]
    now = utcnow()

    demo_one = Conversation(
        channel="web", language="en", started_at=now - timedelta(hours=3),
        ended_at=now - timedelta(hours=2, minutes=50), status="completed",
        intent="BOOK_APPOINTMENT", stage="BOOK_COMPLETED", ai_provider="demo-rules",
        summary="Booked MF-DEMO07 with Dr. Ananya Rao after confirming a 4:00 PM cardiology slot.",
        collected={"last_reference": "MF-DEMO07"},
    )
    demo_two = Conversation(
        channel="web", language="hi", started_at=now - timedelta(hours=2),
        status="escalated", intent="URGENT_CONCERN", stage="ESCALATED",
        escalation_status="pending", ai_provider="demo-rules",
        summary="Patient described severe chest pain. Emergency guidance given and a priority escalation was created.",
        collected={},
    )
    demo_three = Conversation(
        channel="web", language="kn", started_at=now - timedelta(minutes=40),
        ended_at=now - timedelta(minutes=35), status="completed",
        intent="HOSPITAL_FAQ", stage="IDLE", ai_provider="demo-rules",
        summary="Answered a Kannada question about hospital timings from the approved FAQ.",
        collected={},
    )
    db.add_all([demo_one, demo_two, demo_three])
    db.flush()

    db.add_all([
        ConversationMessage(conversation_id=demo_one.id, role="patient", message="I want to book a cardiology appointment for today.", timestamp=now - timedelta(hours=3)),
        ConversationMessage(conversation_id=demo_one.id, role="assistant", message="Available appointments for Cardiology today: 1. 4:00 PM — Dr. Ananya Rao. Reply with the option number.", timestamp=now - timedelta(hours=2, minutes=58)),
        ConversationMessage(conversation_id=demo_one.id, role="patient", message="1. My name is Deepa Krishnan, phone 9800000107", timestamp=now - timedelta(hours=2, minutes=55)),
        ConversationMessage(conversation_id=demo_one.id, role="assistant", message="Your appointment is confirmed. Reference MF-DEMO07.", timestamp=now - timedelta(hours=2, minutes=50), intent="BOOK_APPOINTMENT"),
        ConversationMessage(conversation_id=demo_two.id, role="patient", message="मेरे सीने में बहुत दर्द है और सांस नहीं आ रही है", timestamp=now - timedelta(hours=2)),
        ConversationMessage(conversation_id=demo_two.id, role="assistant", message="This sounds like a medical emergency. Please call 108 immediately. A priority request has been added to the staff dashboard.", timestamp=now - timedelta(hours=2), intent="URGENT_CONCERN"),
        ConversationMessage(conversation_id=demo_three.id, role="patient", message="ಆಸ್ಪತ್ರೆಯ ಸಮಯ ಏನು?", timestamp=now - timedelta(minutes=40)),
        ConversationMessage(conversation_id=demo_three.id, role="assistant", message="ಒಪಿಡಿ ಸೋಮವಾರದಿಂದ ಶನಿವಾರ ಬೆಳಗ್ಗೆ 8 ರಿಂದ ರಾತ್ರಿ 8 ರವರೆಗೆ ತೆರೆದಿದೆ. ತುರ್ತು ವಿಭಾಗ 24/7 ಲಭ್ಯ.", timestamp=now - timedelta(minutes=35), intent="HOSPITAL_FAQ"),
    ])

    db.add(
        Escalation(
            reference="ESC-DEMO01",
            conversation_id=demo_two.id,
            reason="Possible medical emergency: chest pain, difficulty breathing",
            priority="urgent",
            status="pending",
            summary="patient: मेरे सीने में बहुत दर्द है और सांस नहीं आ रही है\nassistant: Emergency guidance given; advised calling 108 and created this priority request.",
            created_at=now - timedelta(hours=2),
        )
    )
    db.add(
        Escalation(
            reference="ESC-DEMO02",
            conversation_id=demo_one.id,
            reason="Patient asked to speak to a receptionist about an invoice",
            priority="normal",
            status="resolved",
            assigned_staff="Demo Receptionist",
            summary="Synthetic resolved escalation used to demonstrate status filters.",
            created_at=now - timedelta(days=1),
            updated_at=now - timedelta(hours=20),
        )
    )


def seed_all(db: Session) -> bool:
    """Seed once. Returns True when data was inserted."""
    if db.scalar(select(Department.id).limit(1)):
        return False

    departments = _seed_departments(db)
    doctors = _seed_doctors(db, departments)
    slots = _seed_slots(db, doctors)
    _seed_faqs(db)
    _seed_appointments(db, doctors, slots)
    _seed_conversations(db, doctors)

    staff = db.scalar(select(StaffUser).where(StaffUser.email == settings.staff_email.lower()))
    if staff is None:
        db.add(
            StaffUser(
                name=settings.staff_name,
                email=settings.staff_email.lower(),
                password_hash=hash_password(settings.staff_password),
                role="receptionist",
            )
        )
    db.commit()
    return True


def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_all(db)


def main() -> None:
    if "--reset" in sys.argv:
        reset_database()
        print("Demo database reset and reseeded.")
        return
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        inserted = seed_all(db)
        print("Demo data seeded." if inserted else "Database already contains demo data; nothing to do.")


if __name__ == "__main__":
    main()
