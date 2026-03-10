#!/usr/bin/env python3
"""
Seed script to populate the admin database with initial data.

Run from project root:
    python backend/scripts/seed_data.py

Or with optional flags:
    python backend/scripts/seed_data.py --clear  # Clear existing data first
    python backend/scripts/seed_data.py --dry-run  # Preview without writing
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Add backend to path
SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

DATA_DIR = PROJECT_ROOT / "data"


def get_metadata() -> dict[str, Any]:
    return {
        "version": 1,
        "last_updated": datetime.utcnow().isoformat()
    }


# =============================================================================
# CATEGORIES - Body systems and medical domains
# =============================================================================
CATEGORIES = [
    {
        "id": "cat_respiratory",
        "name": "Respiratory",
        "description": "Conditions affecting the lungs, airways, and breathing. Includes asthma, bronchitis, pneumonia, COPD, and respiratory infections.",
        "status": "active"
    },
    {
        "id": "cat_cardiovascular",
        "name": "Cardiovascular",
        "description": "Conditions affecting the heart and blood vessels. Includes hypertension, heart disease, arrhythmias, and circulatory disorders.",
        "status": "active"
    },
    {
        "id": "cat_digestive",
        "name": "Digestive / Gastrointestinal",
        "description": "Conditions affecting the stomach, intestines, liver, and digestive system. Includes GERD, IBS, gastritis, and food intolerances.",
        "status": "active"
    },
    {
        "id": "cat_musculoskeletal",
        "name": "Musculoskeletal",
        "description": "Conditions affecting muscles, bones, joints, and connective tissues. Includes arthritis, back pain, sprains, and injuries.",
        "status": "active"
    },
    {
        "id": "cat_neurological",
        "name": "Neurological",
        "description": "Conditions affecting the brain, spinal cord, and nerves. Includes migraines, epilepsy, neuropathy, and cognitive disorders.",
        "status": "active"
    },
    {
        "id": "cat_dermatological",
        "name": "Dermatological / Skin",
        "description": "Conditions affecting the skin, hair, and nails. Includes eczema, psoriasis, acne, rashes, and skin infections.",
        "status": "active"
    },
    {
        "id": "cat_endocrine",
        "name": "Endocrine / Metabolic",
        "description": "Conditions affecting hormones and metabolism. Includes diabetes, thyroid disorders, and metabolic syndrome.",
        "status": "active"
    },
    {
        "id": "cat_ent",
        "name": "ENT (Ear, Nose, Throat)",
        "description": "Conditions affecting ears, nose, throat, and sinuses. Includes sinusitis, ear infections, sore throat, and allergies.",
        "status": "active"
    },
    {
        "id": "cat_eye",
        "name": "Ophthalmological / Eye",
        "description": "Conditions affecting the eyes and vision. Includes conjunctivitis, dry eyes, eye strain, and vision problems.",
        "status": "active"
    },
    {
        "id": "cat_urological",
        "name": "Urological",
        "description": "Conditions affecting the urinary system and kidneys. Includes UTIs, kidney stones, and bladder issues.",
        "status": "active"
    },
    {
        "id": "cat_mental_health",
        "name": "Mental Health",
        "description": "Conditions affecting mental and emotional wellbeing. Includes anxiety, depression, stress, and sleep disorders.",
        "status": "active"
    },
    {
        "id": "cat_infectious",
        "name": "Infectious Diseases",
        "description": "Conditions caused by pathogens. Includes common cold, flu, COVID-19, and other viral/bacterial infections.",
        "status": "active"
    },
    {
        "id": "cat_allergic",
        "name": "Allergic / Immunological",
        "description": "Conditions related to allergies and immune responses. Includes hay fever, food allergies, and autoimmune conditions.",
        "status": "active"
    },
    {
        "id": "cat_reproductive",
        "name": "Reproductive / Sexual Health",
        "description": "Conditions affecting reproductive organs and sexual health. Includes menstrual disorders and reproductive concerns.",
        "status": "active"
    },
    {
        "id": "cat_general",
        "name": "General / Systemic",
        "description": "General symptoms and conditions that affect multiple body systems or don't fit a specific category.",
        "status": "active"
    },
]


# =============================================================================
# SYMPTOMS - Common symptoms organized by category
# =============================================================================
SYMPTOMS = [
    # Respiratory
    {"id": "sym_cough", "name": "Cough", "category_id": "cat_respiratory", "overview": "A reflex action to clear the airways of mucus, irritants, or foreign particles.", "patient_phrases": ["I've been coughing", "Can't stop coughing", "Hacking cough"], "synonyms": ["Tussis"]},
    {"id": "sym_shortness_of_breath", "name": "Shortness of Breath", "category_id": "cat_respiratory", "overview": "Difficulty breathing or feeling like you can't get enough air.", "patient_phrases": ["Hard to breathe", "Out of breath", "Can't catch my breath", "Breathless"], "synonyms": ["Dyspnea", "Breathlessness"]},
    {"id": "sym_wheezing", "name": "Wheezing", "category_id": "cat_respiratory", "overview": "A high-pitched whistling sound when breathing, usually during exhalation.", "patient_phrases": ["Whistling when I breathe", "Squeaky breathing"], "synonyms": []},
    {"id": "sym_chest_tightness", "name": "Chest Tightness", "category_id": "cat_respiratory", "overview": "A feeling of pressure or constriction in the chest area.", "patient_phrases": ["Chest feels tight", "Pressure in my chest", "Chest congestion"], "synonyms": []},
    {"id": "sym_sputum_production", "name": "Sputum/Phlegm Production", "category_id": "cat_respiratory", "overview": "Production of mucus from the respiratory tract.", "patient_phrases": ["Coughing up mucus", "Phlegm", "Productive cough"], "synonyms": ["Expectoration"]},
    {"id": "sym_nasal_congestion", "name": "Nasal Congestion", "category_id": "cat_respiratory", "overview": "Blocked or stuffy nose due to swollen nasal tissues.", "patient_phrases": ["Stuffy nose", "Blocked nose", "Can't breathe through nose"], "synonyms": ["Stuffiness", "Blocked nose"]},
    {"id": "sym_runny_nose", "name": "Runny Nose", "category_id": "cat_respiratory", "overview": "Excess drainage of mucus from the nose.", "patient_phrases": ["Nose is running", "Dripping nose", "Nose won't stop running"], "synonyms": ["Rhinorrhea"]},
    {"id": "sym_sneezing", "name": "Sneezing", "category_id": "cat_respiratory", "overview": "Involuntary expulsion of air from the nose and mouth.", "patient_phrases": ["Can't stop sneezing", "Sneezing a lot"], "synonyms": ["Sternutation"]},

    # Cardiovascular
    {"id": "sym_chest_pain", "name": "Chest Pain", "category_id": "cat_cardiovascular", "overview": "Pain or discomfort in the chest area that may indicate heart or other issues.", "patient_phrases": ["My chest hurts", "Pain in my chest", "Chest discomfort"], "synonyms": ["Angina", "Thoracic pain"]},
    {"id": "sym_palpitations", "name": "Heart Palpitations", "category_id": "cat_cardiovascular", "overview": "Awareness of heartbeat, feeling like heart is racing, pounding, or skipping beats.", "patient_phrases": ["Heart is racing", "Heart fluttering", "Skipping beats", "Heart pounding"], "synonyms": ["Racing heart"]},
    {"id": "sym_dizziness", "name": "Dizziness", "category_id": "cat_cardiovascular", "overview": "Feeling lightheaded, unsteady, or like the room is spinning.", "patient_phrases": ["Feel dizzy", "Lightheaded", "Room is spinning", "Unsteady"], "synonyms": ["Lightheadedness", "Vertigo"]},
    {"id": "sym_fainting", "name": "Fainting/Near Fainting", "category_id": "cat_cardiovascular", "overview": "Brief loss of consciousness or feeling like you might pass out.", "patient_phrases": ["Passed out", "Almost fainted", "Blacked out"], "synonyms": ["Syncope"]},
    {"id": "sym_swelling_legs", "name": "Leg/Ankle Swelling", "category_id": "cat_cardiovascular", "overview": "Fluid accumulation causing swelling in legs, ankles, or feet.", "patient_phrases": ["Swollen ankles", "Legs are puffy", "Feet swelling"], "synonyms": ["Peripheral edema", "Pedal edema"]},

    # Digestive
    {"id": "sym_nausea", "name": "Nausea", "category_id": "cat_digestive", "overview": "Feeling of wanting to vomit or stomach upset.", "patient_phrases": ["Feel sick", "Queasy", "Feel like throwing up", "Stomach is upset"], "synonyms": ["Queasiness"]},
    {"id": "sym_vomiting", "name": "Vomiting", "category_id": "cat_digestive", "overview": "Forceful expulsion of stomach contents through the mouth.", "patient_phrases": ["Throwing up", "Been sick", "Vomiting"], "synonyms": ["Emesis"]},
    {"id": "sym_diarrhea", "name": "Diarrhea", "category_id": "cat_digestive", "overview": "Loose, watery stools occurring more frequently than normal.", "patient_phrases": ["Loose stools", "Running to bathroom", "Watery bowel movements"], "synonyms": ["Loose stools"]},
    {"id": "sym_constipation", "name": "Constipation", "category_id": "cat_digestive", "overview": "Difficulty passing stools or infrequent bowel movements.", "patient_phrases": ["Can't go to bathroom", "Hard stools", "Haven't gone in days"], "synonyms": []},
    {"id": "sym_abdominal_pain", "name": "Abdominal Pain", "category_id": "cat_digestive", "overview": "Pain or discomfort in the stomach or belly area.", "patient_phrases": ["Stomach hurts", "Belly pain", "Cramps", "Tummy ache"], "synonyms": ["Stomach pain", "Belly ache"]},
    {"id": "sym_bloating", "name": "Bloating", "category_id": "cat_digestive", "overview": "Feeling of fullness or swelling in the abdominal area.", "patient_phrases": ["Feel bloated", "Stomach feels full", "Distended belly"], "synonyms": ["Abdominal distension"]},
    {"id": "sym_heartburn", "name": "Heartburn", "category_id": "cat_digestive", "overview": "Burning sensation in the chest, often after eating.", "patient_phrases": ["Burning in chest", "Acid reflux", "Indigestion"], "synonyms": ["Pyrosis", "Acid reflux"]},
    {"id": "sym_loss_of_appetite", "name": "Loss of Appetite", "category_id": "cat_digestive", "overview": "Reduced desire to eat or lack of hunger.", "patient_phrases": ["Not hungry", "Don't feel like eating", "No appetite"], "synonyms": ["Anorexia"]},

    # Musculoskeletal
    {"id": "sym_back_pain", "name": "Back Pain", "category_id": "cat_musculoskeletal", "overview": "Pain in the upper, middle, or lower back.", "patient_phrases": ["My back hurts", "Back is killing me", "Sore back"], "synonyms": ["Dorsalgia"]},
    {"id": "sym_joint_pain", "name": "Joint Pain", "category_id": "cat_musculoskeletal", "overview": "Pain in one or more joints of the body.", "patient_phrases": ["Joints hurt", "Achy joints", "Stiff joints"], "synonyms": ["Arthralgia"]},
    {"id": "sym_muscle_pain", "name": "Muscle Pain", "category_id": "cat_musculoskeletal", "overview": "Pain or aching in muscles.", "patient_phrases": ["Muscles ache", "Sore muscles", "Body aches"], "synonyms": ["Myalgia"]},
    {"id": "sym_stiffness", "name": "Joint/Muscle Stiffness", "category_id": "cat_musculoskeletal", "overview": "Reduced range of motion or difficulty moving joints/muscles.", "patient_phrases": ["Feel stiff", "Hard to move", "Tight muscles"], "synonyms": []},
    {"id": "sym_neck_pain", "name": "Neck Pain", "category_id": "cat_musculoskeletal", "overview": "Pain or discomfort in the neck area.", "patient_phrases": ["Neck hurts", "Stiff neck", "Neck is sore"], "synonyms": ["Cervicalgia"]},
    {"id": "sym_swelling_joint", "name": "Joint Swelling", "category_id": "cat_musculoskeletal", "overview": "Visible swelling around a joint.", "patient_phrases": ["Joint is swollen", "Puffy joint", "Swelling around knee/elbow"], "synonyms": []},

    # Neurological
    {"id": "sym_headache", "name": "Headache", "category_id": "cat_neurological", "overview": "Pain in any region of the head.", "patient_phrases": ["Head hurts", "Pounding headache", "Head is throbbing"], "synonyms": ["Cephalalgia"]},
    {"id": "sym_migraine", "name": "Migraine", "category_id": "cat_neurological", "overview": "Severe headache often with nausea, sensitivity to light and sound.", "patient_phrases": ["Migraine attack", "Severe headache", "Throbbing head pain"], "synonyms": []},
    {"id": "sym_numbness", "name": "Numbness", "category_id": "cat_neurological", "overview": "Loss of sensation in a part of the body.", "patient_phrases": ["Can't feel my hand", "Numb feeling", "Pins and needles"], "synonyms": ["Paresthesia"]},
    {"id": "sym_tingling", "name": "Tingling", "category_id": "cat_neurological", "overview": "Prickling or tingling sensation, often in extremities.", "patient_phrases": ["Pins and needles", "Tingling sensation", "Prickling feeling"], "synonyms": ["Paresthesia"]},
    {"id": "sym_tremor", "name": "Tremor", "category_id": "cat_neurological", "overview": "Involuntary shaking of part of the body.", "patient_phrases": ["Hands shaking", "Trembling", "Shaky hands"], "synonyms": ["Shaking"]},
    {"id": "sym_memory_problems", "name": "Memory Problems", "category_id": "cat_neurological", "overview": "Difficulty remembering things or confusion.", "patient_phrases": ["Forgetful", "Can't remember", "Memory issues"], "synonyms": ["Cognitive impairment"]},

    # Dermatological
    {"id": "sym_rash", "name": "Skin Rash", "category_id": "cat_dermatological", "overview": "Change in skin color or texture, may include redness, bumps, or patches.", "patient_phrases": ["Got a rash", "Skin is breaking out", "Red patches"], "synonyms": ["Dermatitis", "Exanthem"]},
    {"id": "sym_itching", "name": "Itching", "category_id": "cat_dermatological", "overview": "Irritating sensation that makes you want to scratch.", "patient_phrases": ["Skin is itchy", "Can't stop scratching", "Itchiness"], "synonyms": ["Pruritus"]},
    {"id": "sym_dry_skin", "name": "Dry Skin", "category_id": "cat_dermatological", "overview": "Skin that feels rough, flaky, or lacks moisture.", "patient_phrases": ["Skin is dry", "Flaky skin", "Cracked skin"], "synonyms": ["Xerosis"]},
    {"id": "sym_hives", "name": "Hives", "category_id": "cat_dermatological", "overview": "Raised, itchy welts on the skin.", "patient_phrases": ["Bumps on skin", "Welts", "Itchy bumps"], "synonyms": ["Urticaria"]},
    {"id": "sym_skin_discoloration", "name": "Skin Discoloration", "category_id": "cat_dermatological", "overview": "Changes in skin color - darker, lighter, or different hue.", "patient_phrases": ["Skin color changed", "Dark patches", "Pale spots"], "synonyms": []},

    # Endocrine/Metabolic
    {"id": "sym_excessive_thirst", "name": "Excessive Thirst", "category_id": "cat_endocrine", "overview": "Feeling thirsty more than usual despite drinking fluids.", "patient_phrases": ["Always thirsty", "Can't quench thirst", "Drinking a lot"], "synonyms": ["Polydipsia"]},
    {"id": "sym_frequent_urination", "name": "Frequent Urination", "category_id": "cat_endocrine", "overview": "Need to urinate more often than normal.", "patient_phrases": ["Peeing a lot", "Going to bathroom frequently", "Always need to pee"], "synonyms": ["Polyuria"]},
    {"id": "sym_unexplained_weight_loss", "name": "Unexplained Weight Loss", "category_id": "cat_endocrine", "overview": "Losing weight without trying or changing diet/exercise.", "patient_phrases": ["Losing weight", "Clothes are loose", "Lost weight without trying"], "synonyms": []},
    {"id": "sym_weight_gain", "name": "Unexplained Weight Gain", "category_id": "cat_endocrine", "overview": "Gaining weight without changes in diet or activity.", "patient_phrases": ["Gaining weight", "Putting on weight", "Clothes getting tight"], "synonyms": []},
    {"id": "sym_increased_hunger", "name": "Increased Hunger", "category_id": "cat_endocrine", "overview": "Feeling hungrier than usual despite eating normally.", "patient_phrases": ["Always hungry", "Can't stop eating", "Constantly hungry"], "synonyms": ["Polyphagia"]},

    # ENT
    {"id": "sym_sore_throat", "name": "Sore Throat", "category_id": "cat_ent", "overview": "Pain, scratchiness, or irritation in the throat.", "patient_phrases": ["Throat hurts", "Scratchy throat", "Pain when swallowing"], "synonyms": ["Pharyngitis"]},
    {"id": "sym_ear_pain", "name": "Ear Pain", "category_id": "cat_ent", "overview": "Pain in or around the ear.", "patient_phrases": ["Ear hurts", "Earache", "Pain in my ear"], "synonyms": ["Otalgia"]},
    {"id": "sym_hearing_loss", "name": "Hearing Difficulty", "category_id": "cat_ent", "overview": "Reduced ability to hear or muffled hearing.", "patient_phrases": ["Can't hear well", "Hearing muffled", "Hard of hearing"], "synonyms": ["Hearing impairment"]},
    {"id": "sym_tinnitus", "name": "Ringing in Ears", "category_id": "cat_ent", "overview": "Hearing sounds (ringing, buzzing) without external source.", "patient_phrases": ["Ears are ringing", "Buzzing in ears", "Constant noise in ear"], "synonyms": ["Tinnitus"]},
    {"id": "sym_hoarseness", "name": "Hoarseness", "category_id": "cat_ent", "overview": "Abnormal voice changes, raspy or strained voice.", "patient_phrases": ["Voice is hoarse", "Lost my voice", "Raspy voice"], "synonyms": ["Dysphonia"]},
    {"id": "sym_sinus_pressure", "name": "Sinus Pressure", "category_id": "cat_ent", "overview": "Pressure or pain in the forehead, cheeks, or around eyes.", "patient_phrases": ["Face pressure", "Sinus pain", "Pressure in my face"], "synonyms": []},
    {"id": "sym_post_nasal_drip", "name": "Post-Nasal Drip", "category_id": "cat_ent", "overview": "Mucus dripping down the back of the throat.", "patient_phrases": ["Mucus in throat", "Drainage in throat", "Keeps dripping down throat"], "synonyms": []},

    # Eye
    {"id": "sym_eye_redness", "name": "Red Eyes", "category_id": "cat_eye", "overview": "Redness or bloodshot appearance of the eyes.", "patient_phrases": ["Eyes are red", "Bloodshot eyes", "Pink eye"], "synonyms": ["Conjunctival injection"]},
    {"id": "sym_eye_pain", "name": "Eye Pain", "category_id": "cat_eye", "overview": "Pain in or around the eye.", "patient_phrases": ["Eye hurts", "Pain in my eye", "Eyes aching"], "synonyms": []},
    {"id": "sym_blurred_vision", "name": "Blurred Vision", "category_id": "cat_eye", "overview": "Lack of sharpness in vision.", "patient_phrases": ["Can't see clearly", "Vision is blurry", "Things look fuzzy"], "synonyms": []},
    {"id": "sym_eye_discharge", "name": "Eye Discharge", "category_id": "cat_eye", "overview": "Mucus or pus coming from the eye.", "patient_phrases": ["Gunk in eyes", "Eyes are crusty", "Discharge from eyes"], "synonyms": []},
    {"id": "sym_dry_eyes", "name": "Dry Eyes", "category_id": "cat_eye", "overview": "Eyes feel dry, gritty, or irritated.", "patient_phrases": ["Eyes feel dry", "Gritty feeling", "Eyes burning"], "synonyms": []},
    {"id": "sym_light_sensitivity", "name": "Light Sensitivity", "category_id": "cat_eye", "overview": "Eyes sensitive to light, causing discomfort.", "patient_phrases": ["Light hurts my eyes", "Can't stand bright light", "Sensitive to light"], "synonyms": ["Photophobia"]},

    # Urological
    {"id": "sym_painful_urination", "name": "Painful Urination", "category_id": "cat_urological", "overview": "Pain or burning sensation when urinating.", "patient_phrases": ["Burns when I pee", "Painful to urinate", "Stinging when urinating"], "synonyms": ["Dysuria"]},
    {"id": "sym_blood_in_urine", "name": "Blood in Urine", "category_id": "cat_urological", "overview": "Visible blood or pink/red color in urine.", "patient_phrases": ["Blood in my pee", "Urine looks red", "Pink urine"], "synonyms": ["Hematuria"]},
    {"id": "sym_urinary_urgency", "name": "Urinary Urgency", "category_id": "cat_urological", "overview": "Sudden, strong need to urinate.", "patient_phrases": ["Need to go now", "Can't hold it", "Urgent need to pee"], "synonyms": []},
    {"id": "sym_flank_pain", "name": "Flank/Side Pain", "category_id": "cat_urological", "overview": "Pain in the side of the body between ribs and hip.", "patient_phrases": ["Pain in my side", "Hurts on the side", "Kidney area pain"], "synonyms": []},

    # Mental Health
    {"id": "sym_anxiety", "name": "Anxiety", "category_id": "cat_mental_health", "overview": "Feelings of worry, nervousness, or unease.", "patient_phrases": ["Feeling anxious", "Worried all the time", "Nervous", "On edge"], "synonyms": ["Nervousness"]},
    {"id": "sym_depression", "name": "Low Mood/Depression", "category_id": "cat_mental_health", "overview": "Persistent feelings of sadness or loss of interest.", "patient_phrases": ["Feeling down", "Sad all the time", "No interest in anything", "Feel hopeless"], "synonyms": ["Sadness"]},
    {"id": "sym_insomnia", "name": "Difficulty Sleeping", "category_id": "cat_mental_health", "overview": "Trouble falling asleep, staying asleep, or poor sleep quality.", "patient_phrases": ["Can't sleep", "Trouble sleeping", "Wake up at night", "Poor sleep"], "synonyms": ["Insomnia", "Sleep disturbance"]},
    {"id": "sym_stress", "name": "Stress", "category_id": "cat_mental_health", "overview": "Feeling overwhelmed or unable to cope with demands.", "patient_phrases": ["Stressed out", "Too much pressure", "Overwhelmed"], "synonyms": []},
    {"id": "sym_panic", "name": "Panic Attacks", "category_id": "cat_mental_health", "overview": "Sudden episodes of intense fear with physical symptoms.", "patient_phrases": ["Panic attack", "Heart racing for no reason", "Feel like I'm dying"], "synonyms": []},

    # General/Systemic
    {"id": "sym_fatigue", "name": "Fatigue", "category_id": "cat_general", "overview": "Extreme tiredness or lack of energy.", "patient_phrases": ["So tired", "No energy", "Exhausted", "Worn out"], "synonyms": ["Tiredness", "Exhaustion"]},
    {"id": "sym_fever", "name": "Fever", "category_id": "cat_general", "overview": "Elevated body temperature above normal (>38°C/100.4°F).", "patient_phrases": ["Have a fever", "Temperature is high", "Feeling hot", "Burning up"], "synonyms": ["Pyrexia"]},
    {"id": "sym_chills", "name": "Chills", "category_id": "cat_general", "overview": "Feeling cold with shivering, often with fever.", "patient_phrases": ["Having chills", "Shivering", "Feel cold"], "synonyms": ["Rigors"]},
    {"id": "sym_night_sweats", "name": "Night Sweats", "category_id": "cat_general", "overview": "Excessive sweating during sleep.", "patient_phrases": ["Sweating at night", "Wake up soaked", "Night sweats"], "synonyms": []},
    {"id": "sym_weakness", "name": "Weakness", "category_id": "cat_general", "overview": "Lack of physical strength or feeling weak.", "patient_phrases": ["Feel weak", "No strength", "Body feels heavy"], "synonyms": ["Asthenia"]},
    {"id": "sym_malaise", "name": "General Malaise", "category_id": "cat_general", "overview": "Overall feeling of being unwell or discomfort.", "patient_phrases": ["Don't feel well", "Feel off", "Something's wrong", "Not myself"], "synonyms": ["Feeling unwell"]},
    {"id": "sym_swollen_lymph_nodes", "name": "Swollen Lymph Nodes", "category_id": "cat_general", "overview": "Enlarged lymph nodes, often in neck, armpits, or groin.", "patient_phrases": ["Swollen glands", "Lumps in neck", "Glands are up"], "synonyms": ["Lymphadenopathy"]},
]


# =============================================================================
# RED FLAGS - Emergency/urgent warning signs
# =============================================================================
RED_FLAGS = [
    # Respiratory
    {"id": "rf_severe_breathing_difficulty", "name": "Severe Breathing Difficulty", "category_id": "cat_respiratory", "message": "Seek emergency care immediately if you are struggling to breathe, can't speak in full sentences, or have blue lips/fingernails.", "urgency": "emergency"},
    {"id": "rf_coughing_blood", "name": "Coughing Up Blood", "category_id": "cat_respiratory", "message": "Coughing up blood (more than a few specks) requires urgent medical evaluation.", "urgency": "urgent"},
    {"id": "rf_rapid_breathing", "name": "Rapid/Labored Breathing", "category_id": "cat_respiratory", "message": "Very fast breathing or using extra muscles to breathe needs prompt medical attention.", "urgency": "urgent"},

    # Cardiovascular
    {"id": "rf_chest_pain_cardiac", "name": "Cardiac Chest Pain", "category_id": "cat_cardiovascular", "message": "Chest pain with pressure, squeezing, or pain radiating to arm/jaw requires emergency care. Call emergency services.", "urgency": "emergency"},
    {"id": "rf_sudden_severe_headache", "name": "Sudden Severe Headache", "category_id": "cat_cardiovascular", "message": "Sudden, severe 'worst headache of life' may indicate stroke or aneurysm. Seek emergency care.", "urgency": "emergency"},
    {"id": "rf_stroke_symptoms", "name": "Stroke Symptoms (FAST)", "category_id": "cat_cardiovascular", "message": "Face drooping, arm weakness, speech difficulty, time to call emergency. Any of these require immediate emergency care.", "urgency": "emergency"},
    {"id": "rf_fainting_with_chest_pain", "name": "Fainting with Chest Pain", "category_id": "cat_cardiovascular", "message": "Fainting combined with chest pain or palpitations needs emergency evaluation.", "urgency": "emergency"},

    # Digestive
    {"id": "rf_vomiting_blood", "name": "Vomiting Blood", "category_id": "cat_digestive", "message": "Vomiting blood or material that looks like coffee grounds requires urgent medical care.", "urgency": "emergency"},
    {"id": "rf_severe_abdominal_pain", "name": "Severe Abdominal Pain", "category_id": "cat_digestive", "message": "Sudden, severe abdominal pain, especially if rigid abdomen, requires urgent evaluation.", "urgency": "urgent"},
    {"id": "rf_blood_in_stool", "name": "Blood in Stool", "category_id": "cat_digestive", "message": "Significant blood in stool or black, tarry stools need prompt medical evaluation.", "urgency": "urgent"},
    {"id": "rf_severe_dehydration", "name": "Signs of Severe Dehydration", "category_id": "cat_digestive", "message": "Unable to keep fluids down, very dry mouth, no urination for 8+ hours, confusion - seek care urgently.", "urgency": "urgent"},

    # Neurological
    {"id": "rf_seizure", "name": "Seizure", "category_id": "cat_neurological", "message": "New seizure or seizure lasting more than 5 minutes requires emergency care.", "urgency": "emergency"},
    {"id": "rf_confusion_sudden", "name": "Sudden Confusion", "category_id": "cat_neurological", "message": "Sudden confusion, difficulty speaking, or altered consciousness needs emergency evaluation.", "urgency": "emergency"},
    {"id": "rf_sudden_weakness_numbness", "name": "Sudden One-Sided Weakness", "category_id": "cat_neurological", "message": "Sudden weakness or numbness on one side of body may indicate stroke. Call emergency services.", "urgency": "emergency"},
    {"id": "rf_severe_headache_stiff_neck", "name": "Headache with Stiff Neck", "category_id": "cat_neurological", "message": "Severe headache with stiff neck and fever may indicate meningitis. Seek emergency care.", "urgency": "emergency"},

    # General
    {"id": "rf_high_fever", "name": "Very High Fever", "category_id": "cat_general", "message": "Temperature above 39.4°C (103°F) in adults, or any fever in infants under 3 months, needs prompt care.", "urgency": "urgent"},
    {"id": "rf_anaphylaxis", "name": "Signs of Anaphylaxis", "category_id": "cat_allergic", "message": "Difficulty breathing, throat swelling, widespread hives after exposure - use epinephrine if available and call emergency.", "urgency": "emergency"},
    {"id": "rf_suicidal_thoughts", "name": "Suicidal Thoughts", "category_id": "cat_mental_health", "message": "If you're having thoughts of self-harm or suicide, please reach out to a crisis line or go to the emergency room immediately.", "urgency": "emergency"},

    # Urological
    {"id": "rf_unable_to_urinate", "name": "Unable to Urinate", "category_id": "cat_urological", "message": "Complete inability to urinate with bladder fullness requires urgent medical attention.", "urgency": "urgent"},
    {"id": "rf_severe_flank_pain", "name": "Severe Flank Pain with Fever", "category_id": "cat_urological", "message": "Severe side/back pain with fever and chills may indicate kidney infection. Seek urgent care.", "urgency": "urgent"},

    # Eye
    {"id": "rf_sudden_vision_loss", "name": "Sudden Vision Loss", "category_id": "cat_eye", "message": "Sudden loss of vision in one or both eyes is an emergency. Seek immediate care.", "urgency": "emergency"},
    {"id": "rf_eye_injury", "name": "Eye Injury/Chemical Exposure", "category_id": "cat_eye", "message": "Eye injury or chemical splash requires immediate care. Flush with water for chemicals.", "urgency": "emergency"},
]


# =============================================================================
# QUESTIONS - Assessment questions for symptoms
# =============================================================================
QUESTIONS = [
    # Duration questions (general)
    {"id": "q_duration_hours", "question_text": "How long have you been experiencing this symptom?", "category_id": "cat_general", "response_type": "single_select", "choices": ["Less than 24 hours", "1-3 days", "4-7 days", "1-2 weeks", "More than 2 weeks"], "help_text": "Select the option that best describes how long you've had this symptom."},
    {"id": "q_onset_sudden", "question_text": "Did this symptom start suddenly or gradually?", "category_id": "cat_general", "response_type": "single_select", "choices": ["Suddenly", "Gradually over hours", "Gradually over days"], "help_text": ""},
    {"id": "q_severity_scale", "question_text": "On a scale of 1-10, how severe is this symptom?", "category_id": "cat_general", "response_type": "scale_1_5", "choices": [], "help_text": "1 = very mild, 10 = worst imaginable"},
    {"id": "q_getting_worse", "question_text": "Is the symptom getting better, worse, or staying the same?", "category_id": "cat_general", "response_type": "single_select", "choices": ["Getting better", "Staying the same", "Getting worse"], "help_text": ""},
    {"id": "q_previous_episodes", "question_text": "Have you experienced this before?", "category_id": "cat_general", "response_type": "yes_no", "choices": [], "help_text": ""},

    # Respiratory
    {"id": "q_cough_type", "question_text": "Is your cough dry or producing mucus/phlegm?", "category_id": "cat_respiratory", "response_type": "single_select", "choices": ["Dry cough", "Producing clear/white mucus", "Producing yellow/green mucus", "Producing blood-tinged mucus"], "help_text": ""},
    {"id": "q_breathing_at_rest", "question_text": "Are you short of breath at rest or only with activity?", "category_id": "cat_respiratory", "response_type": "single_select", "choices": ["Only with heavy activity", "With light activity", "At rest", "When lying down"], "help_text": ""},
    {"id": "q_wheezing_timing", "question_text": "When does the wheezing occur?", "category_id": "cat_respiratory", "response_type": "multi_select", "choices": ["During breathing in", "During breathing out", "All the time", "Only at night", "With exercise"], "help_text": "Select all that apply."},
    {"id": "q_asthma_history", "question_text": "Do you have a history of asthma or allergies?", "category_id": "cat_respiratory", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_smoking_history", "question_text": "Do you smoke or have you smoked in the past?", "category_id": "cat_respiratory", "response_type": "single_select", "choices": ["Never smoked", "Former smoker", "Current smoker"], "help_text": ""},

    # Cardiovascular
    {"id": "q_chest_pain_location", "question_text": "Where exactly is the chest pain located?", "category_id": "cat_cardiovascular", "response_type": "single_select", "choices": ["Center of chest", "Left side", "Right side", "All over chest", "Under breastbone"], "help_text": ""},
    {"id": "q_chest_pain_character", "question_text": "How would you describe the chest pain?", "category_id": "cat_cardiovascular", "response_type": "single_select", "choices": ["Sharp/stabbing", "Dull/aching", "Pressure/squeezing", "Burning", "Tightness"], "help_text": ""},
    {"id": "q_pain_radiation", "question_text": "Does the pain spread to other areas?", "category_id": "cat_cardiovascular", "response_type": "multi_select", "choices": ["Left arm", "Right arm", "Jaw", "Back", "Neck", "No, stays in chest"], "help_text": "Select all that apply."},
    {"id": "q_pain_with_exertion", "question_text": "Does the pain get worse with physical activity?", "category_id": "cat_cardiovascular", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_heart_history", "question_text": "Do you have any known heart conditions?", "category_id": "cat_cardiovascular", "response_type": "yes_no", "choices": [], "help_text": ""},

    # Digestive
    {"id": "q_pain_timing_meals", "question_text": "Is the abdominal pain related to eating?", "category_id": "cat_digestive", "response_type": "single_select", "choices": ["Worse after eating", "Better after eating", "No relation to meals", "Worse when hungry"], "help_text": ""},
    {"id": "q_vomiting_contents", "question_text": "What does the vomit contain?", "category_id": "cat_digestive", "response_type": "single_select", "choices": ["Food/liquid only", "Bile (yellow/green)", "Blood or coffee-ground material", "Just dry heaving"], "help_text": ""},
    {"id": "q_bowel_changes", "question_text": "Have you noticed any changes in your bowel habits?", "category_id": "cat_digestive", "response_type": "multi_select", "choices": ["More frequent", "Less frequent", "Looser stools", "Harder stools", "Blood in stool", "No changes"], "help_text": "Select all that apply."},
    {"id": "q_food_trigger", "question_text": "Did you eat anything unusual or suspect food poisoning?", "category_id": "cat_digestive", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_heartburn_frequency", "question_text": "How often do you experience heartburn?", "category_id": "cat_digestive", "response_type": "single_select", "choices": ["First time", "Occasionally (few times a month)", "Weekly", "Daily", "Multiple times daily"], "help_text": ""},

    # Musculoskeletal
    {"id": "q_pain_location_specific", "question_text": "Which area is affected?", "category_id": "cat_musculoskeletal", "response_type": "single_select", "choices": ["Lower back", "Upper back", "Neck", "Shoulder", "Knee", "Hip", "Ankle/foot", "Wrist/hand", "Other joint"], "help_text": ""},
    {"id": "q_injury_trigger", "question_text": "Did an injury or specific event trigger this pain?", "category_id": "cat_musculoskeletal", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_morning_stiffness", "question_text": "Do you have stiffness in the morning?", "category_id": "cat_musculoskeletal", "response_type": "single_select", "choices": ["No", "Yes, less than 30 minutes", "Yes, 30-60 minutes", "Yes, more than 1 hour"], "help_text": ""},
    {"id": "q_swelling_present", "question_text": "Is there any visible swelling, redness, or warmth?", "category_id": "cat_musculoskeletal", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_movement_effect", "question_text": "Does movement make it better or worse?", "category_id": "cat_musculoskeletal", "response_type": "single_select", "choices": ["Better with movement", "Worse with movement", "No effect"], "help_text": ""},

    # Neurological
    {"id": "q_headache_location", "question_text": "Where is the headache located?", "category_id": "cat_neurological", "response_type": "single_select", "choices": ["One side only", "Both sides", "Front/forehead", "Back of head", "All over"], "help_text": ""},
    {"id": "q_headache_character", "question_text": "How would you describe the headache?", "category_id": "cat_neurological", "response_type": "single_select", "choices": ["Throbbing/pulsing", "Steady pressure", "Sharp/stabbing", "Dull ache", "Band-like tightness"], "help_text": ""},
    {"id": "q_aura_symptoms", "question_text": "Do you see visual disturbances (flashing lights, blind spots) before or during headaches?", "category_id": "cat_neurological", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_light_sound_sensitivity", "question_text": "Are you sensitive to light or sound during the headache?", "category_id": "cat_neurological", "response_type": "multi_select", "choices": ["Sensitive to light", "Sensitive to sound", "Neither", "Both"], "help_text": "Select all that apply."},
    {"id": "q_numbness_pattern", "question_text": "Where is the numbness/tingling located?", "category_id": "cat_neurological", "response_type": "multi_select", "choices": ["Hands", "Feet", "One side of body", "Both sides", "Face"], "help_text": "Select all that apply."},

    # ENT
    {"id": "q_throat_swallowing", "question_text": "Is it painful to swallow?", "category_id": "cat_ent", "response_type": "single_select", "choices": ["No pain", "Mild discomfort", "Moderate pain", "Severe pain", "Unable to swallow"], "help_text": ""},
    {"id": "q_throat_appearance", "question_text": "Have you noticed white patches or spots in your throat?", "category_id": "cat_ent", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_ear_discharge", "question_text": "Is there any fluid or discharge from your ear?", "category_id": "cat_ent", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_cold_symptoms", "question_text": "Do you have associated cold symptoms?", "category_id": "cat_ent", "response_type": "multi_select", "choices": ["Runny nose", "Congestion", "Sneezing", "Watery eyes", "None of these"], "help_text": "Select all that apply."},
    {"id": "q_allergies_known", "question_text": "Do you have known allergies?", "category_id": "cat_ent", "response_type": "yes_no", "choices": [], "help_text": ""},

    # Fever/infection
    {"id": "q_fever_temp", "question_text": "What is/was your temperature?", "category_id": "cat_general", "response_type": "single_select", "choices": ["Haven't measured", "37.5-38°C (99.5-100.4°F)", "38-39°C (100.4-102.2°F)", "39-40°C (102.2-104°F)", "Above 40°C (104°F)"], "help_text": ""},
    {"id": "q_recent_travel", "question_text": "Have you traveled recently?", "category_id": "cat_general", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_sick_contacts", "question_text": "Have you been in contact with anyone who is sick?", "category_id": "cat_general", "response_type": "yes_no", "choices": [], "help_text": ""},
    {"id": "q_medications_current", "question_text": "Are you currently taking any medications?", "category_id": "cat_general", "response_type": "yes_no", "choices": [], "help_text": "If yes, please list them in the notes."},
    {"id": "q_chronic_conditions", "question_text": "Do you have any chronic health conditions?", "category_id": "cat_general", "response_type": "multi_select", "choices": ["Diabetes", "Heart disease", "High blood pressure", "Asthma/COPD", "Cancer", "Immune condition", "None"], "help_text": "Select all that apply."},
]


# =============================================================================
# REMEDIES - Treatment recommendations
# =============================================================================
REMEDIES = [
    # Rest and general care
    {"id": "rem_rest", "name": "Rest", "category_id": "cat_general", "instructions": "Get plenty of rest and avoid strenuous activities. Allow your body to recover.", "action_type": "rest"},
    {"id": "rem_hydration", "name": "Stay Hydrated", "category_id": "cat_general", "instructions": "Drink plenty of fluids including water, clear broths, and electrolyte drinks. Aim for 8-10 glasses per day.", "action_type": "hydration"},
    {"id": "rem_sleep", "name": "Adequate Sleep", "category_id": "cat_general", "instructions": "Aim for 7-9 hours of quality sleep. Maintain a regular sleep schedule and create a restful environment.", "action_type": "rest"},

    # Respiratory
    {"id": "rem_steam_inhalation", "name": "Steam Inhalation", "category_id": "cat_respiratory", "instructions": "Inhale steam from a bowl of hot water (not boiling) for 5-10 minutes. Cover head with a towel. Repeat 2-3 times daily.", "action_type": "breathing"},
    {"id": "rem_humidifier", "name": "Use a Humidifier", "category_id": "cat_respiratory", "instructions": "Run a cool-mist humidifier in your room to add moisture to the air and ease breathing.", "action_type": "other"},
    {"id": "rem_elevate_head", "name": "Elevate Head While Sleeping", "category_id": "cat_respiratory", "instructions": "Use extra pillows to elevate your head while sleeping to reduce congestion and ease breathing.", "action_type": "rest"},
    {"id": "rem_saline_nasal", "name": "Saline Nasal Rinse", "category_id": "cat_respiratory", "instructions": "Use a saline nasal spray or neti pot to flush nasal passages. Use 2-3 times daily as needed.", "action_type": "other"},
    {"id": "rem_honey_lemon", "name": "Honey and Lemon", "category_id": "cat_respiratory", "instructions": "Mix 1 tablespoon of honey with warm water and lemon juice. Sip slowly to soothe throat and cough. Not for children under 1 year.", "action_type": "oral"},

    # Digestive
    {"id": "rem_bland_diet", "name": "Bland Diet (BRAT)", "category_id": "cat_digestive", "instructions": "Eat bland foods: Bananas, Rice, Applesauce, Toast. Avoid spicy, fatty, or dairy foods until symptoms improve.", "action_type": "diet"},
    {"id": "rem_small_meals", "name": "Eat Small, Frequent Meals", "category_id": "cat_digestive", "instructions": "Instead of large meals, eat smaller portions more frequently throughout the day.", "action_type": "diet"},
    {"id": "rem_avoid_triggers", "name": "Avoid Food Triggers", "category_id": "cat_digestive", "instructions": "Avoid foods that trigger your symptoms: caffeine, alcohol, spicy foods, fatty foods, and acidic foods.", "action_type": "diet"},
    {"id": "rem_ginger", "name": "Ginger for Nausea", "category_id": "cat_digestive", "instructions": "Sip ginger tea or chew on ginger candy to help reduce nausea. Fresh ginger in hot water works well.", "action_type": "oral"},
    {"id": "rem_upright_after_eating", "name": "Stay Upright After Eating", "category_id": "cat_digestive", "instructions": "Remain upright for at least 2-3 hours after eating. Don't lie down immediately after meals.", "action_type": "other"},

    # Musculoskeletal
    {"id": "rem_ice_pack", "name": "Apply Ice Pack", "category_id": "cat_musculoskeletal", "instructions": "Apply ice wrapped in a cloth for 15-20 minutes every 2-3 hours for the first 48-72 hours. Helps reduce swelling.", "action_type": "topical"},
    {"id": "rem_heat_therapy", "name": "Apply Heat", "category_id": "cat_musculoskeletal", "instructions": "After 48-72 hours, apply a heating pad or warm compress for 15-20 minutes to relax muscles and increase blood flow.", "action_type": "topical"},
    {"id": "rem_gentle_stretching", "name": "Gentle Stretching", "category_id": "cat_musculoskeletal", "instructions": "Perform gentle stretching exercises as tolerated. Stop if pain increases. Hold stretches for 15-30 seconds.", "action_type": "exercise"},
    {"id": "rem_proper_posture", "name": "Maintain Good Posture", "category_id": "cat_musculoskeletal", "instructions": "Be mindful of your posture. Keep your back straight, shoulders relaxed, and avoid slouching.", "action_type": "other"},
    {"id": "rem_elevation", "name": "Elevate Affected Area", "category_id": "cat_musculoskeletal", "instructions": "Elevate the injured area above heart level when possible to reduce swelling.", "action_type": "rest"},

    # Skin
    {"id": "rem_cool_compress", "name": "Cool Compress", "category_id": "cat_dermatological", "instructions": "Apply a cool, damp cloth to itchy or irritated skin for 15-20 minutes as needed.", "action_type": "topical"},
    {"id": "rem_moisturize", "name": "Moisturize Skin", "category_id": "cat_dermatological", "instructions": "Apply fragrance-free moisturizer to affected areas, especially after bathing while skin is still damp.", "action_type": "topical"},
    {"id": "rem_avoid_scratching", "name": "Avoid Scratching", "category_id": "cat_dermatological", "instructions": "Try not to scratch affected areas. Keep nails short and consider wearing cotton gloves at night.", "action_type": "other"},
    {"id": "rem_oatmeal_bath", "name": "Oatmeal Bath", "category_id": "cat_dermatological", "instructions": "Add colloidal oatmeal to lukewarm bathwater and soak for 15-20 minutes to soothe itchy skin.", "action_type": "topical"},

    # Mental Health
    {"id": "rem_deep_breathing", "name": "Deep Breathing Exercises", "category_id": "cat_mental_health", "instructions": "Practice slow, deep breaths: inhale for 4 seconds, hold for 4 seconds, exhale for 6 seconds. Repeat 5-10 times.", "action_type": "breathing"},
    {"id": "rem_physical_activity", "name": "Regular Physical Activity", "category_id": "cat_mental_health", "instructions": "Engage in 30 minutes of moderate exercise most days. Walking, swimming, or yoga can help reduce stress and anxiety.", "action_type": "exercise"},
    {"id": "rem_limit_caffeine", "name": "Limit Caffeine and Alcohol", "category_id": "cat_mental_health", "instructions": "Reduce caffeine intake, especially after noon, and limit alcohol consumption as both can worsen anxiety and sleep.", "action_type": "diet"},
    {"id": "rem_sleep_hygiene", "name": "Sleep Hygiene", "category_id": "cat_mental_health", "instructions": "Maintain consistent sleep/wake times. Avoid screens 1 hour before bed. Keep bedroom cool, dark, and quiet.", "action_type": "rest"},
    {"id": "rem_mindfulness", "name": "Mindfulness/Meditation", "category_id": "cat_mental_health", "instructions": "Practice mindfulness or meditation for 10-15 minutes daily. Focus on the present moment without judgment.", "action_type": "breathing"},

    # Eye
    {"id": "rem_warm_compress_eye", "name": "Warm Compress for Eyes", "category_id": "cat_eye", "instructions": "Apply a clean, warm compress to closed eyes for 5-10 minutes, 2-3 times daily.", "action_type": "topical"},
    {"id": "rem_eye_rest", "name": "Rest Your Eyes", "category_id": "cat_eye", "instructions": "Follow the 20-20-20 rule: every 20 minutes, look at something 20 feet away for 20 seconds.", "action_type": "rest"},
    {"id": "rem_artificial_tears", "name": "Artificial Tears", "category_id": "cat_eye", "instructions": "Use preservative-free artificial tears as needed to lubricate dry eyes. Apply 1-2 drops as needed.", "action_type": "topical"},

    # Urological
    {"id": "rem_increase_fluids", "name": "Increase Fluid Intake", "category_id": "cat_urological", "instructions": "Drink plenty of water (at least 8 glasses daily) to help flush the urinary system.", "action_type": "hydration"},
    {"id": "rem_cranberry", "name": "Cranberry Juice", "category_id": "cat_urological", "instructions": "Drink unsweetened cranberry juice or take cranberry supplements. May help prevent UTI recurrence.", "action_type": "oral"},
    {"id": "rem_empty_bladder", "name": "Empty Bladder Completely", "category_id": "cat_urological", "instructions": "When urinating, take your time to fully empty your bladder. Don't rush.", "action_type": "other"},

    # ENT
    {"id": "rem_salt_water_gargle", "name": "Salt Water Gargle", "category_id": "cat_ent", "instructions": "Dissolve 1/2 teaspoon of salt in 8 oz warm water. Gargle for 30 seconds and spit. Repeat 3-4 times daily.", "action_type": "oral"},
    {"id": "rem_throat_lozenges", "name": "Throat Lozenges", "category_id": "cat_ent", "instructions": "Suck on throat lozenges to soothe sore throat. Avoid giving to young children due to choking risk.", "action_type": "oral"},
    {"id": "rem_voice_rest", "name": "Rest Your Voice", "category_id": "cat_ent", "instructions": "Minimize talking and avoid whispering (which strains vocal cords). Use a notepad if needed.", "action_type": "rest"},
]


# =============================================================================
# PRODUCTS - OTC medications and supplements
# =============================================================================
PRODUCTS = [
    # Pain relievers
    {"id": "prod_acetaminophen", "name": "Acetaminophen (Tylenol)", "category_id": "cat_general", "brand": "Tylenol", "formulation": [{"ingredient": "Acetaminophen", "amount": "500mg"}], "recommended_dosage": "500-1000mg every 4-6 hours as needed. Maximum 3000mg/day.", "directions": "Take with or without food. Do not exceed recommended dose.", "warnings": "Do not take if you have liver disease. Avoid alcohol. Check other medications for acetaminophen content.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_ibuprofen", "name": "Ibuprofen (Advil/Motrin)", "category_id": "cat_general", "brand": "Advil", "formulation": [{"ingredient": "Ibuprofen", "amount": "200mg"}], "recommended_dosage": "200-400mg every 4-6 hours as needed. Maximum 1200mg/day (OTC).", "directions": "Take with food to reduce stomach upset.", "warnings": "Not for those with stomach ulcers, kidney disease, or aspirin allergy. Avoid if pregnant (especially 3rd trimester).", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_aspirin", "name": "Aspirin", "category_id": "cat_general", "brand": "Bayer", "formulation": [{"ingredient": "Aspirin", "amount": "325mg"}], "recommended_dosage": "325-650mg every 4-6 hours as needed. Maximum 4000mg/day.", "directions": "Take with food or milk to reduce stomach upset.", "warnings": "Not for children/teens with viral illness (Reye's syndrome risk). Avoid if allergic to NSAIDs or have bleeding disorders.", "flags": {"educational_only": False, "rx_reference": False}},

    # Cold and flu
    {"id": "prod_pseudoephedrine", "name": "Pseudoephedrine (Sudafed)", "category_id": "cat_respiratory", "brand": "Sudafed", "formulation": [{"ingredient": "Pseudoephedrine HCl", "amount": "30mg"}], "recommended_dosage": "30-60mg every 4-6 hours. Maximum 240mg/day.", "directions": "Available behind pharmacy counter. ID required for purchase.", "warnings": "Do not use if you have high blood pressure, heart disease, or thyroid problems. May cause insomnia.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_phenylephrine", "name": "Phenylephrine (Sudafed PE)", "category_id": "cat_respiratory", "brand": "Sudafed PE", "formulation": [{"ingredient": "Phenylephrine HCl", "amount": "10mg"}], "recommended_dosage": "10mg every 4 hours. Maximum 60mg/day.", "directions": "Take with or without food.", "warnings": "Do not use if you have high blood pressure, heart disease, or thyroid problems.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_guaifenesin", "name": "Guaifenesin (Mucinex)", "category_id": "cat_respiratory", "brand": "Mucinex", "formulation": [{"ingredient": "Guaifenesin", "amount": "400mg"}], "recommended_dosage": "400mg every 4 hours or 600-1200mg extended-release every 12 hours.", "directions": "Take with a full glass of water. Drink plenty of fluids.", "warnings": "Do not crush extended-release tablets.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_dextromethorphan", "name": "Dextromethorphan (Delsym)", "category_id": "cat_respiratory", "brand": "Delsym", "formulation": [{"ingredient": "Dextromethorphan", "amount": "30mg/5ml"}], "recommended_dosage": "10-20mg every 4 hours or 30mg every 6-8 hours. Maximum 120mg/day.", "directions": "Measure dose carefully using provided cup.", "warnings": "Do not use with MAO inhibitors. May cause drowsiness. Do not use for chronic cough.", "flags": {"educational_only": False, "rx_reference": False}},

    # Antihistamines
    {"id": "prod_diphenhydramine", "name": "Diphenhydramine (Benadryl)", "category_id": "cat_allergic", "brand": "Benadryl", "formulation": [{"ingredient": "Diphenhydramine HCl", "amount": "25mg"}], "recommended_dosage": "25-50mg every 4-6 hours. Maximum 300mg/day.", "directions": "Take with or without food.", "warnings": "Causes drowsiness. Do not drive or operate machinery. Avoid alcohol. Not recommended for elderly.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_loratadine", "name": "Loratadine (Claritin)", "category_id": "cat_allergic", "brand": "Claritin", "formulation": [{"ingredient": "Loratadine", "amount": "10mg"}], "recommended_dosage": "10mg once daily.", "directions": "Take with or without food. Dissolving tablets should be placed on tongue.", "warnings": "Non-drowsy for most people. Reduce dose if you have liver or kidney disease.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_cetirizine", "name": "Cetirizine (Zyrtec)", "category_id": "cat_allergic", "brand": "Zyrtec", "formulation": [{"ingredient": "Cetirizine HCl", "amount": "10mg"}], "recommended_dosage": "5-10mg once daily.", "directions": "Take with or without food.", "warnings": "May cause drowsiness in some people. Reduce dose if you have kidney disease.", "flags": {"educational_only": False, "rx_reference": False}},

    # Digestive
    {"id": "prod_antacid", "name": "Antacid (Tums)", "category_id": "cat_digestive", "brand": "Tums", "formulation": [{"ingredient": "Calcium Carbonate", "amount": "500mg"}], "recommended_dosage": "2-4 tablets as needed after meals and at bedtime. Maximum 7500mg/day.", "directions": "Chew tablets thoroughly before swallowing.", "warnings": "May interact with other medications. Take 2 hours apart from other drugs.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_famotidine", "name": "Famotidine (Pepcid)", "category_id": "cat_digestive", "brand": "Pepcid", "formulation": [{"ingredient": "Famotidine", "amount": "20mg"}], "recommended_dosage": "10-20mg twice daily or 20mg once daily for prevention.", "directions": "Can take with or without food. For prevention, take 15-60 minutes before eating.", "warnings": "Consult doctor if symptoms persist beyond 2 weeks.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_omeprazole", "name": "Omeprazole (Prilosec OTC)", "category_id": "cat_digestive", "brand": "Prilosec OTC", "formulation": [{"ingredient": "Omeprazole", "amount": "20mg"}], "recommended_dosage": "20mg once daily for up to 14 days. May repeat course after 4 months if needed.", "directions": "Take before eating. Swallow whole, do not crush or chew.", "warnings": "Not for immediate relief. Full effect takes 1-4 days. Do not use for more than 14 days without doctor.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_loperamide", "name": "Loperamide (Imodium)", "category_id": "cat_digestive", "brand": "Imodium", "formulation": [{"ingredient": "Loperamide HCl", "amount": "2mg"}], "recommended_dosage": "4mg initially, then 2mg after each loose stool. Maximum 8mg/day (OTC).", "directions": "Take with plenty of clear fluids.", "warnings": "Do not use if you have bloody diarrhea or fever. Not for children under 2 years.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_bismuth", "name": "Bismuth Subsalicylate (Pepto-Bismol)", "category_id": "cat_digestive", "brand": "Pepto-Bismol", "formulation": [{"ingredient": "Bismuth Subsalicylate", "amount": "262mg"}], "recommended_dosage": "2 tablets or 30ml every 30-60 minutes as needed. Maximum 8 doses/day.", "directions": "Shake liquid well. May darken tongue and stool (harmless).", "warnings": "Contains salicylate - avoid if allergic to aspirin. Not for children with viral illness.", "flags": {"educational_only": False, "rx_reference": False}},

    # Topical
    {"id": "prod_hydrocortisone", "name": "Hydrocortisone Cream 1%", "category_id": "cat_dermatological", "brand": "Cortizone-10", "formulation": [{"ingredient": "Hydrocortisone", "amount": "1%"}], "recommended_dosage": "Apply thin layer to affected area 1-4 times daily.", "directions": "Wash and dry area before applying. Do not cover with bandage unless directed.", "warnings": "Not for face, groin, or underarms unless directed by doctor. Do not use for more than 7 days.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_antibiotic_ointment", "name": "Antibiotic Ointment (Neosporin)", "category_id": "cat_dermatological", "brand": "Neosporin", "formulation": [{"ingredient": "Bacitracin/Neomycin/Polymyxin B", "amount": "Triple antibiotic"}], "recommended_dosage": "Apply small amount to affected area 1-3 times daily.", "directions": "Clean wound before applying. May cover with sterile bandage.", "warnings": "For external use only. Stop use if rash develops. Not for deep wounds or punctures.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_topical_pain", "name": "Topical Pain Relief (Icy Hot)", "category_id": "cat_musculoskeletal", "brand": "Icy Hot", "formulation": [{"ingredient": "Menthol/Methyl Salicylate", "amount": "10%/30%"}], "recommended_dosage": "Apply to affected area up to 3-4 times daily.", "directions": "Apply to clean, dry skin. Wash hands after applying.", "warnings": "Do not apply to wounds or damaged skin. Do not use with heating pad. Avoid contact with eyes.", "flags": {"educational_only": False, "rx_reference": False}},

    # Sleep aids
    {"id": "prod_melatonin", "name": "Melatonin", "category_id": "cat_mental_health", "brand": "Various", "formulation": [{"ingredient": "Melatonin", "amount": "3mg"}], "recommended_dosage": "1-5mg taken 30-60 minutes before bedtime.", "directions": "Start with lowest dose and increase if needed.", "warnings": "May cause morning drowsiness. Do not drive after taking. Consult doctor if pregnant or on other medications.", "flags": {"educational_only": False, "rx_reference": False}},

    # Eye care
    {"id": "prod_artificial_tears", "name": "Artificial Tears", "category_id": "cat_eye", "brand": "Systane", "formulation": [{"ingredient": "Polyethylene Glycol/Propylene Glycol", "amount": "0.4%/0.3%"}], "recommended_dosage": "1-2 drops in affected eye(s) as needed.", "directions": "Tilt head back, pull down lower lid, apply drops. Blink gently.", "warnings": "Do not touch dropper tip to eye. Discard if solution changes color or becomes cloudy.", "flags": {"educational_only": False, "rx_reference": False}},

    # Throat
    {"id": "prod_throat_spray", "name": "Throat Spray (Chloraseptic)", "category_id": "cat_ent", "brand": "Chloraseptic", "formulation": [{"ingredient": "Phenol", "amount": "1.4%"}], "recommended_dosage": "Spray 5 times to back of throat, allow to remain 15 seconds, then spit out.", "directions": "May use every 2 hours as needed. Gargle for best effect.", "warnings": "If sore throat is severe or lasts more than 2 days, consult a doctor.", "flags": {"educational_only": False, "rx_reference": False}},
    {"id": "prod_cough_drops", "name": "Cough Drops (Halls)", "category_id": "cat_ent", "brand": "Halls", "formulation": [{"ingredient": "Menthol", "amount": "7.5mg"}], "recommended_dosage": "1 lozenge every 2 hours as needed.", "directions": "Allow to dissolve slowly in mouth.", "warnings": "Keep out of reach of children. Do not give to children under 5 years (choking hazard).", "flags": {"educational_only": False, "rx_reference": False}},
]


def write_entity(entity_type: str, entity_id: str, data: dict[str, Any], dry_run: bool = False) -> None:
    """Write a single entity to the data store."""
    entity_dir = DATA_DIR / entity_type
    entity_dir.mkdir(parents=True, exist_ok=True)

    filepath = entity_dir / f"{entity_id}.json"

    # Add metadata
    data_with_meta = {**data, "metadata": get_metadata()}

    if dry_run:
        print(f"  [DRY RUN] Would write: {filepath.name}")
    else:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data_with_meta, f, indent=2, ensure_ascii=True)
            f.write("\n")
        print(f"  Created: {filepath.name}")


def clear_directory(entity_type: str) -> None:
    """Clear all files in an entity directory."""
    entity_dir = DATA_DIR / entity_type
    if entity_dir.exists():
        for filepath in entity_dir.glob("*.json"):
            filepath.unlink()
        print(f"  Cleared: {entity_type}/")


def seed_categories(dry_run: bool = False) -> None:
    print("\n[Categories]")
    for cat in CATEGORIES:
        write_entity("categories", cat["id"], cat, dry_run)


def seed_symptoms(dry_run: bool = False) -> None:
    print("\n[Symptoms]")
    for sym in SYMPTOMS:
        data = {
            "id": sym["id"],
            "name": sym["name"],
            "category_id": sym["category_id"],
            "overview": sym["overview"],
            "patient_phrases": sym.get("patient_phrases", []),
            "synonyms": sym.get("synonyms", []),
            "baseline_priority": sym.get("baseline_priority"),
        }
        write_entity("symptoms", sym["id"], data, dry_run)


def seed_red_flags(dry_run: bool = False) -> None:
    print("\n[Red Flags]")
    for rf in RED_FLAGS:
        write_entity("red_flags", rf["id"], rf, dry_run)


def seed_questions(dry_run: bool = False) -> None:
    print("\n[Questions]")
    for q in QUESTIONS:
        data = {
            "id": q["id"],
            "question_text": q["question_text"],
            "category_id": q["category_id"],
            "response_type": q["response_type"],
            "choices": q.get("choices", []),
            "help_text": q.get("help_text", ""),
        }
        write_entity("questions", q["id"], data, dry_run)


def seed_remedies(dry_run: bool = False) -> None:
    print("\n[Remedies]")
    for rem in REMEDIES:
        write_entity("remedies", rem["id"], rem, dry_run)


def seed_products(dry_run: bool = False) -> None:
    print("\n[Products]")
    for prod in PRODUCTS:
        write_entity("products", prod["id"], prod, dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the admin database with initial data")
    parser.add_argument("--clear", action="store_true", help="Clear existing data before seeding")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing files")
    args = parser.parse_args()

    print("=" * 60)
    print("The Invisible Healer - Database Seed Script")
    print("=" * 60)

    if args.dry_run:
        print("\n[DRY RUN MODE - No files will be written]\n")

    if args.clear and not args.dry_run:
        print("\n[Clearing existing data...]")
        for entity_type in ["categories", "symptoms", "questions", "red_flags", "remedies", "products"]:
            clear_directory(entity_type)

    print(f"\n[Seeding data to: {DATA_DIR}]")

    # Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Seed in dependency order
    seed_categories(args.dry_run)
    seed_symptoms(args.dry_run)
    seed_questions(args.dry_run)
    seed_red_flags(args.dry_run)
    seed_remedies(args.dry_run)
    seed_products(args.dry_run)

    print("\n" + "=" * 60)
    print("Seeding complete!")
    print("=" * 60)

    # Summary
    print(f"\nSummary:")
    print(f"  Categories: {len(CATEGORIES)}")
    print(f"  Symptoms:   {len(SYMPTOMS)}")
    print(f"  Questions:  {len(QUESTIONS)}")
    print(f"  Red Flags:  {len(RED_FLAGS)}")
    print(f"  Remedies:   {len(REMEDIES)}")
    print(f"  Products:   {len(PRODUCTS)}")
    print(f"  Total:      {len(CATEGORIES) + len(SYMPTOMS) + len(QUESTIONS) + len(RED_FLAGS) + len(REMEDIES) + len(PRODUCTS)}")


if __name__ == "__main__":
    main()
