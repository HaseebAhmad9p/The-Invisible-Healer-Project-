

-- ============================================
-- 1. CATEGORIES
-- ============================================
INSERT INTO categories (id, name, description, status) VALUES
    ('cat_respiratory', 'Respiratory', 'Conditions affecting lungs and airways', 'active'),
    ('cat_ent', 'ENT (Ear, Nose, Throat)', 'Ear, nose, throat, and sinus conditions', 'active'),
    ('cat_allergic', 'Allergic / Immunologic', 'Allergic responses and hypersensitivity conditions', 'active'),
    ('cat_digestive', 'Digestive / Gastrointestinal', 'Stomach, intestines, and digestion', 'active'),
    ('cat_musculoskeletal', 'Musculoskeletal', 'Muscles, bones, joints, and soft tissue', 'active'),
    ('cat_neurological', 'Neurological', 'Brain, nerves, and related symptoms', 'active'),
    ('cat_dermatological', 'Dermatological / Skin', 'Skin, hair, and nail conditions', 'active'),
    ('cat_urological', 'Urological', 'Urinary system and kidney conditions', 'active'),
    ('cat_mental_health', 'Mental Health', 'Emotional and psychological conditions', 'active'),
    ('cat_endocrine', 'Endocrine / Metabolic', 'Hormones and metabolic conditions', 'active'),
    ('cat_reproductive', 'Reproductive / Sexual Health', 'Reproductive system conditions', 'active'),
    ('cat_cardiovascular', 'Cardiovascular', 'Heart and blood vessel conditions', 'active'),
    ('cat_general', 'General / Systemic', 'General or multi-system conditions', 'active')
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    status = EXCLUDED.status;

-- ============================================
-- 2. SYMPTOMS (with embedded questions)
-- ============================================
INSERT INTO symptoms (id, name, overview, category_id, patient_phrases, synonyms, questions) VALUES
    (
        'sym_cough',
        'Cough',
        'A reflex to clear the airways of mucus or irritants.',
        'cat_respiratory',
        ARRAY['coughing', 'dry cough', 'persistent cough'],
        ARRAY['tussis'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_shortness_of_breath',
        'Shortness of Breath',
        'Difficulty breathing or feeling out of breath.',
        'cat_respiratory',
        ARRAY['short of breath', 'hard to breathe', 'out of breath'],
        ARRAY['dyspnea', 'breathlessness'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_wheezing',
        'Wheezing',
        'A high-pitched whistling sound when breathing.',
        'cat_respiratory',
        ARRAY['wheezing', 'whistling breath'],
        ARRAY['wheeze'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_nasal_congestion',
        'Nasal Congestion',
        'Blocked or stuffy nose due to swollen nasal tissues.',
        'cat_ent',
        ARRAY['stuffy nose', 'blocked nose', 'congested nose'],
        ARRAY['nasal obstruction'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_runny_nose',
        'Runny Nose',
        'Excess drainage of mucus from the nose.',
        'cat_ent',
        ARRAY['runny nose', 'nose is running', 'nasal drip'],
        ARRAY['rhinorrhea'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_sneezing',
        'Sneezing',
        'Involuntary expulsion of air from the nose and mouth.',
        'cat_ent',
        ARRAY['sneezing a lot', 'frequent sneezes'],
        ARRAY['sternutation'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_sore_throat',
        'Sore Throat',
        'Pain or irritation in the throat.',
        'cat_ent',
        ARRAY['sore throat', 'throat pain', 'scratchy throat'],
        ARRAY['pharyngitis'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_ear_pain',
        'Ear Pain',
        'Pain in or around the ear.',
        'cat_ent',
        ARRAY['earache', 'ear pain', 'ear hurts'],
        ARRAY['otalgia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_sinus_pressure',
        'Sinus Pressure',
        'Pressure or pain in the face or forehead area.',
        'cat_ent',
        ARRAY['sinus pressure', 'face pressure', 'sinus pain'],
        ARRAY['sinus pain'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_fever',
        'Fever',
        'Raised body temperature above normal.',
        'cat_general',
        ARRAY['fever', 'feeling hot', 'high temperature'],
        ARRAY['pyrexia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_fatigue',
        'Fatigue',
        'Persistent tiredness or lack of energy.',
        'cat_general',
        ARRAY['tired', 'exhausted', 'no energy'],
        ARRAY['tiredness', 'lethargy'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_headache',
        'Headache',
        'Pain in any region of the head.',
        'cat_neurological',
        ARRAY['headache', 'head pain', 'head is pounding'],
        ARRAY['cephalalgia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_muscle_pain',
        'Muscle Pain',
        'Aching or soreness in muscles.',
        'cat_musculoskeletal',
        ARRAY['muscle pain', 'muscles ache', 'sore muscles'],
        ARRAY['myalgia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_nausea',
        'Nausea',
        'Queasy feeling or urge to vomit.',
        'cat_digestive',
        ARRAY['nausea', 'queasy', 'feel sick'],
        ARRAY['queasiness'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_vomiting',
        'Vomiting',
        'Forceful expulsion of stomach contents.',
        'cat_digestive',
        ARRAY['vomiting', 'throwing up', 'been sick'],
        ARRAY['emesis'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_diarrhea',
        'Diarrhea',
        'Loose, watery stools occurring more often than usual.',
        'cat_digestive',
        ARRAY['diarrhea', 'loose stools', 'watery stools'],
        ARRAY['loose stools'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_constipation',
        'Constipation',
        'Infrequent or difficult bowel movements.',
        'cat_digestive',
        ARRAY['constipation', 'hard stools', 'cannot go'],
        ARRAY['constipation'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_abdominal_pain',
        'Abdominal Pain',
        'Pain or discomfort in the abdomen.',
        'cat_digestive',
        ARRAY['stomach pain', 'belly pain', 'abdominal cramps'],
        ARRAY['abdominal pain'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_bloating',
        'Bloating',
        'Feeling of fullness or swelling in the abdomen.',
        'cat_digestive',
        ARRAY['bloating', 'stomach feels full', 'distended belly'],
        ARRAY['abdominal distension'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_heartburn',
        'Heartburn',
        'Burning sensation in the chest from acid reflux.',
        'cat_digestive',
        ARRAY['heartburn', 'acid reflux', 'burning in chest'],
        ARRAY['pyrosis'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_back_pain',
        'Back Pain',
        'Pain in the upper or lower back.',
        'cat_musculoskeletal',
        ARRAY['back pain', 'back hurts', 'sore back'],
        ARRAY['dorsalgia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_neck_pain',
        'Neck Pain',
        'Pain or discomfort in the neck.',
        'cat_musculoskeletal',
        ARRAY['neck pain', 'stiff neck', 'neck hurts'],
        ARRAY['cervicalgia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_joint_pain',
        'Joint Pain',
        'Pain in one or more joints.',
        'cat_musculoskeletal',
        ARRAY['joint pain', 'achy joints', 'joints hurt'],
        ARRAY['arthralgia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_stiffness',
        'Stiffness',
        'Reduced range of motion or difficulty moving.',
        'cat_musculoskeletal',
        ARRAY['stiff', 'hard to move', 'stiff joints'],
        ARRAY['stiffness'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_numbness',
        'Numbness',
        'Loss of sensation in a body area.',
        'cat_neurological',
        ARRAY['numbness', 'cannot feel', 'numb area'],
        ARRAY['paresthesia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_tingling',
        'Tingling',
        'Pins and needles sensation.',
        'cat_neurological',
        ARRAY['tingling', 'pins and needles', 'prickling'],
        ARRAY['paresthesia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_dizziness',
        'Dizziness',
        'Feeling lightheaded or unsteady.',
        'cat_neurological',
        ARRAY['dizzy', 'lightheaded', 'room spinning'],
        ARRAY['vertigo'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_rash',
        'Rash',
        'Change in skin color or texture with spots or patches.',
        'cat_dermatological',
        ARRAY['rash', 'red patches', 'skin spots'],
        ARRAY['dermatitis'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_itching',
        'Itching',
        'Irritating sensation that makes you want to scratch.',
        'cat_dermatological',
        ARRAY['itchy skin', 'itching', 'need to scratch'],
        ARRAY['pruritus'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_dry_skin',
        'Dry Skin',
        'Skin that feels rough, flaky, or tight.',
        'cat_dermatological',
        ARRAY['dry skin', 'flaky skin', 'rough skin'],
        ARRAY['xerosis'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_skin_redness',
        'Skin Redness',
        'Redness of the skin.',
        'cat_dermatological',
        ARRAY['skin redness', 'red skin', 'inflamed skin'],
        ARRAY['erythema'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_acne_lesions',
        'Acne Lesions',
        'Pimples or clogged pores on the skin.',
        'cat_dermatological',
        ARRAY['pimples', 'acne breakouts', 'zits'],
        ARRAY['acne'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_painful_urination',
        'Painful Urination',
        'Pain or burning with urination.',
        'cat_urological',
        ARRAY['burning when urinating', 'painful urination', 'stinging urine'],
        ARRAY['dysuria'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_frequent_urination',
        'Frequent Urination',
        'Needing to urinate more often than usual.',
        'cat_urological',
        ARRAY['frequent urination', 'going to bathroom a lot', 'urinate often'],
        ARRAY['polyuria'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_flank_pain',
        'Flank Pain',
        'Pain in the side between ribs and hip.',
        'cat_urological',
        ARRAY['flank pain', 'side pain', 'kidney area pain'],
        ARRAY['flank pain'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_anxiety',
        'Anxiety',
        'Excessive worry, nervousness, or fear.',
        'cat_mental_health',
        ARRAY['anxious', 'nervous', 'worried'],
        ARRAY['nervousness'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_insomnia',
        'Insomnia',
        'Difficulty falling or staying asleep.',
        'cat_mental_health',
        ARRAY['cannot sleep', 'trouble sleeping', 'poor sleep'],
        ARRAY['sleep disturbance'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_excessive_thirst',
        'Excessive Thirst',
        'Feeling very thirsty despite drinking fluids.',
        'cat_endocrine',
        ARRAY['very thirsty', 'cannot quench thirst', 'drinking a lot'],
        ARRAY['polydipsia'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_pelvic_pain',
        'Pelvic Pain',
        'Pain in the lower abdomen or pelvic area.',
        'cat_reproductive',
        ARRAY['pelvic pain', 'lower abdominal pain', 'pain in pelvis'],
        ARRAY['pelvic pain'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
        ]'::jsonb
    ),
    (
        'sym_menstrual_cramps',
        'Menstrual Cramps',
        'Cramping pain during menstruation.',
        'cat_reproductive',
        ARRAY['menstrual cramps', 'period cramps', 'cramps during period'],
        ARRAY['dysmenorrhea'],
        '[
            {"id": "q_duration", "text": "How long have you had this symptom?", "type": "duration", "units": "days", "order": 1},
            {"id": "q_severity", "text": "How severe is it on a scale of 1-10?", "type": "scale_1_10", "order": 2}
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
-- 3. PRODUCTS
-- ============================================
INSERT INTO products (id, name, category_id, recommended_dosage, warnings, linked_symptoms) VALUES
    (
        'prod_acetaminophen',
        'Acetaminophen',
        'cat_general',
        '500-1000 mg every 6 hours as needed. Max 3000 mg/day.',
        ARRAY['Do not exceed recommended dose', 'Avoid with liver disease', 'Check other medications for acetaminophen'],
        '[
            {"symptom_id": "sym_fever", "priority": 1, "notes": "Reduces fever"},
            {"symptom_id": "sym_headache", "priority": 1, "notes": "Pain relief"},
            {"symptom_id": "sym_muscle_pain", "priority": 2, "notes": "Helps with aches"},
            {"symptom_id": "sym_back_pain", "priority": 2, "notes": "General pain relief"},
            {"symptom_id": "sym_menstrual_cramps", "priority": 2, "notes": "Cramps relief"}
        ]'::jsonb
    ),
    (
        'prod_ibuprofen',
        'Ibuprofen',
        'cat_general',
        '200-400 mg every 6-8 hours as needed. Max 1200 mg/day.',
        ARRAY['Take with food', 'Avoid with stomach ulcers', 'Not for late pregnancy'],
        '[
            {"symptom_id": "sym_joint_pain", "priority": 1, "notes": "Inflammation relief"},
            {"symptom_id": "sym_back_pain", "priority": 1, "notes": "Pain relief"},
            {"symptom_id": "sym_muscle_pain", "priority": 1, "notes": "Aches and strain"},
            {"symptom_id": "sym_menstrual_cramps", "priority": 1, "notes": "Cramp relief"},
            {"symptom_id": "sym_headache", "priority": 2, "notes": "Pain relief"}
        ]'::jsonb
    ),
    (
        'prod_cough_suppressant',
        'Dextromethorphan',
        'cat_respiratory',
        'Use as directed on label every 4-6 hours.',
        ARRAY['May cause drowsiness', 'Do not combine with MAO inhibitors'],
        '[
            {"symptom_id": "sym_cough", "priority": 1, "notes": "Reduces cough frequency"},
            {"symptom_id": "sym_sore_throat", "priority": 2, "notes": "Helps reduce throat irritation"}
        ]'::jsonb
    ),
    (
        'prod_expectorant',
        'Guaifenesin',
        'cat_respiratory',
        'Use as directed on label every 12 hours.',
        ARRAY['Drink plenty of water', 'Do not exceed label dose'],
        '[
            {"symptom_id": "sym_cough", "priority": 1, "notes": "Loosens mucus"},
            {"symptom_id": "sym_wheezing", "priority": 2, "notes": "May help clear airways"}
        ]'::jsonb
    ),
    (
        'prod_decongestant',
        'Pseudoephedrine',
        'cat_ent',
        '60 mg every 4-6 hours. Max 240 mg/day.',
        ARRAY['May raise blood pressure', 'May cause insomnia', 'Avoid late evening use'],
        '[
            {"symptom_id": "sym_nasal_congestion", "priority": 1, "notes": "Relieves nasal blockage"},
            {"symptom_id": "sym_sinus_pressure", "priority": 1, "notes": "Reduces sinus pressure"},
            {"symptom_id": "sym_runny_nose", "priority": 2, "notes": "Decreases drainage"}
        ]'::jsonb
    ),
    (
        'prod_antihistamine',
        'Cetirizine',
        'cat_allergic',
        '10 mg once daily.',
        ARRAY['May cause drowsiness', 'Avoid alcohol'],
        '[
            {"symptom_id": "sym_sneezing", "priority": 1, "notes": "Reduces sneezing"},
            {"symptom_id": "sym_runny_nose", "priority": 1, "notes": "Reduces runny nose"},
            {"symptom_id": "sym_itching", "priority": 2, "notes": "Helps itching"}
        ]'::jsonb
    ),
    (
        'prod_nasal_saline_spray',
        'Saline Nasal Spray',
        'cat_ent',
        '2-3 sprays per nostril as needed.',
        ARRAY['Clean nozzle after use'],
        '[
            {"symptom_id": "sym_nasal_congestion", "priority": 1, "notes": "Moisturizes and clears"},
            {"symptom_id": "sym_runny_nose", "priority": 2, "notes": "Helps thin mucus"},
            {"symptom_id": "sym_sinus_pressure", "priority": 2, "notes": "May reduce pressure"}
        ]'::jsonb
    ),
    (
        'prod_antacid',
        'Calcium Carbonate Antacid',
        'cat_digestive',
        'Chew 1-2 tablets as needed after meals.',
        ARRAY['Do not exceed label maximum', 'Separate from other medications'],
        '[
            {"symptom_id": "sym_heartburn", "priority": 1, "notes": "Neutralizes acid"},
            {"symptom_id": "sym_abdominal_pain", "priority": 2, "notes": "May ease upper stomach pain"}
        ]'::jsonb
    ),
    (
        'prod_antidiarrheal',
        'Loperamide',
        'cat_digestive',
        '2 mg after each loose stool. Max 8 mg/day OTC.',
        ARRAY['Do not use with high fever or bloody stools'],
        '[
            {"symptom_id": "sym_diarrhea", "priority": 1, "notes": "Reduces loose stools"}
        ]'::jsonb
    ),
    (
        'prod_bismuth',
        'Bismuth Subsalicylate',
        'cat_digestive',
        'Follow label dosing for nausea or diarrhea.',
        ARRAY['May darken stool or tongue', 'Avoid in aspirin allergy'],
        '[
            {"symptom_id": "sym_nausea", "priority": 1, "notes": "Settles stomach"},
            {"symptom_id": "sym_diarrhea", "priority": 2, "notes": "May reduce diarrhea"},
            {"symptom_id": "sym_abdominal_pain", "priority": 2, "notes": "Soothes stomach"}
        ]'::jsonb
    ),
    (
        'prod_fiber_supplement',
        'Psyllium Fiber Supplement',
        'cat_digestive',
        'Mix with water 1-2 times daily.',
        ARRAY['Drink plenty of water', 'Start with small dose'],
        '[
            {"symptom_id": "sym_constipation", "priority": 1, "notes": "Improves bowel regularity"},
            {"symptom_id": "sym_bloating", "priority": 2, "notes": "May reduce bloating"}
        ]'::jsonb
    ),
    (
        'prod_topical_hydrocortisone',
        'Hydrocortisone 1% Cream',
        'cat_dermatological',
        'Apply a thin layer 1-2 times daily.',
        ARRAY['Avoid broken skin', 'Stop if irritation worsens'],
        '[
            {"symptom_id": "sym_rash", "priority": 1, "notes": "Reduces inflammation"},
            {"symptom_id": "sym_itching", "priority": 1, "notes": "Relieves itching"},
            {"symptom_id": "sym_skin_redness", "priority": 2, "notes": "Calms redness"}
        ]'::jsonb
    ),
    (
        'prod_benzoyl_peroxide',
        'Benzoyl Peroxide 2.5-5% Gel',
        'cat_dermatological',
        'Apply once daily; increase as tolerated.',
        ARRAY['May bleach fabrics', 'Can cause dryness'],
        '[
            {"symptom_id": "sym_acne_lesions", "priority": 1, "notes": "Targets acne lesions"},
            {"symptom_id": "sym_skin_redness", "priority": 2, "notes": "Reduces inflammation"}
        ]'::jsonb
    ),
    (
        'prod_antifungal_cream',
        'Clotrimazole 1% Cream',
        'cat_dermatological',
        'Apply twice daily for 2-4 weeks.',
        ARRAY['Keep area clean and dry'],
        '[
            {"symptom_id": "sym_rash", "priority": 1, "notes": "Treats fungal rash"},
            {"symptom_id": "sym_itching", "priority": 1, "notes": "Relieves itching"}
        ]'::jsonb
    ),
    (
        'prod_urinary_analgesic',
        'Phenazopyridine',
        'cat_urological',
        'Take after meals as directed on label.',
        ARRAY['May turn urine orange', 'Short-term use only'],
        '[
            {"symptom_id": "sym_painful_urination", "priority": 1, "notes": "Reduces burning"},
            {"symptom_id": "sym_pelvic_pain", "priority": 2, "notes": "Comfort"},
            {"symptom_id": "sym_frequent_urination", "priority": 2, "notes": "Irritation relief"}
        ]'::jsonb
    ),
    (
        'prod_oral_rehydration_salts',
        'Oral Rehydration Salts',
        'cat_general',
        'Mix with clean water and sip frequently.',
        ARRAY['Use prepared solution within 24 hours'],
        '[
            {"symptom_id": "sym_diarrhea", "priority": 1, "notes": "Replaces fluids"},
            {"symptom_id": "sym_vomiting", "priority": 1, "notes": "Replaces fluids"},
            {"symptom_id": "sym_excessive_thirst", "priority": 1, "notes": "Hydration support"}
        ]'::jsonb
    ),
    (
        'prod_sleep_aid_melatonin',
        'Melatonin',
        'cat_mental_health',
        '1-3 mg 30-60 minutes before bed.',
        ARRAY['May cause next day drowsiness'],
        '[
            {"symptom_id": "sym_insomnia", "priority": 1, "notes": "Supports sleep onset"}
        ]'::jsonb
    ),
    (
        'prod_antiemetic',
        'Dimenhydrinate',
        'cat_digestive',
        'Use as directed on label every 4-6 hours.',
        ARRAY['May cause drowsiness', 'Avoid alcohol'],
        '[
            {"symptom_id": "sym_nausea", "priority": 1, "notes": "Reduces nausea"},
            {"symptom_id": "sym_vomiting", "priority": 1, "notes": "Prevents vomiting"},
            {"symptom_id": "sym_dizziness", "priority": 2, "notes": "Helps motion-related nausea"}
        ]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    recommended_dosage = EXCLUDED.recommended_dosage,
    warnings = EXCLUDED.warnings,
    linked_symptoms = EXCLUDED.linked_symptoms;

-- ============================================
-- 4. REMEDIES
-- ============================================
INSERT INTO remedies (id, name, category_id, action_type, instructions, warnings, linked_symptoms) VALUES
    (
        'rem_rest',
        'Rest',
        'cat_general',
        'rest',
        'Prioritize sleep and reduce activity until symptoms improve.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_fatigue", "priority": 1, "notes": "Supports recovery"},
            {"symptom_id": "sym_fever", "priority": 2, "notes": "Helps recovery"},
            {"symptom_id": "sym_muscle_pain", "priority": 2, "notes": "Eases strain"},
            {"symptom_id": "sym_headache", "priority": 2, "notes": "Rest can reduce pain"}
        ]'::jsonb
    ),
    (
        'rem_hydration',
        'Stay Hydrated',
        'cat_general',
        'hydration',
        'Drink water regularly and aim for pale urine.',
        ARRAY['Limit alcohol and excess caffeine'],
        '[
            {"symptom_id": "sym_fever", "priority": 1, "notes": "Prevents dehydration"},
            {"symptom_id": "sym_diarrhea", "priority": 1, "notes": "Replaces fluids"},
            {"symptom_id": "sym_vomiting", "priority": 1, "notes": "Replaces fluids"},
            {"symptom_id": "sym_excessive_thirst", "priority": 1, "notes": "Hydration support"}
        ]'::jsonb
    ),
    (
        'rem_steam_inhalation',
        'Steam Inhalation',
        'cat_respiratory',
        'breathing',
        'Inhale warm steam for 5-10 minutes to ease congestion.',
        ARRAY['Avoid hot steam to prevent burns'],
        '[
            {"symptom_id": "sym_nasal_congestion", "priority": 1, "notes": "Loosens mucus"},
            {"symptom_id": "sym_cough", "priority": 2, "notes": "Soothes airway"},
            {"symptom_id": "sym_sinus_pressure", "priority": 2, "notes": "Relieves pressure"}
        ]'::jsonb
    ),
    (
        'rem_saline_rinse',
        'Nasal Saline Rinse',
        'cat_ent',
        'other',
        'Rinse nasal passages with sterile saline once or twice daily.',
        ARRAY['Use sterile or distilled water'],
        '[
            {"symptom_id": "sym_nasal_congestion", "priority": 1, "notes": "Clears passages"},
            {"symptom_id": "sym_runny_nose", "priority": 2, "notes": "Flushes irritants"},
            {"symptom_id": "sym_sinus_pressure", "priority": 2, "notes": "Reduces pressure"}
        ]'::jsonb
    ),
    (
        'rem_warm_salt_gargle',
        'Warm Salt Water Gargle',
        'cat_ent',
        'other',
        'Gargle warm salt water several times daily.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_sore_throat", "priority": 1, "notes": "Soothes throat"}
        ]'::jsonb
    ),
    (
        'rem_honey_lemon',
        'Honey and Lemon',
        'cat_respiratory',
        'oral',
        'Mix honey and lemon in warm water and sip slowly.',
        ARRAY['Not for children under 1 year'],
        '[
            {"symptom_id": "sym_cough", "priority": 1, "notes": "Soothes cough"},
            {"symptom_id": "sym_sore_throat", "priority": 1, "notes": "Throat comfort"}
        ]'::jsonb
    ),
    (
        'rem_bland_diet',
        'Bland Diet',
        'cat_digestive',
        'diet',
        'Eat bland foods like toast, rice, bananas, and applesauce.',
        ARRAY['Avoid greasy or spicy foods'],
        '[
            {"symptom_id": "sym_nausea", "priority": 1, "notes": "Easier to tolerate"},
            {"symptom_id": "sym_diarrhea", "priority": 1, "notes": "Gentle on stomach"},
            {"symptom_id": "sym_abdominal_pain", "priority": 2, "notes": "May reduce discomfort"}
        ]'::jsonb
    ),
    (
        'rem_small_frequent_meals',
        'Small Frequent Meals',
        'cat_digestive',
        'diet',
        'Eat smaller meals more often to reduce discomfort.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_heartburn", "priority": 1, "notes": "Reduces reflux"},
            {"symptom_id": "sym_bloating", "priority": 1, "notes": "Less fullness"},
            {"symptom_id": "sym_nausea", "priority": 2, "notes": "Gentler on stomach"}
        ]'::jsonb
    ),
    (
        'rem_oral_rehydration',
        'Oral Rehydration',
        'cat_digestive',
        'hydration',
        'Sip oral rehydration solution after each loose stool.',
        ARRAY['Seek care if unable to keep fluids down'],
        '[
            {"symptom_id": "sym_diarrhea", "priority": 1, "notes": "Replaces fluids"},
            {"symptom_id": "sym_vomiting", "priority": 2, "notes": "Prevents dehydration"},
            {"symptom_id": "sym_excessive_thirst", "priority": 2, "notes": "Hydration support"}
        ]'::jsonb
    ),
    (
        'rem_heat_pack',
        'Warm Heat Pack',
        'cat_musculoskeletal',
        'topical',
        'Apply a warm pack to sore areas for 15-20 minutes.',
        ARRAY['Do not apply to broken skin'],
        '[
            {"symptom_id": "sym_back_pain", "priority": 1, "notes": "Relieves soreness"},
            {"symptom_id": "sym_neck_pain", "priority": 1, "notes": "Relieves stiffness"},
            {"symptom_id": "sym_joint_pain", "priority": 2, "notes": "Reduces joint discomfort"},
            {"symptom_id": "sym_muscle_pain", "priority": 1, "notes": "Relieves muscle pain"},
            {"symptom_id": "sym_menstrual_cramps", "priority": 2, "notes": "Eases cramps"}
        ]'::jsonb
    ),
    (
        'rem_gentle_stretching',
        'Gentle Stretching',
        'cat_musculoskeletal',
        'exercise',
        'Perform gentle stretches within comfort range daily.',
        ARRAY['Stop if pain worsens'],
        '[
            {"symptom_id": "sym_stiffness", "priority": 1, "notes": "Improves range of motion"},
            {"symptom_id": "sym_back_pain", "priority": 2, "notes": "Supports mobility"},
            {"symptom_id": "sym_neck_pain", "priority": 2, "notes": "Relieves tightness"},
            {"symptom_id": "sym_joint_pain", "priority": 2, "notes": "Maintains function"}
        ]'::jsonb
    ),
    (
        'rem_sleep_hygiene',
        'Sleep Hygiene',
        'cat_mental_health',
        'other',
        'Keep a consistent sleep schedule and avoid screens before bed.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_insomnia", "priority": 1, "notes": "Supports sleep"},
            {"symptom_id": "sym_fatigue", "priority": 2, "notes": "Restorative sleep"}
        ]'::jsonb
    ),
    (
        'rem_deep_breathing',
        'Deep Breathing',
        'cat_mental_health',
        'breathing',
        'Practice slow diaphragmatic breathing for 5 minutes.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_anxiety", "priority": 1, "notes": "Calms nervous system"},
            {"symptom_id": "sym_shortness_of_breath", "priority": 2, "notes": "Improves breathing"},
            {"symptom_id": "sym_dizziness", "priority": 2, "notes": "Helps grounding"}
        ]'::jsonb
    ),
    (
        'rem_skin_moisturize',
        'Moisturize Skin',
        'cat_dermatological',
        'topical',
        'Apply fragrance-free moisturizer twice daily.',
        ARRAY['Patch test new products'],
        '[
            {"symptom_id": "sym_dry_skin", "priority": 1, "notes": "Restores moisture"},
            {"symptom_id": "sym_itching", "priority": 2, "notes": "Reduces irritation"},
            {"symptom_id": "sym_rash", "priority": 2, "notes": "Soothes flare"}
        ]'::jsonb
    ),
    (
        'rem_cool_compress',
        'Cool Compress',
        'cat_dermatological',
        'topical',
        'Apply a cool compress to irritated skin for 10 minutes.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_rash", "priority": 1, "notes": "Reduces heat"},
            {"symptom_id": "sym_skin_redness", "priority": 1, "notes": "Calms redness"},
            {"symptom_id": "sym_itching", "priority": 2, "notes": "Soothes itching"}
        ]'::jsonb
    ),
    (
        'rem_avoid_allergens',
        'Avoid Allergens',
        'cat_allergic',
        'other',
        'Limit exposure to known triggers and keep windows closed during high pollen.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_sneezing", "priority": 1, "notes": "Reduces exposure"},
            {"symptom_id": "sym_runny_nose", "priority": 1, "notes": "Limits triggers"},
            {"symptom_id": "sym_itching", "priority": 2, "notes": "Helps prevent flare"}
        ]'::jsonb
    ),
    (
        'rem_limit_caffeine',
        'Limit Caffeine',
        'cat_urological',
        'diet',
        'Reduce caffeine and carbonated drinks that can irritate the bladder.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_frequent_urination", "priority": 1, "notes": "Reduces bladder irritation"}
        ]'::jsonb
    ),
    (
        'rem_pelvic_heat',
        'Pelvic Heat',
        'cat_reproductive',
        'topical',
        'Use a heating pad on the lower abdomen for cramps.',
        ARRAY['Avoid sleeping with a heating pad on'],
        '[
            {"symptom_id": "sym_menstrual_cramps", "priority": 1, "notes": "Relieves cramps"},
            {"symptom_id": "sym_pelvic_pain", "priority": 1, "notes": "Comfort"},
            {"symptom_id": "sym_back_pain", "priority": 2, "notes": "Eases back pain"}
        ]'::jsonb
    ),
    (
        'rem_head_elevation',
        'Head Elevation',
        'cat_digestive',
        'other',
        'Elevate the head of the bed and avoid lying down after meals.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_heartburn", "priority": 1, "notes": "Reduces reflux"}
        ]'::jsonb
    ),
    (
        'rem_regular_meals',
        'Regular Meals',
        'cat_endocrine',
        'diet',
        'Eat balanced meals at regular times to stabilize energy.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_fatigue", "priority": 2, "notes": "Supports energy"},
            {"symptom_id": "sym_excessive_thirst", "priority": 2, "notes": "Supports balance"}
        ]'::jsonb
    ),
    (
        'rem_warm_compress',
        'Warm Ear Compress',
        'cat_ent',
        'topical',
        'Apply a warm compress to the outer ear for comfort.',
        ARRAY['Do not use if skin is irritated'],
        '[
            {"symptom_id": "sym_ear_pain", "priority": 1, "notes": "Comfort"}
        ]'::jsonb
    ),
    (
        'rem_avoid_trigger_foods',
        'Avoid Trigger Foods',
        'cat_digestive',
        'diet',
        'Track foods that worsen symptoms and avoid them.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_bloating", "priority": 1, "notes": "Reduces triggers"},
            {"symptom_id": "sym_diarrhea", "priority": 2, "notes": "Helps control symptoms"},
            {"symptom_id": "sym_abdominal_pain", "priority": 2, "notes": "May reduce discomfort"}
        ]'::jsonb
    ),
    (
        'rem_reduce_stress',
        'Stress Reduction',
        'cat_general',
        'other',
        'Use relaxation techniques and short breaks to reduce stress.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_headache", "priority": 2, "notes": "Tension relief"},
            {"symptom_id": "sym_anxiety", "priority": 1, "notes": "Calming"},
            {"symptom_id": "sym_insomnia", "priority": 2, "notes": "Supports sleep"}
        ]'::jsonb
    ),
    (
        'rem_keep_area_dry',
        'Keep Area Dry',
        'cat_dermatological',
        'other',
        'Keep affected skin clean and dry; change out of damp clothing.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_rash", "priority": 2, "notes": "Prevents worsening"},
            {"symptom_id": "sym_itching", "priority": 2, "notes": "Reduces irritation"}
        ]'::jsonb
    ),
    (
        'rem_bladder_training',
        'Bladder Training',
        'cat_urological',
        'other',
        'Gradually lengthen time between bathroom visits.',
        ARRAY[]::TEXT[],
        '[
            {"symptom_id": "sym_frequent_urination", "priority": 1, "notes": "Improves control"},
            {"symptom_id": "sym_pelvic_pain", "priority": 2, "notes": "Comfort"}
        ]'::jsonb
    ),
    (
        'rem_light_activity',
        'Light Activity',
        'cat_general',
        'exercise',
        'Do light activity and change positions slowly to reduce dizziness.',
        ARRAY['Sit or lie down if symptoms worsen'],
        '[
            {"symptom_id": "sym_dizziness", "priority": 1, "notes": "Improves tolerance"},
            {"symptom_id": "sym_fatigue", "priority": 2, "notes": "Gentle movement"}
        ]'::jsonb
    ),
    (
        'rem_gentle_cleansing',
        'Gentle Cleansing',
        'cat_dermatological',
        'topical',
        'Cleanse skin gently twice daily with mild soap.',
        ARRAY['Avoid harsh scrubs'],
        '[
            {"symptom_id": "sym_acne_lesions", "priority": 1, "notes": "Keeps pores clear"},
            {"symptom_id": "sym_skin_redness", "priority": 2, "notes": "Reduces irritation"}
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
-- 5. RED FLAGS
-- ============================================
INSERT INTO red_flags (id, name, category_id, urgency, message, triggers) VALUES
    (
        'rf_high_fever',
        'High Fever',
        'cat_general',
        'clinician_soon',
        'Fever over 103 F or lasting more than 3 days needs medical review.',
        '[
            {"question_path": "sym_fever.q_severity", "condition": "greater_than", "expected_value": 8},
            {"question_path": "sym_fever.q_duration", "condition": "greater_than", "expected_value": 3}
        ]'::jsonb
    ),
    (
        'rf_breathing_difficulty',
        'Breathing Difficulty',
        'cat_respiratory',
        'emergency',
        'Severe shortness of breath needs emergency care.',
        '[
            {"question_path": "sym_shortness_of_breath.q_severity", "condition": "greater_than", "expected_value": 7}
        ]'::jsonb
    ),
    (
        'rf_severe_chest_symptoms',
        'Severe Chest Symptoms',
        'cat_cardiovascular',
        'emergency',
        'Chest pain or pressure needs emergency evaluation.',
        '[]'::jsonb
    ),
    (
        'rf_severe_abdominal_pain',
        'Severe Abdominal Pain',
        'cat_digestive',
        'urgent',
        'Severe or worsening abdominal pain needs urgent evaluation.',
        '[
            {"question_path": "sym_abdominal_pain.q_severity", "condition": "greater_than", "expected_value": 8}
        ]'::jsonb
    ),
    (
        'rf_persistent_vomiting',
        'Persistent Vomiting',
        'cat_digestive',
        'urgent',
        'Unable to keep fluids down for more than 24 hours needs care.',
        '[
            {"question_path": "sym_vomiting.q_duration", "condition": "greater_than", "expected_value": 1}
        ]'::jsonb
    ),
    (
        'rf_severe_headache',
        'Severe Headache',
        'cat_neurological',
        'urgent',
        'Sudden severe headache or headache with neurologic symptoms needs urgent care.',
        '[
            {"question_path": "sym_headache.q_severity", "condition": "greater_than", "expected_value": 8}
        ]'::jsonb
    ),
    (
        'rf_neurologic_deficit',
        'Neurologic Deficit',
        'cat_neurological',
        'emergency',
        'New weakness, confusion, or loss of sensation needs emergency care.',
        '[]'::jsonb
    ),
    (
        'rf_blood_in_urine',
        'Blood in Urine',
        'cat_urological',
        'urgent',
        'Blood in urine or severe flank pain with fever needs urgent care.',
        '[]'::jsonb
    ),
    (
        'rf_severe_rash',
        'Severe Rash',
        'cat_dermatological',
        'urgent',
        'Widespread rash or swelling needs urgent care.',
        '[
            {"question_path": "sym_rash.q_severity", "condition": "greater_than", "expected_value": 8}
        ]'::jsonb
    ),
    (
        'rf_mental_health_crisis',
        'Mental Health Crisis',
        'cat_mental_health',
        'emergency',
        'Thoughts of self harm or crisis need immediate help.',
        '[]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    urgency = EXCLUDED.urgency,
    message = EXCLUDED.message,
    triggers = EXCLUDED.triggers;

-- ============================================
-- 6. HEALTH ISSUES
-- ============================================
INSERT INTO health_issues (
    id,
    name,
    category_id,
    overview,
    aliases,
    severity_class,
    red_flag_ids,
    baseline_product_ids,
    baseline_remedy_ids,
    status
) VALUES
    (
        'dis_common_cold',
        'Common Cold',
        'cat_respiratory',
        'A viral upper respiratory infection with runny nose, congestion, sore throat, and cough that typically resolves in 7-10 days.',
        ARRAY['cold', 'head cold', 'viral cold'],
        'mild',
        ARRAY['rf_high_fever', 'rf_breathing_difficulty'],
        ARRAY['prod_decongestant', 'prod_cough_suppressant', 'prod_nasal_saline_spray'],
        ARRAY['rem_rest', 'rem_hydration', 'rem_saline_rinse', 'rem_honey_lemon'],
        'published'
    ),
    (
        'dis_influenza',
        'Influenza',
        'cat_respiratory',
        'A contagious viral illness with sudden fever, body aches, fatigue, and cough.',
        ARRAY['flu', 'influenza', 'seasonal flu'],
        'moderate',
        ARRAY['rf_high_fever', 'rf_breathing_difficulty', 'rf_persistent_vomiting'],
        ARRAY['prod_acetaminophen', 'prod_antiemetic'],
        ARRAY['rem_rest', 'rem_hydration', 'rem_oral_rehydration'],
        'published'
    ),
    (
        'dis_acute_bronchitis',
        'Acute Bronchitis',
        'cat_respiratory',
        'Inflammation of the airways causing cough and sometimes wheezing or shortness of breath.',
        ARRAY['bronchitis', 'chest cold'],
        'moderate',
        ARRAY['rf_breathing_difficulty', 'rf_high_fever'],
        ARRAY['prod_cough_suppressant', 'prod_expectorant'],
        ARRAY['rem_steam_inhalation', 'rem_hydration', 'rem_rest'],
        'published'
    ),
    (
        'dis_asthma_flare',
        'Asthma Flare',
        'cat_respiratory',
        'A temporary worsening of asthma symptoms such as wheezing and shortness of breath.',
        ARRAY['asthma attack', 'asthma exacerbation'],
        'moderate',
        ARRAY['rf_breathing_difficulty'],
        ARRAY[]::TEXT[],
        ARRAY['rem_deep_breathing', 'rem_rest'],
        'published'
    ),
    (
        'dis_mild_pneumonia',
        'Mild Pneumonia',
        'cat_respiratory',
        'Infection of the lungs that can cause fever, cough, and breathing difficulty.',
        ARRAY['pneumonia', 'lung infection'],
        'severe',
        ARRAY['rf_breathing_difficulty', 'rf_high_fever'],
        ARRAY['prod_acetaminophen'],
        ARRAY['rem_rest', 'rem_hydration'],
        'published'
    ),
    (
        'dis_acute_sinusitis',
        'Acute Sinusitis',
        'cat_ent',
        'Inflammation or infection of the sinuses causing pressure, congestion, and drainage.',
        ARRAY['sinus infection', 'sinusitis'],
        'moderate',
        ARRAY['rf_high_fever'],
        ARRAY['prod_decongestant', 'prod_nasal_saline_spray'],
        ARRAY['rem_saline_rinse', 'rem_steam_inhalation'],
        'published'
    ),
    (
        'dis_otitis_media',
        'Otitis Media',
        'cat_ent',
        'Middle ear infection with ear pain and possible fever.',
        ARRAY['middle ear infection', 'ear infection'],
        'moderate',
        ARRAY['rf_high_fever'],
        ARRAY['prod_acetaminophen'],
        ARRAY['rem_warm_compress', 'rem_rest'],
        'published'
    ),
    (
        'dis_pharyngitis',
        'Pharyngitis',
        'cat_ent',
        'Inflammation of the throat causing sore throat and discomfort.',
        ARRAY['sore throat', 'throat infection'],
        'mild',
        ARRAY['rf_high_fever'],
        ARRAY['prod_acetaminophen'],
        ARRAY['rem_warm_salt_gargle', 'rem_honey_lemon', 'rem_hydration'],
        'published'
    ),
    (
        'dis_seasonal_allergies',
        'Seasonal Allergies',
        'cat_allergic',
        'Immune response to airborne allergens causing sneezing and nasal symptoms.',
        ARRAY['hay fever', 'allergic rhinitis'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_antihistamine', 'prod_nasal_saline_spray'],
        ARRAY['rem_avoid_allergens', 'rem_saline_rinse'],
        'published'
    ),
    (
        'dis_allergic_skin_reaction',
        'Allergic Skin Reaction',
        'cat_allergic',
        'Skin reaction to an allergen with rash, itching, and redness.',
        ARRAY['allergic rash', 'skin allergy'],
        'mild',
        ARRAY['rf_severe_rash'],
        ARRAY['prod_topical_hydrocortisone', 'prod_antihistamine'],
        ARRAY['rem_cool_compress', 'rem_avoid_allergens', 'rem_skin_moisturize'],
        'published'
    ),
    (
        'dis_gastroenteritis',
        'Gastroenteritis',
        'cat_digestive',
        'Infection or irritation of the stomach and intestines causing nausea, vomiting, and diarrhea.',
        ARRAY['stomach flu', 'viral gastro'],
        'moderate',
        ARRAY['rf_persistent_vomiting', 'rf_severe_abdominal_pain'],
        ARRAY['prod_oral_rehydration_salts', 'prod_antiemetic', 'prod_bismuth'],
        ARRAY['rem_oral_rehydration', 'rem_bland_diet', 'rem_rest'],
        'published'
    ),
    (
        'dis_food_poisoning',
        'Food Poisoning',
        'cat_digestive',
        'Illness from contaminated food leading to nausea, vomiting, and diarrhea.',
        ARRAY['foodborne illness'],
        'moderate',
        ARRAY['rf_persistent_vomiting', 'rf_severe_abdominal_pain'],
        ARRAY['prod_oral_rehydration_salts', 'prod_bismuth'],
        ARRAY['rem_oral_rehydration', 'rem_bland_diet'],
        'published'
    ),
    (
        'dis_gerd',
        'GERD',
        'cat_digestive',
        'Acid reflux causing burning in the chest and upper abdominal discomfort.',
        ARRAY['acid reflux', 'heartburn'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_antacid'],
        ARRAY['rem_head_elevation', 'rem_small_frequent_meals'],
        'published'
    ),
    (
        'dis_ibs_mixed',
        'Irritable Bowel Syndrome',
        'cat_digestive',
        'Chronic bowel pattern changes with abdominal pain, bloating, diarrhea, or constipation.',
        ARRAY['irritable bowel syndrome', 'ibs-m'],
        'moderate',
        ARRAY['rf_severe_abdominal_pain'],
        ARRAY['prod_fiber_supplement', 'prod_antidiarrheal'],
        ARRAY['rem_avoid_trigger_foods', 'rem_bland_diet'],
        'published'
    ),
    (
        'dis_constipation',
        'Constipation',
        'cat_digestive',
        'Infrequent or difficult bowel movements often with abdominal discomfort.',
        ARRAY['slow bowels'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_fiber_supplement'],
        ARRAY['rem_hydration', 'rem_gentle_stretching'],
        'published'
    ),
    (
        'dis_lactose_intolerance',
        'Lactose Intolerance',
        'cat_digestive',
        'Difficulty digesting lactose leading to bloating, diarrhea, and abdominal pain.',
        ARRAY['lactose sensitivity'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_bismuth'],
        ARRAY['rem_avoid_trigger_foods', 'rem_bland_diet'],
        'published'
    ),
    (
        'dis_low_back_strain',
        'Low Back Strain',
        'cat_musculoskeletal',
        'Muscle or ligament strain in the lower back causing pain and stiffness.',
        ARRAY['lumbar strain', 'back strain'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_heat_pack', 'rem_gentle_stretching', 'rem_rest'],
        'published'
    ),
    (
        'dis_neck_strain',
        'Neck Strain',
        'cat_musculoskeletal',
        'Muscle strain in the neck leading to pain, stiffness, and sometimes headache.',
        ARRAY['cervical strain'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_heat_pack', 'rem_gentle_stretching'],
        'published'
    ),
    (
        'dis_muscle_strain',
        'Muscle Strain',
        'cat_musculoskeletal',
        'Overstretched or torn muscle causing localized pain and stiffness.',
        ARRAY['pulled muscle'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_heat_pack', 'rem_rest'],
        'published'
    ),
    (
        'dis_osteoarthritis',
        'Osteoarthritis',
        'cat_musculoskeletal',
        'Degenerative joint disease causing joint pain and stiffness.',
        ARRAY['degenerative joint disease'],
        'moderate',
        ARRAY[]::TEXT[],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_heat_pack', 'rem_gentle_stretching'],
        'published'
    ),
    (
        'dis_tendonitis',
        'Tendonitis',
        'cat_musculoskeletal',
        'Inflammation of a tendon causing pain and stiffness near a joint.',
        ARRAY['tendinitis', 'tendon inflammation'],
        'moderate',
        ARRAY[]::TEXT[],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_rest', 'rem_heat_pack'],
        'published'
    ),
    (
        'dis_tension_headache',
        'Tension Headache',
        'cat_neurological',
        'Common headache type with pressure or tightness around the head.',
        ARRAY['stress headache'],
        'mild',
        ARRAY['rf_severe_headache'],
        ARRAY['prod_acetaminophen'],
        ARRAY['rem_reduce_stress', 'rem_hydration', 'rem_rest'],
        'published'
    ),
    (
        'dis_migraine',
        'Migraine',
        'cat_neurological',
        'Recurrent headache often with nausea or dizziness.',
        ARRAY['migraine headache'],
        'moderate',
        ARRAY['rf_severe_headache', 'rf_neurologic_deficit'],
        ARRAY['prod_ibuprofen', 'prod_antiemetic'],
        ARRAY['rem_rest', 'rem_hydration', 'rem_reduce_stress'],
        'published'
    ),
    (
        'dis_benign_vertigo',
        'Benign Vertigo',
        'cat_neurological',
        'Brief episodes of dizziness or spinning sensation.',
        ARRAY['positional vertigo', 'bppv'],
        'mild',
        ARRAY['rf_neurologic_deficit'],
        ARRAY['prod_antiemetic'],
        ARRAY['rem_hydration', 'rem_rest', 'rem_light_activity'],
        'published'
    ),
    (
        'dis_peripheral_neuropathy',
        'Peripheral Neuropathy',
        'cat_neurological',
        'Nerve irritation causing numbness or tingling in affected areas.',
        ARRAY['nerve pain', 'neuropathy'],
        'moderate',
        ARRAY['rf_neurologic_deficit'],
        ARRAY[]::TEXT[],
        ARRAY['rem_gentle_stretching'],
        'published'
    ),
    (
        'dis_sciatica',
        'Sciatica',
        'cat_neurological',
        'Pain from irritation of the sciatic nerve with back pain and tingling.',
        ARRAY['sciatic pain'],
        'moderate',
        ARRAY['rf_neurologic_deficit'],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_heat_pack', 'rem_gentle_stretching', 'rem_rest'],
        'published'
    ),
    (
        'dis_contact_dermatitis',
        'Contact Dermatitis',
        'cat_dermatological',
        'Skin inflammation from contact with an irritant or allergen.',
        ARRAY['irritant dermatitis', 'skin reaction'],
        'mild',
        ARRAY['rf_severe_rash'],
        ARRAY['prod_topical_hydrocortisone'],
        ARRAY['rem_cool_compress', 'rem_avoid_allergens'],
        'published'
    ),
    (
        'dis_eczema',
        'Eczema',
        'cat_dermatological',
        'Chronic itchy, dry skin condition with flare ups of rash.',
        ARRAY['atopic dermatitis'],
        'mild',
        ARRAY['rf_severe_rash'],
        ARRAY['prod_topical_hydrocortisone'],
        ARRAY['rem_skin_moisturize', 'rem_avoid_allergens'],
        'published'
    ),
    (
        'dis_acne',
        'Acne',
        'cat_dermatological',
        'Clogged pores and inflammation leading to acne lesions.',
        ARRAY['acne vulgaris'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_benzoyl_peroxide'],
        ARRAY['rem_gentle_cleansing'],
        'published'
    ),
    (
        'dis_tinea',
        'Tinea',
        'cat_dermatological',
        'Fungal skin infection causing itchy rash.',
        ARRAY['ringworm', 'fungal rash'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_antifungal_cream'],
        ARRAY['rem_keep_area_dry'],
        'published'
    ),
    (
        'dis_uti',
        'Uncomplicated UTI',
        'cat_urological',
        'Infection of the urinary tract causing painful and frequent urination.',
        ARRAY['urinary tract infection', 'bladder infection'],
        'moderate',
        ARRAY['rf_blood_in_urine', 'rf_high_fever'],
        ARRAY['prod_urinary_analgesic'],
        ARRAY['rem_hydration', 'rem_limit_caffeine'],
        'published'
    ),
    (
        'dis_kidney_stone',
        'Kidney Stone',
        'cat_urological',
        'Mineral buildup in the urinary tract causing flank pain and nausea.',
        ARRAY['renal colic'],
        'severe',
        ARRAY['rf_blood_in_urine', 'rf_severe_abdominal_pain'],
        ARRAY['prod_ibuprofen'],
        ARRAY['rem_hydration', 'rem_rest'],
        'published'
    ),
    (
        'dis_overactive_bladder',
        'Overactive Bladder',
        'cat_urological',
        'Frequent urination due to bladder sensitivity or urgency.',
        ARRAY['urinary urgency'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY[]::TEXT[],
        ARRAY['rem_bladder_training', 'rem_limit_caffeine'],
        'published'
    ),
    (
        'dis_generalized_anxiety',
        'Generalized Anxiety',
        'cat_mental_health',
        'Excessive worry that can cause restlessness and sleep disturbance.',
        ARRAY['gad', 'chronic anxiety'],
        'moderate',
        ARRAY['rf_mental_health_crisis'],
        ARRAY[]::TEXT[],
        ARRAY['rem_deep_breathing', 'rem_reduce_stress', 'rem_sleep_hygiene'],
        'published'
    ),
    (
        'dis_primary_insomnia',
        'Primary Insomnia',
        'cat_mental_health',
        'Difficulty falling or staying asleep leading to fatigue.',
        ARRAY['sleep onset insomnia', 'insomnia disorder'],
        'mild',
        ARRAY[]::TEXT[],
        ARRAY['prod_sleep_aid_melatonin'],
        ARRAY['rem_sleep_hygiene', 'rem_reduce_stress'],
        'published'
    ),
    (
        'dis_type2_diabetes_symptoms',
        'Type 2 Diabetes Symptoms',
        'cat_endocrine',
        'Symptoms of high blood sugar such as thirst, frequent urination, and fatigue.',
        ARRAY['type 2 diabetes', 'high blood sugar'],
        'moderate',
        ARRAY[]::TEXT[],
        ARRAY[]::TEXT[],
        ARRAY['rem_regular_meals', 'rem_hydration'],
        'published'
    ),
    (
        'dis_dehydration',
        'Dehydration',
        'cat_endocrine',
        'Fluid deficit leading to thirst, dizziness, and fatigue.',
        ARRAY['low fluids', 'fluid depletion'],
        'mild',
        ARRAY['rf_persistent_vomiting'],
        ARRAY['prod_oral_rehydration_salts'],
        ARRAY['rem_hydration', 'rem_oral_rehydration'],
        'published'
    ),
    (
        'dis_dysmenorrhea',
        'Dysmenorrhea',
        'cat_reproductive',
        'Painful menstrual cramps with pelvic discomfort.',
        ARRAY['menstrual cramps', 'period pain'],
        'mild',
        ARRAY['rf_severe_abdominal_pain'],
        ARRAY['prod_ibuprofen', 'prod_acetaminophen'],
        ARRAY['rem_pelvic_heat', 'rem_rest'],
        'published'
    ),
    (
        'dis_orthostatic_hypotension',
        'Orthostatic Hypotension',
        'cat_cardiovascular',
        'Drop in blood pressure when standing causing dizziness and fatigue.',
        ARRAY['postural hypotension'],
        'moderate',
        ARRAY['rf_severe_chest_symptoms'],
        ARRAY[]::TEXT[],
        ARRAY['rem_hydration', 'rem_light_activity', 'rem_regular_meals'],
        'published'
    ),
    (
        'dis_viral_syndrome',
        'Viral Syndrome',
        'cat_general',
        'General viral illness with fever, fatigue, and body aches.',
        ARRAY['viral illness', 'flu like illness'],
        'moderate',
        ARRAY['rf_high_fever'],
        ARRAY['prod_acetaminophen'],
        ARRAY['rem_rest', 'rem_hydration'],
        'published'
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    overview = EXCLUDED.overview,
    aliases = EXCLUDED.aliases,
    severity_class = EXCLUDED.severity_class,
    red_flag_ids = EXCLUDED.red_flag_ids,
    baseline_product_ids = EXCLUDED.baseline_product_ids,
    baseline_remedy_ids = EXCLUDED.baseline_remedy_ids,
    status = EXCLUDED.status;

-- ============================================
-- 7. DISEASE-SYMPTOM LINKS
-- ============================================
INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_hallmark, typical) VALUES
    ('dis_common_cold', 'sym_runny_nose', 0.90, true, 'common'),
    ('dis_common_cold', 'sym_nasal_congestion', 0.85, true, 'common'),
    ('dis_common_cold', 'sym_sneezing', 0.70, false, 'common'),
    ('dis_common_cold', 'sym_sore_throat', 0.60, false, 'common'),
    ('dis_common_cold', 'sym_cough', 0.60, false, 'common'),
    ('dis_common_cold', 'sym_fatigue', 0.40, false, 'less_common'),
    ('dis_influenza', 'sym_fever', 0.95, true, 'common'),
    ('dis_influenza', 'sym_muscle_pain', 0.90, true, 'common'),
    ('dis_influenza', 'sym_fatigue', 0.85, true, 'common'),
    ('dis_influenza', 'sym_headache', 0.70, false, 'common'),
    ('dis_influenza', 'sym_cough', 0.60, false, 'common'),
    ('dis_influenza', 'sym_nausea', 0.40, false, 'less_common'),
    ('dis_acute_bronchitis', 'sym_cough', 0.90, true, 'common'),
    ('dis_acute_bronchitis', 'sym_wheezing', 0.60, false, 'common'),
    ('dis_acute_bronchitis', 'sym_shortness_of_breath', 0.50, false, 'common'),
    ('dis_acute_bronchitis', 'sym_fever', 0.40, false, 'less_common'),
    ('dis_acute_bronchitis', 'sym_fatigue', 0.40, false, 'less_common'),
    ('dis_asthma_flare', 'sym_wheezing', 0.90, true, 'common'),
    ('dis_asthma_flare', 'sym_shortness_of_breath', 0.85, true, 'common'),
    ('dis_asthma_flare', 'sym_cough', 0.60, false, 'common'),
    ('dis_asthma_flare', 'sym_fatigue', 0.30, false, 'less_common'),
    ('dis_mild_pneumonia', 'sym_fever', 0.90, true, 'common'),
    ('dis_mild_pneumonia', 'sym_cough', 0.80, true, 'common'),
    ('dis_mild_pneumonia', 'sym_shortness_of_breath', 0.70, false, 'common'),
    ('dis_mild_pneumonia', 'sym_fatigue', 0.60, false, 'common'),
    ('dis_acute_sinusitis', 'sym_sinus_pressure', 0.90, true, 'common'),
    ('dis_acute_sinusitis', 'sym_nasal_congestion', 0.80, false, 'common'),
    ('dis_acute_sinusitis', 'sym_runny_nose', 0.60, false, 'common'),
    ('dis_acute_sinusitis', 'sym_headache', 0.50, false, 'less_common'),
    ('dis_acute_sinusitis', 'sym_fever', 0.40, false, 'less_common'),
    ('dis_otitis_media', 'sym_ear_pain', 0.90, true, 'common'),
    ('dis_otitis_media', 'sym_fever', 0.50, false, 'common'),
    ('dis_otitis_media', 'sym_sore_throat', 0.40, false, 'less_common'),
    ('dis_pharyngitis', 'sym_sore_throat', 0.90, true, 'common'),
    ('dis_pharyngitis', 'sym_fever', 0.50, false, 'common'),
    ('dis_pharyngitis', 'sym_headache', 0.40, false, 'less_common'),
    ('dis_pharyngitis', 'sym_fatigue', 0.40, false, 'less_common'),
    ('dis_pharyngitis', 'sym_cough', 0.30, false, 'less_common'),
    ('dis_seasonal_allergies', 'sym_sneezing', 0.90, true, 'common'),
    ('dis_seasonal_allergies', 'sym_runny_nose', 0.80, false, 'common'),
    ('dis_seasonal_allergies', 'sym_nasal_congestion', 0.70, false, 'common'),
    ('dis_seasonal_allergies', 'sym_itching', 0.40, false, 'less_common'),
    ('dis_allergic_skin_reaction', 'sym_rash', 0.90, true, 'common'),
    ('dis_allergic_skin_reaction', 'sym_itching', 0.80, false, 'common'),
    ('dis_allergic_skin_reaction', 'sym_skin_redness', 0.70, false, 'common'),
    ('dis_gastroenteritis', 'sym_nausea', 0.80, true, 'common'),
    ('dis_gastroenteritis', 'sym_vomiting', 0.80, false, 'common'),
    ('dis_gastroenteritis', 'sym_diarrhea', 0.70, false, 'common'),
    ('dis_gastroenteritis', 'sym_abdominal_pain', 0.60, false, 'common'),
    ('dis_gastroenteritis', 'sym_fever', 0.40, false, 'less_common'),
    ('dis_food_poisoning', 'sym_nausea', 0.85, true, 'common'),
    ('dis_food_poisoning', 'sym_vomiting', 0.80, false, 'common'),
    ('dis_food_poisoning', 'sym_diarrhea', 0.80, false, 'common'),
    ('dis_food_poisoning', 'sym_abdominal_pain', 0.60, false, 'common'),
    ('dis_food_poisoning', 'sym_fever', 0.40, false, 'less_common'),
    ('dis_gerd', 'sym_heartburn', 0.90, true, 'common'),
    ('dis_gerd', 'sym_abdominal_pain', 0.50, false, 'common'),
    ('dis_gerd', 'sym_nausea', 0.40, false, 'less_common'),
    ('dis_gerd', 'sym_bloating', 0.40, false, 'less_common'),
    ('dis_ibs_mixed', 'sym_abdominal_pain', 0.70, true, 'common'),
    ('dis_ibs_mixed', 'sym_bloating', 0.60, false, 'common'),
    ('dis_ibs_mixed', 'sym_diarrhea', 0.50, false, 'common'),
    ('dis_ibs_mixed', 'sym_constipation', 0.50, false, 'common'),
    ('dis_constipation', 'sym_constipation', 0.90, true, 'common'),
    ('dis_constipation', 'sym_abdominal_pain', 0.50, false, 'common'),
    ('dis_constipation', 'sym_bloating', 0.50, false, 'common'),
    ('dis_lactose_intolerance', 'sym_bloating', 0.70, true, 'common'),
    ('dis_lactose_intolerance', 'sym_diarrhea', 0.60, false, 'common'),
    ('dis_lactose_intolerance', 'sym_abdominal_pain', 0.50, false, 'common'),
    ('dis_lactose_intolerance', 'sym_nausea', 0.30, false, 'less_common'),
    ('dis_low_back_strain', 'sym_back_pain', 0.90, true, 'common'),
    ('dis_low_back_strain', 'sym_stiffness', 0.60, false, 'common'),
    ('dis_low_back_strain', 'sym_muscle_pain', 0.60, false, 'common'),
    ('dis_neck_strain', 'sym_neck_pain', 0.90, true, 'common'),
    ('dis_neck_strain', 'sym_stiffness', 0.60, false, 'common'),
    ('dis_neck_strain', 'sym_headache', 0.40, false, 'less_common'),
    ('dis_muscle_strain', 'sym_muscle_pain', 0.90, true, 'common'),
    ('dis_muscle_strain', 'sym_stiffness', 0.50, false, 'common'),
    ('dis_muscle_strain', 'sym_fatigue', 0.30, false, 'less_common'),
    ('dis_osteoarthritis', 'sym_joint_pain', 0.90, true, 'common'),
    ('dis_osteoarthritis', 'sym_stiffness', 0.80, false, 'common'),
    ('dis_osteoarthritis', 'sym_back_pain', 0.40, false, 'less_common'),
    ('dis_tendonitis', 'sym_joint_pain', 0.70, false, 'common'),
    ('dis_tendonitis', 'sym_stiffness', 0.60, false, 'common'),
    ('dis_tendonitis', 'sym_muscle_pain', 0.50, false, 'less_common'),
    ('dis_tension_headache', 'sym_headache', 0.90, true, 'common'),
    ('dis_tension_headache', 'sym_neck_pain', 0.50, false, 'common'),
    ('dis_tension_headache', 'sym_fatigue', 0.40, false, 'less_common'),
    ('dis_migraine', 'sym_headache', 0.90, true, 'common'),
    ('dis_migraine', 'sym_nausea', 0.60, false, 'common'),
    ('dis_migraine', 'sym_dizziness', 0.50, false, 'less_common'),
    ('dis_migraine', 'sym_vomiting', 0.30, false, 'less_common'),
    ('dis_benign_vertigo', 'sym_dizziness', 0.90, true, 'common'),
    ('dis_benign_vertigo', 'sym_nausea', 0.60, false, 'common'),
    ('dis_benign_vertigo', 'sym_vomiting', 0.30, false, 'less_common'),
    ('dis_peripheral_neuropathy', 'sym_numbness', 0.90, true, 'common'),
    ('dis_peripheral_neuropathy', 'sym_tingling', 0.80, false, 'common'),
    ('dis_sciatica', 'sym_back_pain', 0.80, true, 'common'),
    ('dis_sciatica', 'sym_numbness', 0.60, false, 'common'),
    ('dis_sciatica', 'sym_tingling', 0.60, false, 'common'),
    ('dis_contact_dermatitis', 'sym_rash', 0.90, true, 'common'),
    ('dis_contact_dermatitis', 'sym_itching', 0.80, false, 'common'),
    ('dis_contact_dermatitis', 'sym_skin_redness', 0.70, false, 'common'),
    ('dis_eczema', 'sym_dry_skin', 0.80, true, 'common'),
    ('dis_eczema', 'sym_itching', 0.70, false, 'common'),
    ('dis_eczema', 'sym_rash', 0.60, false, 'common'),
    ('dis_eczema', 'sym_skin_redness', 0.50, false, 'less_common'),
    ('dis_acne', 'sym_acne_lesions', 0.90, true, 'common'),
    ('dis_acne', 'sym_skin_redness', 0.50, false, 'less_common'),
    ('dis_tinea', 'sym_rash', 0.80, true, 'common'),
    ('dis_tinea', 'sym_itching', 0.70, false, 'common'),
    ('dis_tinea', 'sym_skin_redness', 0.60, false, 'common'),
    ('dis_uti', 'sym_painful_urination', 0.90, true, 'common'),
    ('dis_uti', 'sym_frequent_urination', 0.80, false, 'common'),
    ('dis_uti', 'sym_pelvic_pain', 0.60, false, 'common'),
    ('dis_kidney_stone', 'sym_flank_pain', 0.90, true, 'common'),
    ('dis_kidney_stone', 'sym_painful_urination', 0.60, false, 'common'),
    ('dis_kidney_stone', 'sym_nausea', 0.50, false, 'less_common'),
    ('dis_kidney_stone', 'sym_vomiting', 0.30, false, 'less_common'),
    ('dis_overactive_bladder', 'sym_frequent_urination', 0.90, true, 'common'),
    ('dis_overactive_bladder', 'sym_pelvic_pain', 0.30, false, 'less_common'),
    ('dis_generalized_anxiety', 'sym_anxiety', 0.90, true, 'common'),
    ('dis_generalized_anxiety', 'sym_insomnia', 0.60, false, 'common'),
    ('dis_generalized_anxiety', 'sym_dizziness', 0.30, false, 'less_common'),
    ('dis_primary_insomnia', 'sym_insomnia', 0.90, true, 'common'),
    ('dis_primary_insomnia', 'sym_fatigue', 0.60, false, 'common'),
    ('dis_primary_insomnia', 'sym_anxiety', 0.30, false, 'less_common'),
    ('dis_type2_diabetes_symptoms', 'sym_excessive_thirst', 0.90, true, 'common'),
    ('dis_type2_diabetes_symptoms', 'sym_frequent_urination', 0.80, false, 'common'),
    ('dis_type2_diabetes_symptoms', 'sym_fatigue', 0.60, false, 'common'),
    ('dis_dehydration', 'sym_excessive_thirst', 0.90, true, 'common'),
    ('dis_dehydration', 'sym_dizziness', 0.60, false, 'common'),
    ('dis_dehydration', 'sym_fatigue', 0.60, false, 'common'),
    ('dis_dysmenorrhea', 'sym_menstrual_cramps', 0.90, true, 'common'),
    ('dis_dysmenorrhea', 'sym_pelvic_pain', 0.70, false, 'common'),
    ('dis_dysmenorrhea', 'sym_back_pain', 0.50, false, 'less_common'),
    ('dis_orthostatic_hypotension', 'sym_dizziness', 0.90, true, 'common'),
    ('dis_orthostatic_hypotension', 'sym_fatigue', 0.50, false, 'common'),
    ('dis_orthostatic_hypotension', 'sym_shortness_of_breath', 0.40, false, 'less_common'),
    ('dis_viral_syndrome', 'sym_fever', 0.80, true, 'common'),
    ('dis_viral_syndrome', 'sym_fatigue', 0.70, false, 'common'),
    ('dis_viral_syndrome', 'sym_headache', 0.50, false, 'less_common'),
    ('dis_viral_syndrome', 'sym_muscle_pain', 0.50, false, 'less_common')
ON CONFLICT (disease_id, symptom_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    is_hallmark = EXCLUDED.is_hallmark,
    typical = EXCLUDED.typical;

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
