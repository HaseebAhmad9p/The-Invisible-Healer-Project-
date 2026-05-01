-- ============================================
-- SEED DATA FOR CASE 1 (User Knows Health Issue)
-- Run this after schema.sql in Supabase SQL Editor
-- ============================================

-- ============================================
-- 1. CATEGORIES
-- ============================================
INSERT INTO categories (id, name, description, status) VALUES
    ('cat_respiratory', 'Respiratory', 'Conditions affecting the respiratory system', 'active'),
    ('cat_pain', 'Pain & Inflammation', 'Pain-related conditions and inflammation', 'active'),
    ('cat_digestive', 'Digestive', 'Digestive system conditions', 'active'),
    ('cat_general', 'General', 'General health conditions', 'active')
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description;

-- ============================================
-- 2. SYMPTOMS (with embedded questions)
-- ============================================
INSERT INTO symptoms (id, name, overview, category_id, patient_phrases, synonyms, questions) VALUES
    (
        'sym_cough',
        'Cough',
        'A reflex action to clear your airways of mucus and irritants.',
        'cat_respiratory',
        ARRAY['I have a cough', 'I keep coughing', 'coughing a lot', 'can''t stop coughing'],
        ARRAY['tussis', 'coughing'],
        '[
            {
                "id": "q_cough_duration",
                "text": "How long have you had this cough?",
                "type": "duration",
                "units": "days",
                "order": 1
            },
            {
                "id": "q_cough_type",
                "text": "Is the cough dry or producing mucus?",
                "type": "single_choice",
                "options": ["Dry cough", "Some mucus", "Lots of mucus"],
                "order": 2
            },
            {
                "id": "q_cough_severity",
                "text": "How severe is your cough on a scale of 1-10?",
                "type": "scale_1_10",
                "order": 3
            }
        ]'::jsonb
    ),
    (
        'sym_runny_nose',
        'Runny Nose',
        'Excess drainage of mucus from the nose.',
        'cat_respiratory',
        ARRAY['runny nose', 'nose is running', 'nasal discharge', 'my nose keeps dripping'],
        ARRAY['rhinorrhea', 'nasal discharge'],
        '[
            {
                "id": "q_runny_duration",
                "text": "How long have you had a runny nose?",
                "type": "duration",
                "units": "days",
                "order": 1
            },
            {
                "id": "q_runny_color",
                "text": "What color is the discharge?",
                "type": "single_choice",
                "options": ["Clear/watery", "White/cloudy", "Yellow", "Green"],
                "order": 2
            }
        ]'::jsonb
    ),
    (
        'sym_sore_throat',
        'Sore Throat',
        'Pain, scratchiness or irritation of the throat.',
        'cat_respiratory',
        ARRAY['sore throat', 'throat hurts', 'scratchy throat', 'pain when swallowing'],
        ARRAY['pharyngitis', 'throat pain'],
        '[
            {
                "id": "q_throat_duration",
                "text": "How long has your throat been sore?",
                "type": "duration",
                "units": "days",
                "order": 1
            },
            {
                "id": "q_throat_severity",
                "text": "How severe is the pain on a scale of 1-10?",
                "type": "scale_1_10",
                "order": 2
            },
            {
                "id": "q_throat_swallow",
                "text": "Does it hurt more when swallowing?",
                "type": "yes_no",
                "order": 3
            }
        ]'::jsonb
    ),
    (
        'sym_congestion',
        'Nasal Congestion',
        'Blocked or stuffy nose due to swollen nasal tissues.',
        'cat_respiratory',
        ARRAY['stuffy nose', 'blocked nose', 'congested', 'can''t breathe through nose'],
        ARRAY['nasal obstruction', 'stuffiness'],
        '[
            {
                "id": "q_congestion_duration",
                "text": "How long have you been congested?",
                "type": "duration",
                "units": "days",
                "order": 1
            },
            {
                "id": "q_congestion_side",
                "text": "Is it on one side or both?",
                "type": "single_choice",
                "options": ["Both sides", "Left side only", "Right side only", "Alternates"],
                "order": 2
            }
        ]'::jsonb
    ),
    (
        'sym_headache',
        'Headache',
        'Pain in any region of the head.',
        'cat_pain',
        ARRAY['headache', 'head hurts', 'head pain', 'my head is pounding'],
        ARRAY['cephalalgia', 'head pain'],
        '[
            {
                "id": "q_headache_duration",
                "text": "How long have you had this headache?",
                "type": "duration",
                "units": "hours",
                "order": 1
            },
            {
                "id": "q_headache_severity",
                "text": "How severe is the headache on a scale of 1-10?",
                "type": "scale_1_10",
                "order": 2
            },
            {
                "id": "q_headache_location",
                "text": "Where is the pain located?",
                "type": "single_choice",
                "options": ["Forehead", "Temples", "Back of head", "All over"],
                "order": 3
            }
        ]'::jsonb
    ),
    (
        'sym_fatigue',
        'Fatigue',
        'A feeling of tiredness or lack of energy.',
        'cat_general',
        ARRAY['tired', 'exhausted', 'no energy', 'fatigued', 'feeling weak'],
        ARRAY['tiredness', 'exhaustion', 'lethargy'],
        '[
            {
                "id": "q_fatigue_duration",
                "text": "How long have you been feeling fatigued?",
                "type": "duration",
                "units": "days",
                "order": 1
            },
            {
                "id": "q_fatigue_severity",
                "text": "How severe is your fatigue on a scale of 1-10?",
                "type": "scale_1_10",
                "order": 2
            }
        ]'::jsonb
    ),
    (
        'sym_fever',
        'Fever',
        'A temporary increase in body temperature, often due to illness.',
        'cat_general',
        ARRAY['fever', 'high temperature', 'feeling hot', 'burning up'],
        ARRAY['pyrexia', 'febrile'],
        '[
            {
                "id": "q_fever_temp",
                "text": "What is your temperature (if measured)?",
                "type": "free_text",
                "order": 1
            },
            {
                "id": "q_fever_duration",
                "text": "How long have you had the fever?",
                "type": "duration",
                "units": "days",
                "order": 2
            }
        ]'::jsonb
    ),
    (
        'sym_body_aches',
        'Body Aches',
        'Generalized pain or soreness throughout the body.',
        'cat_pain',
        ARRAY['body aches', 'muscles hurt', 'aching all over', 'muscle pain'],
        ARRAY['myalgia', 'muscle soreness'],
        '[
            {
                "id": "q_aches_severity",
                "text": "How severe are the body aches on a scale of 1-10?",
                "type": "scale_1_10",
                "order": 1
            }
        ]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    overview = EXCLUDED.overview,
    category_id = EXCLUDED.category_id,
    patient_phrases = EXCLUDED.patient_phrases,
    synonyms = EXCLUDED.synonyms,
    questions = EXCLUDED.questions;

-- ============================================
-- 3. HEALTH ISSUES
-- ============================================
INSERT INTO health_issues (id, name, category_id, overview, aliases, severity_class, baseline_product_ids, baseline_remedy_ids, red_flag_ids, status) VALUES
    (
        'dis_common_cold',
        'Common Cold',
        'cat_respiratory',
        'A viral infection of the upper respiratory tract. Usually harmless and resolves within 7-10 days. Symptoms include runny nose, sore throat, cough, and congestion.',
        ARRAY['cold', 'head cold', 'viral cold', 'rhinovirus'],
        'mild',
        ARRAY['prod_acetaminophen', 'prod_decongestant'],
        ARRAY['rem_rest', 'rem_hydration', 'rem_honey_lemon'],
        ARRAY['rf_high_fever', 'rf_breathing_difficulty'],
        'published'
    ),
    (
        'dis_flu',
        'Influenza (Flu)',
        'cat_respiratory',
        'A contagious respiratory illness caused by influenza viruses. More severe than common cold with sudden onset of fever, body aches, and fatigue.',
        ARRAY['flu', 'influenza', 'seasonal flu'],
        'moderate',
        ARRAY['prod_acetaminophen', 'prod_ibuprofen'],
        ARRAY['rem_rest', 'rem_hydration'],
        ARRAY['rf_high_fever', 'rf_breathing_difficulty', 'rf_severe_symptoms'],
        'published'
    ),
    (
        'dis_allergies',
        'Seasonal Allergies',
        'cat_respiratory',
        'An immune system response to airborne substances like pollen, causing sneezing, runny nose, and itchy eyes.',
        ARRAY['allergies', 'hay fever', 'allergic rhinitis', 'pollen allergy'],
        'mild',
        ARRAY['prod_antihistamine', 'prod_nasal_spray'],
        ARRAY['rem_avoid_allergens', 'rem_nasal_rinse'],
        ARRAY[]::TEXT[],
        'published'
    ),
    (
        'dis_headache',
        'Tension Headache',
        'cat_pain',
        'A common type of headache characterized by a dull, aching pain and tightness around the forehead or back of head.',
        ARRAY['headache', 'tension headache', 'stress headache', 'head pain'],
        'mild',
        ARRAY['prod_acetaminophen', 'prod_ibuprofen'],
        ARRAY['rem_rest', 'rem_hydration', 'rem_reduce_stress'],
        ARRAY['rf_severe_headache', 'rf_vision_changes'],
        'published'
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    overview = EXCLUDED.overview,
    aliases = EXCLUDED.aliases,
    severity_class = EXCLUDED.severity_class,
    baseline_product_ids = EXCLUDED.baseline_product_ids,
    baseline_remedy_ids = EXCLUDED.baseline_remedy_ids,
    red_flag_ids = EXCLUDED.red_flag_ids,
    status = EXCLUDED.status;

-- ============================================
-- 4. DISEASE-SYMPTOM LINKS
-- ============================================
-- Common Cold symptoms
INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_hallmark, typical) VALUES
    ('dis_common_cold', 'sym_runny_nose', 0.9, true, 'common'),
    ('dis_common_cold', 'sym_sore_throat', 0.8, true, 'common'),
    ('dis_common_cold', 'sym_cough', 0.7, false, 'common'),
    ('dis_common_cold', 'sym_congestion', 0.7, false, 'common'),
    ('dis_common_cold', 'sym_fatigue', 0.4, false, 'less_common'),
    ('dis_common_cold', 'sym_headache', 0.3, false, 'less_common')
ON CONFLICT (disease_id, symptom_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    is_hallmark = EXCLUDED.is_hallmark,
    typical = EXCLUDED.typical;

-- Flu symptoms
INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_hallmark, typical) VALUES
    ('dis_flu', 'sym_fever', 0.95, true, 'common'),
    ('dis_flu', 'sym_body_aches', 0.9, true, 'common'),
    ('dis_flu', 'sym_fatigue', 0.85, true, 'common'),
    ('dis_flu', 'sym_cough', 0.7, false, 'common'),
    ('dis_flu', 'sym_headache', 0.6, false, 'common'),
    ('dis_flu', 'sym_sore_throat', 0.5, false, 'less_common')
ON CONFLICT (disease_id, symptom_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    is_hallmark = EXCLUDED.is_hallmark,
    typical = EXCLUDED.typical;

-- Allergies symptoms
INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_hallmark, typical) VALUES
    ('dis_allergies', 'sym_runny_nose', 0.9, true, 'common'),
    ('dis_allergies', 'sym_congestion', 0.8, true, 'common')
ON CONFLICT (disease_id, symptom_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    is_hallmark = EXCLUDED.is_hallmark,
    typical = EXCLUDED.typical;

-- Headache symptoms
INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_hallmark, typical) VALUES
    ('dis_headache', 'sym_headache', 1.0, true, 'common'),
    ('dis_headache', 'sym_fatigue', 0.4, false, 'less_common')
ON CONFLICT (disease_id, symptom_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    is_hallmark = EXCLUDED.is_hallmark,
    typical = EXCLUDED.typical;

-- ============================================
-- 5. PRODUCTS
-- ============================================
INSERT INTO products (id, name, category_id, recommended_dosage, warnings, linked_symptoms) VALUES
    (
        'prod_acetaminophen',
        'Acetaminophen (Tylenol)',
        'cat_pain',
        '500-1000mg every 4-6 hours as needed. Max 4000mg/day.',
        ARRAY['Do not exceed recommended dose', 'Avoid with liver disease', 'Check other medications for acetaminophen content'],
        '[
            {"symptom_id": "sym_headache", "priority": 1, "notes": "First-line for headache relief"},
            {"symptom_id": "sym_fever", "priority": 1, "notes": "Reduces fever"},
            {"symptom_id": "sym_sore_throat", "priority": 2, "notes": "Helps with throat pain"},
            {"symptom_id": "sym_body_aches", "priority": 2, "notes": "Relieves muscle aches"}
        ]'::jsonb
    ),
    (
        'prod_ibuprofen',
        'Ibuprofen (Advil/Motrin)',
        'cat_pain',
        '200-400mg every 4-6 hours as needed. Max 1200mg/day (OTC).',
        ARRAY['Take with food', 'Avoid with stomach ulcers', 'Not recommended for certain heart conditions'],
        '[
            {"symptom_id": "sym_headache", "priority": 1, "notes": "Effective for headaches"},
            {"symptom_id": "sym_body_aches", "priority": 1, "notes": "Anti-inflammatory for muscle pain"},
            {"symptom_id": "sym_fever", "priority": 1, "notes": "Reduces fever"}
        ]'::jsonb
    ),
    (
        'prod_decongestant',
        'Pseudoephedrine (Sudafed)',
        'cat_respiratory',
        '60mg every 4-6 hours. Max 240mg/day.',
        ARRAY['May cause insomnia', 'Avoid with high blood pressure', 'Do not use before bedtime'],
        '[
            {"symptom_id": "sym_congestion", "priority": 1, "notes": "Relieves nasal congestion"},
            {"symptom_id": "sym_runny_nose", "priority": 2, "notes": "May help with drainage"}
        ]'::jsonb
    ),
    (
        'prod_antihistamine',
        'Cetirizine (Zyrtec)',
        'cat_respiratory',
        '10mg once daily.',
        ARRAY['May cause drowsiness', 'Avoid alcohol'],
        '[
            {"symptom_id": "sym_runny_nose", "priority": 1, "notes": "Stops histamine-related runny nose"},
            {"symptom_id": "sym_congestion", "priority": 2, "notes": "Helps with allergic congestion"}
        ]'::jsonb
    ),
    (
        'prod_nasal_spray',
        'Saline Nasal Spray',
        'cat_respiratory',
        'Use as needed, 2-3 sprays per nostril.',
        ARRAY['Safe for frequent use', 'No known drug interactions'],
        '[
            {"symptom_id": "sym_congestion", "priority": 1, "notes": "Moisturizes and clears nasal passages"},
            {"symptom_id": "sym_runny_nose", "priority": 2, "notes": "Helps thin mucus"}
        ]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    recommended_dosage = EXCLUDED.recommended_dosage,
    warnings = EXCLUDED.warnings,
    linked_symptoms = EXCLUDED.linked_symptoms;

-- ============================================
-- 6. REMEDIES
-- ============================================
INSERT INTO remedies (id, name, category_id, action_type, instructions, warnings, linked_symptoms) VALUES
    (
        'rem_rest',
        'Rest',
        'cat_general',
        'rest',
        'Get plenty of sleep and avoid strenuous activities. Aim for 7-9 hours of sleep per night.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_fatigue", "priority": 1, "notes": "Essential for recovery"},
            {"symptom_id": "sym_fever", "priority": 1, "notes": "Body needs rest to fight infection"}
        ]'::jsonb
    ),
    (
        'rem_hydration',
        'Stay Hydrated',
        'cat_general',
        'hydration',
        'Drink plenty of fluids - water, herbal tea, clear broths. Aim for 8+ glasses per day.',
        ARRAY['Avoid excessive caffeine', 'Avoid alcohol'],
        '[
            {"symptom_id": "sym_fever", "priority": 1, "notes": "Prevents dehydration from fever"},
            {"symptom_id": "sym_sore_throat", "priority": 1, "notes": "Soothes throat"},
            {"symptom_id": "sym_cough", "priority": 2, "notes": "Thins mucus"}
        ]'::jsonb
    ),
    (
        'rem_honey_lemon',
        'Honey and Lemon',
        'cat_respiratory',
        'oral',
        'Mix 1-2 tablespoons of honey with warm water and lemon juice. Drink as needed.',
        ARRAY['Not suitable for children under 1 year'],
        '[
            {"symptom_id": "sym_sore_throat", "priority": 1, "notes": "Soothes and coats throat"},
            {"symptom_id": "sym_cough", "priority": 1, "notes": "Natural cough suppressant"}
        ]'::jsonb
    ),
    (
        'rem_nasal_rinse',
        'Nasal Saline Rinse',
        'cat_respiratory',
        'other',
        'Use a neti pot or saline rinse kit to flush nasal passages with sterile saline solution.',
        ARRAY['Use only sterile or distilled water', 'Clean equipment after each use'],
        '[
            {"symptom_id": "sym_congestion", "priority": 1, "notes": "Clears nasal passages"},
            {"symptom_id": "sym_runny_nose", "priority": 2, "notes": "Helps flush irritants"}
        ]'::jsonb
    ),
    (
        'rem_avoid_allergens',
        'Avoid Allergens',
        'cat_respiratory',
        'other',
        'Stay indoors during high pollen counts. Keep windows closed. Shower after being outdoors.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_runny_nose", "priority": 1, "notes": "Prevents allergic reactions"},
            {"symptom_id": "sym_congestion", "priority": 1, "notes": "Reduces exposure to triggers"}
        ]'::jsonb
    ),
    (
        'rem_reduce_stress',
        'Stress Reduction',
        'cat_general',
        'other',
        'Practice relaxation techniques such as deep breathing, meditation, or gentle stretching.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_headache", "priority": 1, "notes": "Tension headaches often stress-related"}
        ]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    action_type = EXCLUDED.action_type,
    instructions = EXCLUDED.instructions,
    warnings = EXCLUDED.warnings,
    linked_symptoms = EXCLUDED.linked_symptoms;

-- ============================================
-- 7. RED FLAGS
-- ============================================
INSERT INTO red_flags (id, name, category_id, urgency, message, triggers) VALUES
    (
        'rf_high_fever',
        'High Fever',
        'cat_general',
        'clinician_soon',
        'A fever above 103°F (39.4°C) or lasting more than 3 days requires medical attention.',
        '[
            {"condition": "fever_temp_gt", "value": 103},
            {"condition": "fever_duration_gt", "value": 3, "unit": "days"}
        ]'::jsonb
    ),
    (
        'rf_breathing_difficulty',
        'Difficulty Breathing',
        'cat_respiratory',
        'emergency',
        'Seek immediate medical care if you are having difficulty breathing or shortness of breath.',
        '[
            {"condition": "symptom_present", "symptom": "shortness_of_breath"},
            {"condition": "symptom_severity_gt", "symptom": "breathing", "value": 7}
        ]'::jsonb
    ),
    (
        'rf_severe_symptoms',
        'Severe Symptoms',
        'cat_general',
        'urgent',
        'If symptoms are severe or rapidly worsening, seek medical attention promptly.',
        '[
            {"condition": "any_symptom_severity_gt", "value": 8}
        ]'::jsonb
    ),
    (
        'rf_severe_headache',
        'Severe Headache',
        'cat_pain',
        'urgent',
        'A sudden, severe headache unlike any you have had before requires immediate evaluation.',
        '[
            {"condition": "symptom_severity_eq", "symptom": "sym_headache", "value": 10},
            {"condition": "sudden_onset", "symptom": "sym_headache"}
        ]'::jsonb
    ),
    (
        'rf_vision_changes',
        'Vision Changes',
        'cat_general',
        'urgent',
        'If you experience vision changes with your headache, seek medical attention immediately.',
        '[
            {"condition": "symptom_present", "symptom": "vision_changes"}
        ]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    urgency = EXCLUDED.urgency,
    message = EXCLUDED.message,
    triggers = EXCLUDED.triggers;

-- ============================================
-- SUCCESS MESSAGE
-- ============================================
SELECT 'Seed data inserted successfully!' as status,
       (SELECT COUNT(*) FROM health_issues) as health_issues_count,
       (SELECT COUNT(*) FROM symptoms) as symptoms_count,
       (SELECT COUNT(*) FROM disease_symptoms) as disease_symptom_links,
       (SELECT COUNT(*) FROM products) as products_count,
       (SELECT COUNT(*) FROM remedies) as remedies_count,
       (SELECT COUNT(*) FROM red_flags) as red_flags_count;
