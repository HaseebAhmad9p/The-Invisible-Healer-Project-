-- ============================================
-- Migration 011: Seed Follow-up Documentation Data
-- Adds health issues, symptoms, products, remedies, foods, links, and docs
-- ============================================

BEGIN;



-- --------------------------------------------
-- Core categories (health)
-- --------------------------------------------
INSERT INTO categories (id, name, description, status) VALUES
    ('cat_respiratory', 'Respiratory', 'Conditions affecting the respiratory system', 'active'),
    ('cat_pain', 'Pain & Inflammation', 'Pain-related conditions and inflammation', 'active'),
    ('cat_digestive', 'Digestive', 'Digestive system conditions', 'active'),
    ('cat_general', 'General', 'General health conditions', 'active')
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description;

-- --------------------------------------------
-- Food categories (subset used by this seed)
-- --------------------------------------------
INSERT INTO food_categories (id, name, description, icon, display_order, status, version) VALUES
    ('fcat_fruits', 'Fruits', 'Fresh and dried fruits rich in vitamins and antioxidants', 'apple', 1, 'active', 1),
    ('fcat_vegetables', 'Vegetables', 'Leafy greens, root vegetables, and other plant-based foods', 'carrot', 2, 'active', 1),
    ('fcat_grains', 'Grains & Cereals', 'Whole grains, cereals, and bread products', 'wheat', 3, 'active', 1),
    ('fcat_beverages', 'Beverages', 'Teas, juices, and health drinks', 'cup', 8, 'active', 1),
    ('fcat_spices', 'Herbs & Spices', 'Culinary and medicinal herbs and spices', 'herb', 7, 'active', 1)
ON CONFLICT (id) DO NOTHING;

-- --------------------------------------------
-- Symptoms (with documentation)
-- --------------------------------------------
INSERT INTO symptoms (id, name, overview, category_id, patient_phrases, synonyms, questions, linked_products, linked_remedies, content_text) VALUES
    (
        'sym_sneezing',
        'Sneezing',
        'Forceful expulsion of air through the nose and mouth, often triggered by allergens or irritants.',
        'cat_respiratory',
        ARRAY['sneezing fits', 'can not stop sneezing', 'sneezing a lot'],
        ARRAY['sternutation'],
        '[]'::jsonb,
        '[{"product_id":"prod_cetirizine_10mg","priority":1,"notes":"histamine response"}]'::jsonb,
        '[{"remedy_id":"rem_nasal_rinse","priority":2,"notes":"reduces irritants"}]'::jsonb,
        $$Sneezing is a protective reflex that clears irritants from the nasal passages. In seasonal allergies, sneezing is often repetitive and associated with itchy eyes and clear nasal discharge. If sneezing is accompanied by fever or thick discolored mucus, consider infection rather than allergy.$$
    ),
    (
        'sym_itchy_eyes',
        'Itchy Eyes',
        'Irritated or itching sensation of the eyes, commonly linked to allergies.',
        'cat_respiratory',
        ARRAY['itchy eyes', 'eyes are itchy', 'rub my eyes a lot'],
        ARRAY['ocular itching'],
        '[]'::jsonb,
        '[{"product_id":"prod_cetirizine_10mg","priority":1,"notes":"allergic irritation"}]'::jsonb,
        '[]'::jsonb,
        $$Itchy eyes often occur with allergic rhinitis due to histamine release. Symptoms may include watery eyes and redness. Avoid rubbing, which can worsen irritation and introduce bacteria.$$
    ),
    (
        'sym_congestion',
        'Nasal Congestion',
        'Blocked or stuffy nose due to swollen nasal tissues.',
        'cat_respiratory',
        ARRAY['stuffy nose', 'blocked nose', 'congested'],
        ARRAY['nasal obstruction', 'stuffiness'],
        '[]'::jsonb,
        '[{"product_id":"prod_saline_spray","priority":1,"notes":"moisturizes and clears nasal passages"},{"product_id":"prod_cetirizine_10mg","priority":2,"notes":"allergic congestion"}]'::jsonb,
        '[{"remedy_id":"rem_nasal_rinse","priority":1,"notes":"clears nasal passages"},{"remedy_id":"rem_steam_inhalation","priority":1,"notes":"loosens mucus"}]'::jsonb,
        $$Nasal congestion can result from allergies, viral infections, or irritants. Allergy-related congestion is often persistent with clear discharge. Saline rinses and humidity can help reduce swelling and improve airflow.$$
    ),
    (
        'sym_head_tightness',
        'Head Tightness',
        'A pressure-like sensation around the head, often described as a tight band.',
        'cat_pain',
        ARRAY['tight head', 'pressure around my head', 'band-like headache'],
        ARRAY['head pressure'],
        '[]'::jsonb,
        '[{"product_id":"prod_acetaminophen_500","priority":1,"notes":"tension headache discomfort"}]'::jsonb,
        '[{"remedy_id":"rem_neck_stretch","priority":2,"notes":"tension relief"}]'::jsonb,
        $$Head tightness is typical of tension-type headaches and is often associated with stress and muscle tension. It is usually mild to moderate and not pulsating. Hydration, posture correction, and relaxation can help.$$
    ),
    (
        'sym_neck_stiffness',
        'Neck Stiffness',
        'Reduced range of motion or tightness in the neck muscles.',
        'cat_pain',
        ARRAY['stiff neck', 'tight neck', 'neck feels locked'],
        ARRAY['neck tightness'],
        '[]'::jsonb,
        '[]'::jsonb,
        '[{"remedy_id":"rem_neck_stretch","priority":1,"notes":"reduces muscle tightness"}]'::jsonb,
        $$Neck stiffness can be muscular from posture or stress. In tension headaches, neck stiffness often accompanies head pressure. If stiffness is severe with fever or confusion, seek urgent care.$$
    ),
    (
        'sym_heartburn',
        'Heartburn',
        'Burning sensation behind the breastbone caused by stomach acid reflux.',
        'cat_digestive',
        ARRAY['burning chest', 'acid reflux', 'burning after meals'],
        ARRAY['pyrosis'],
        '[]'::jsonb,
        '[{"product_id":"prod_calcium_carbonate_antacid","priority":1,"notes":"acid neutralization"}]'::jsonb,
        '[{"remedy_id":"rem_meal_timing","priority":1,"notes":"reduces reflux"},{"remedy_id":"rem_elevate_head","priority":2,"notes":"limits nighttime reflux"}]'::jsonb,
        $$Heartburn occurs when stomach acid flows into the esophagus. Triggers include large meals, spicy foods, caffeine, and lying down after eating. Lifestyle changes and antacids often relieve mild symptoms.$$
    ),
    (
        'sym_regurgitation',
        'Regurgitation',
        'Sensation of acid or food backing up into the throat or mouth.',
        'cat_digestive',
        ARRAY['acid coming up', 'sour taste', 'food coming back up'],
        ARRAY['reflux'],
        '[]'::jsonb,
        '[{"product_id":"prod_calcium_carbonate_antacid","priority":2,"notes":"reduces acid exposure"}]'::jsonb,
        '[{"remedy_id":"rem_meal_timing","priority":1,"notes":"limits acid backflow"}]'::jsonb,
        $$Regurgitation is a key symptom of GERD and often accompanies heartburn. It can worsen when bending over or lying down. Avoid late meals and elevate the head of the bed to reduce symptoms.$$
    ),
    (
        'sym_nausea',
        'Nausea',
        'Unpleasant sensation of needing to vomit.',
        'cat_digestive',
        ARRAY['feel sick', 'queasy', 'nauseous'],
        ARRAY['queasiness'],
        '[]'::jsonb,
        '[]'::jsonb,
        '[]'::jsonb,
        $$Nausea can be triggered by reflux, stress, or infections. Small, frequent meals and ginger-based drinks can help. Persistent nausea with dehydration should be evaluated.$$
    ),
    (
        'sym_restlessness',
        'Restlessness',
        'Difficulty relaxing or staying still, often linked to stress.',
        'cat_general',
        ARRAY['can not relax', 'restless', 'on edge'],
        ARRAY['agitation'],
        '[]'::jsonb,
        '[{"product_id":"prod_magnesium_glycinate","priority":2,"notes":"supports relaxation"}]'::jsonb,
        '[{"remedy_id":"rem_box_breathing","priority":1,"notes":"calms nervous system"},{"remedy_id":"rem_grounding_54321","priority":2,"notes":"grounding"}]'::jsonb,
        $$Restlessness is common during acute stress responses. Breathing exercises and reducing stimulants may help. If restlessness is severe or persistent, consider professional support.$$
    ),
    (
        'sym_sleep_difficulty',
        'Sleep Difficulty',
        'Trouble falling asleep, staying asleep, or waking too early.',
        'cat_general',
        ARRAY['cannot sleep', 'insomnia', 'hard to fall asleep'],
        ARRAY['sleep problems'],
        '[]'::jsonb,
        '[{"product_id":"prod_magnesium_glycinate","priority":2,"notes":"sleep support"}]'::jsonb,
        '[]'::jsonb,
        $$Sleep difficulty can follow stress, irregular schedules, or stimulant use. Consistent sleep routines and reducing caffeine in the afternoon can improve sleep quality.$$
    ),
    (
        'sym_racing_thoughts',
        'Racing Thoughts',
        'Rapid, repetitive thoughts that make it hard to focus or relax.',
        'cat_general',
        ARRAY['mind racing', 'thoughts will not stop', 'overthinking'],
        ARRAY['rumination'],
        '[]'::jsonb,
        '[]'::jsonb,
        '[{"remedy_id":"rem_grounding_54321","priority":1,"notes":"interrupts rumination"},{"remedy_id":"rem_box_breathing","priority":2,"notes":"focus reset"}]'::jsonb,
        $$Racing thoughts are often triggered by stress or anxiety. Grounding techniques can help interrupt the loop. If racing thoughts are persistent and impair daily life, seek professional care.$$
    ),
    (
        'sym_muscle_tension',
        'Muscle Tension',
        'Tight or achy muscles often related to stress or overuse.',
        'cat_general',
        ARRAY['tight shoulders', 'muscle tightness', 'stiff muscles'],
        ARRAY['muscle tightness'],
        '[]'::jsonb,
        '[{"product_id":"prod_acetaminophen_500","priority":2,"notes":"general discomfort"}]'::jsonb,
        '[{"remedy_id":"rem_heat_pack","priority":1,"notes":"relaxes muscles"}]'::jsonb,
        $$Muscle tension commonly affects the neck, shoulders, and jaw. Gentle stretching and heat can reduce discomfort. Persistent or severe pain may require evaluation.$$
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    overview = EXCLUDED.overview,
    category_id = EXCLUDED.category_id,
    patient_phrases = EXCLUDED.patient_phrases,
    synonyms = EXCLUDED.synonyms,
    questions = EXCLUDED.questions,
    linked_products = EXCLUDED.linked_products,
    linked_remedies = EXCLUDED.linked_remedies,
    content_text = EXCLUDED.content_text;

-- --------------------------------------------
-- Products (with documentation)
-- --------------------------------------------
INSERT INTO products (
    id, name, category_id, brand, formulation, warnings, recommended_dosage,
    duration_of_use, directions, content_text
) VALUES
    (
        'prod_cetirizine_10mg',
        'Cetirizine 10 mg',
        'cat_respiratory',
        'Generic',
        '[{"ingredient":"Cetirizine HCl","amount":"10 mg"}]'::jsonb,
        ARRAY['May cause drowsiness in some people', 'Avoid alcohol', 'Use caution with other sedating medications'],
        '10 mg once daily',
        'As needed during allergy season',
        'Take with water, with or without food',
        $$Cetirizine is a second-generation antihistamine used to relieve allergy symptoms such as sneezing, itching, and runny nose. It works by blocking histamine, a chemical released during allergic reactions. Most people tolerate it well, though mild drowsiness can occur.$$
    ),
    (
        'prod_saline_spray',
        'Isotonic Saline Nasal Spray',
        'cat_respiratory',
        'Generic',
        '[{"ingredient":"Sodium Chloride","amount":"0.65%"}]'::jsonb,
        ARRAY['Use a clean nozzle to prevent contamination'],
        '2 to 3 sprays per nostril, 2 to 4 times daily',
        'As needed',
        'Spray gently into each nostril while breathing normally',
        $$Saline spray helps moisturize nasal passages and loosen mucus. It does not contain medication and is safe for frequent use. It can improve comfort during congestion and reduce irritation from dry air.$$
    ),
    (
        'prod_acetaminophen_500',
        'Acetaminophen 500 mg',
        'cat_pain',
        'Generic',
        '[{"ingredient":"Acetaminophen","amount":"500 mg"}]'::jsonb,
        ARRAY['Do not exceed maximum daily dose', 'Avoid alcohol', 'Use caution with liver conditions'],
        '500 to 1000 mg every 6 hours as needed; max 3000 mg per day',
        'Short-term as needed',
        'Take with water; can be taken with food',
        $$Acetaminophen is commonly used for mild to moderate pain. It reduces discomfort without anti-inflammatory effects. Follow label directions carefully to avoid liver toxicity.$$
    ),
    (
        'prod_calcium_carbonate_antacid',
        'Calcium Carbonate Antacid',
        'cat_digestive',
        'Generic',
        '[{"ingredient":"Calcium Carbonate","amount":"500 mg"}]'::jsonb,
        ARRAY['May cause constipation', 'Do not exceed recommended dose', 'Separate from certain medications by 2 hours'],
        '1 to 2 tablets as needed after meals',
        'Short-term as needed',
        'Chew tablets thoroughly before swallowing',
        $$Calcium carbonate neutralizes stomach acid and provides quick relief for heartburn. It is best for intermittent symptoms. If heartburn is frequent or persistent, consider evaluation.$$
    ),
    (
        'prod_magnesium_glycinate',
        'Magnesium Glycinate',
        'cat_general',
        'Generic',
        '[{"ingredient":"Magnesium Glycinate","amount":"200 mg"}]'::jsonb,
        ARRAY['May cause loose stools at higher doses', 'Check with clinician if kidney disease is present'],
        '200 mg once daily',
        'Use daily for 2 to 4 weeks',
        'Take with food to reduce stomach upset',
        $$Magnesium glycinate is a gentle form of magnesium often used for relaxation and sleep support. It may help reduce muscle tension and promote calm. Effects vary by individual.$$
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    brand = EXCLUDED.brand,
    formulation = EXCLUDED.formulation,
    warnings = EXCLUDED.warnings,
    recommended_dosage = EXCLUDED.recommended_dosage,
    duration_of_use = EXCLUDED.duration_of_use,
    directions = EXCLUDED.directions,
    content_text = EXCLUDED.content_text;

-- --------------------------------------------
-- Remedies (with documentation)
-- --------------------------------------------
INSERT INTO remedies (
    id, name, category_id, action_type, instructions, dosage_amount, duration, warnings, content_text
) VALUES
    (
        'rem_nasal_rinse',
        'Nasal Saline Rinse',
        'cat_respiratory',
        'hydration',
        'Use a sterile saline rinse bottle or neti pot with distilled or boiled water. Rinse each nostril gently.',
        'Once or twice daily',
        '1 to 2 weeks during allergy season',
        ARRAY['Use sterile water only to avoid infection'],
        $$Nasal rinses flush allergens and mucus from the nasal passages. Use only sterile or boiled-then-cooled water to reduce infection risk. Clean the device after each use.$$
    ),
    (
        'rem_steam_inhalation',
        'Steam Inhalation',
        'cat_respiratory',
        'breathing',
        'Breathe steam from a bowl of hot water or a warm shower for 5 to 10 minutes.',
        'Once or twice daily',
        'As needed',
        ARRAY['Avoid burns from hot water or steam'],
        $$Steam can loosen mucus and reduce nasal dryness. Keep a safe distance from hot water to prevent burns. Stop if you feel dizzy or short of breath.$$
    ),
    (
        'rem_neck_stretch',
        'Neck and Shoulder Stretching',
        'cat_pain',
        'exercise',
        'Perform gentle neck and shoulder stretches for 5 minutes, avoiding pain.',
        '5 to 10 minutes',
        'Daily or as needed',
        ARRAY['Stop if pain increases'],
        $$Stretching reduces muscle tension that contributes to tension headaches. Focus on slow movements and steady breathing. Consistency helps prevent recurrence.$$
    ),
    (
        'rem_heat_pack',
        'Warm Compress on Neck',
        'cat_pain',
        'topical',
        'Apply a warm compress to the neck and shoulders for 10 to 15 minutes.',
        '10 to 15 minutes',
        'Once or twice daily',
        ARRAY['Avoid excessive heat'],
        $$Heat increases blood flow and relaxes tense muscles. Use a warm, not hot, compress. Discontinue if skin irritation occurs.$$
    ),
    (
        'rem_meal_timing',
        'Meal Timing Adjustment',
        'cat_digestive',
        'diet',
        'Avoid large meals and stop eating at least 2 to 3 hours before lying down.',
        'N/A',
        'Daily',
        ARRAY['None'],
        $$Meal timing reduces reflux by giving the stomach time to empty before sleep. Smaller portions can also reduce pressure on the lower esophageal sphincter.$$
    ),
    (
        'rem_elevate_head',
        'Elevate Head of Bed',
        'cat_digestive',
        'other',
        'Elevate the head of the bed by 6 to 8 inches using a wedge or blocks.',
        'N/A',
        'Nightly',
        ARRAY['Ensure bed is stable and safe'],
        $$Sleeping with the head elevated reduces acid exposure at night. Pillows alone are less effective than bed elevation or a wedge pillow.$$
    ),
    (
        'rem_box_breathing',
        'Box Breathing',
        'cat_general',
        'breathing',
        'Inhale for 4 seconds, hold 4 seconds, exhale 4 seconds, hold 4 seconds. Repeat for 2 to 3 minutes.',
        '2 to 3 minutes',
        'As needed',
        ARRAY['Stop if you feel lightheaded'],
        $$Box breathing helps regulate the stress response by slowing the breath and focusing attention. It is useful during moments of acute stress or restlessness.$$
    ),
    (
        'rem_grounding_54321',
        '5-4-3-2-1 Grounding',
        'cat_general',
        'monitoring',
        'Name 5 things you see, 4 you feel, 3 you hear, 2 you smell, 1 you taste. Repeat once.',
        '1 to 3 minutes',
        'As needed',
        ARRAY['None'],
        $$This grounding exercise redirects attention from racing thoughts to the present moment. It can reduce anxiety spikes and restore focus.$$
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    action_type = EXCLUDED.action_type,
    instructions = EXCLUDED.instructions,
    dosage_amount = EXCLUDED.dosage_amount,
    duration = EXCLUDED.duration,
    warnings = EXCLUDED.warnings,
    content_text = EXCLUDED.content_text;

-- --------------------------------------------
-- Red flags
-- --------------------------------------------
INSERT INTO red_flags (id, name, category_id, urgency, message, triggers, linked_symptoms) VALUES
    (
        'rf_allergy_breathing',
        'Severe allergic reaction',
        'cat_respiratory',
        'emergency',
        'Trouble breathing, facial or throat swelling, or rapidly worsening symptoms require emergency care.',
        '[]'::jsonb,
        '[{"symptom_id":"sym_congestion","priority":1}]'::jsonb
    ),
    (
        'rf_headache_thunderclap',
        'Sudden severe headache',
        'cat_pain',
        'emergency',
        'A sudden, severe headache with confusion, weakness, or vision changes needs urgent evaluation.',
        '[]'::jsonb,
        '[{"symptom_id":"sym_head_tightness","priority":1}]'::jsonb
    ),
    (
        'rf_gerd_bleeding',
        'GI bleeding warning',
        'cat_digestive',
        'urgent',
        'Black stools, vomiting blood, or severe chest pain need urgent medical care.',
        '[]'::jsonb,
        '[{"symptom_id":"sym_heartburn","priority":2}]'::jsonb
    ),
    (
        'rf_stress_chest_pain',
        'Chest pain or fainting',
        'cat_general',
        'emergency',
        'Chest pain, fainting, or severe shortness of breath should be evaluated urgently.',
        '[]'::jsonb,
        '[{"symptom_id":"sym_restlessness","priority":2}]'::jsonb
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    urgency = EXCLUDED.urgency,
    message = EXCLUDED.message,
    triggers = EXCLUDED.triggers,
    linked_symptoms = EXCLUDED.linked_symptoms;

-- --------------------------------------------
-- Foods (with documentation + nutrition context)
-- --------------------------------------------
INSERT INTO foods (
    id, name, category_id, overview, benefits, risks, nutritional_context,
    preparation_tips, serving_suggestions, tags, aliases, status, content_text
) VALUES
    (
        'food_chamomile_tea',
        'Chamomile Tea',
        'fcat_beverages',
        'Herbal tea traditionally used for relaxation and mild digestive discomfort.',
        ARRAY['Promotes calm and relaxation', 'May ease mild nausea', 'Supports bedtime routines'],
        ARRAY['Possible allergy in people sensitive to ragweed family'],
        '{"caffeine_free": true, "calming": true, "low_calorie": true}'::jsonb,
        'Steep 1 to 2 teaspoons in hot water for 5 to 8 minutes.',
        'Drink in the evening or during stress; avoid very hot temperatures.',
        ARRAY['sleep', 'calm', 'herbal'],
        ARRAY['camomile tea'],
        'published',
        $$Nutrition notes: caffeine-free herbal infusion with minimal calories. Contains plant compounds such as apigenin that may support relaxation. Best taken unsweetened for low sugar intake.$$
    ),
    (
        'food_ginger_tea',
        'Ginger Tea',
        'fcat_beverages',
        'Warm infusion made from fresh or dried ginger root.',
        ARRAY['May reduce nausea', 'Supports digestion', 'Warming effect'],
        ARRAY['May trigger heartburn in some people'],
        '{"caffeine_free": true, "warming": true, "anti_inflammatory": true}'::jsonb,
        'Simmer fresh ginger slices for 5 to 10 minutes.',
        'Drink slowly after meals if nausea is present.',
        ARRAY['digestive', 'nausea', 'herbal'],
        ARRAY['ginger infusion'],
        'published',
        $$Nutrition notes: caffeine-free beverage with gingerols and shogaols. Typically very low in calories. Avoid if it worsens reflux symptoms.$$
    ),
    (
        'food_steel_cut_oats',
        'Steel-Cut Oats',
        'fcat_grains',
        'Whole-grain oats that are minimally processed and high in fiber.',
        ARRAY['Gentle on the stomach', 'Supports steady energy', 'Provides soluble fiber'],
        ARRAY['May cause bloating if introduced suddenly'],
        '{"high_fiber": true, "low_acid": true, "slow_release_carbs": true}'::jsonb,
        'Cook with water or milk until soft; add cinnamon if desired.',
        'Serve warm at breakfast with sliced banana.',
        ARRAY['digestive', 'steady-energy', 'fiber'],
        ARRAY['oats', 'porridge'],
        'published',
        $$Nutrition notes: rich in beta-glucan fiber and complex carbohydrates. Generally low in acid and gentle during reflux or nausea episodes. Pair with protein for sustained energy.$$
    ),
    (
        'food_ripe_banana',
        'Ripe Banana',
        'fcat_fruits',
        'Soft, easy-to-digest fruit rich in potassium.',
        ARRAY['Easy on the stomach', 'Provides potassium', 'Supports hydration'],
        ARRAY['High in natural sugars'],
        '{"easy_to_digest": true, "potassium_rich": true, "low_fat": true}'::jsonb,
        'Choose bananas with brown speckles for better digestibility.',
        'Eat alone or add to oatmeal.',
        ARRAY['digestive', 'gentle', 'potassium'],
        ARRAY['banana'],
        'published',
        $$Nutrition notes: provides natural carbohydrates and potassium. A soft texture makes it suitable for nausea or reflux-friendly meals. Balance with protein if needed.$$
    ),
    (
        'food_citrus_fruits',
        'Citrus Fruits',
        'fcat_fruits',
        'Fruits such as oranges, grapefruit, and lemons with higher acidity.',
        ARRAY['Vitamin C source'],
        ARRAY['Can worsen reflux or heartburn'],
        '{"high_acid": true, "vitamin_c": true}'::jsonb,
        'Consume earlier in the day if tolerated.',
        'Limit portions if reflux is active.',
        ARRAY['acidic', 'vitamin-c'],
        ARRAY['oranges', 'grapefruit', 'lemons'],
        'published',
        $$Nutrition notes: rich in vitamin C and water, but acidity can irritate reflux symptoms. Consider reducing intake during heartburn flare-ups.$$
    ),
    (
        'food_tomato_products',
        'Tomato Products',
        'fcat_vegetables',
        'Tomatoes and tomato-based sauces with higher acidity.',
        ARRAY['Contains lycopene and antioxidants'],
        ARRAY['Can worsen reflux or heartburn'],
        '{"high_acid": true, "antioxidant_rich": true}'::jsonb,
        'Use in small portions and avoid late evening intake.',
        'Pair with low-acid foods to reduce irritation.',
        ARRAY['acidic', 'lycopene'],
        ARRAY['tomato sauce', 'tomatoes'],
        'published',
        $$Nutrition notes: tomatoes provide antioxidants like lycopene, but their acidity can aggravate reflux. Consider limiting when symptoms are active.$$
    ),
    (
        'food_caffeinated_coffee',
        'Caffeinated Coffee',
        'fcat_beverages',
        'Coffee beverages containing caffeine, a stimulant.',
        ARRAY['May improve alertness in small amounts'],
        ARRAY['Can worsen anxiety, restlessness, and reflux'],
        '{"caffeine": true, "stimulant": true, "acidic": true}'::jsonb,
        'Prefer small servings and avoid late-day intake.',
        'Switch to decaf if sleep or anxiety is affected.',
        ARRAY['stimulant', 'acidic'],
        ARRAY['coffee'],
        'published',
        $$Nutrition notes: contains caffeine and natural acids that can stimulate the nervous system and increase reflux. Reducing intake may improve sleep and stress symptoms.$$
    ),
    (
        'food_leafy_greens',
        'Leafy Greens',
        'fcat_vegetables',
        'Vegetables like spinach, kale, and romaine lettuce.',
        ARRAY['High in micronutrients', 'Supports digestion', 'Low in calories'],
        ARRAY['May cause gas in some people'],
        '{"high_fiber": true, "micronutrient_rich": true, "low_acid": true}'::jsonb,
        'Wash thoroughly and lightly steam if raw greens cause bloating.',
        'Add to soups or salads with olive oil.',
        ARRAY['nutrient-dense', 'fiber'],
        ARRAY['spinach', 'kale', 'romaine'],
        'published',
        $$Nutrition notes: rich in vitamins A, C, and K with fiber that supports digestion. Generally low in acid and suitable for reflux-friendly meals.$$
    )
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    category_id = EXCLUDED.category_id,
    overview = EXCLUDED.overview,
    benefits = EXCLUDED.benefits,
    risks = EXCLUDED.risks,
    nutritional_context = EXCLUDED.nutritional_context,
    preparation_tips = EXCLUDED.preparation_tips,
    serving_suggestions = EXCLUDED.serving_suggestions,
    tags = EXCLUDED.tags,
    aliases = EXCLUDED.aliases,
    status = EXCLUDED.status,
    content_text = EXCLUDED.content_text;

-- --------------------------------------------
-- Health issues (with documentation)
-- --------------------------------------------
INSERT INTO health_issues (
    id, name, category_id, overview, aliases, severity_class,
    red_flag_ids, baseline_product_ids, baseline_remedy_ids,
    status, content_text
) VALUES
    (
        'dis_allergic_rhinitis',
        'Seasonal Allergic Rhinitis',
        'cat_respiratory',
        'Seasonal allergy symptoms triggered by pollen or environmental allergens.',
        ARRAY['hay fever', 'seasonal allergies'],
        'mild',
        ARRAY['rf_allergy_breathing'],
        ARRAY['prod_cetirizine_10mg', 'prod_saline_spray'],
        ARRAY['rem_nasal_rinse', 'rem_steam_inhalation'],
        'published',
        $$Seasonal allergic rhinitis is an immune response to airborne allergens such as pollen. The body releases histamine, which causes sneezing, itchy eyes, and congestion. Symptoms often fluctuate based on exposure and weather patterns.

Common strategies include limiting exposure, using saline rinses, and antihistamines. Persistent symptoms may require a consistent daily approach during peak seasons. If breathing becomes difficult or swelling occurs, seek urgent care.$$
    ),
    (
        'dis_tension_headache',
        'Tension-Type Headache',
        'cat_pain',
        'Pressure-like head pain often linked to muscle tension and stress.',
        ARRAY['tension headache'],
        'mild',
        ARRAY['rf_headache_thunderclap'],
        ARRAY['prod_acetaminophen_500'],
        ARRAY['rem_neck_stretch', 'rem_heat_pack'],
        'published',
        $$Tension-type headaches are common and often feel like a tight band around the head. They are usually related to stress, poor posture, or muscle tension in the neck and shoulders.

Treatment focuses on stress reduction, posture improvement, and gentle stretching. Pain relievers can be used short-term. Sudden severe headaches or neurologic symptoms require urgent evaluation.$$
    ),
    (
        'dis_mild_gerd',
        'Mild Gastroesophageal Reflux (GERD)',
        'cat_digestive',
        'Reflux of stomach acid causing heartburn and regurgitation.',
        ARRAY['acid reflux', 'heartburn'],
        'moderate',
        ARRAY['rf_gerd_bleeding'],
        ARRAY['prod_calcium_carbonate_antacid'],
        ARRAY['rem_meal_timing', 'rem_elevate_head'],
        'published',
        $$Mild GERD occurs when stomach acid flows into the esophagus, causing burning discomfort and a sour taste. Triggers include large meals, high-acid foods, caffeine, and lying down after eating.

Lifestyle adjustments such as meal timing and bed elevation can reduce symptoms. Antacids may provide quick relief. Persistent or worsening symptoms should be evaluated.$$
    ),
    (
        'dis_acute_stress',
        'Acute Stress Response',
        'cat_general',
        'Short-term stress response that may cause restlessness and sleep disruption.',
        ARRAY['acute stress'],
        'moderate',
        ARRAY['rf_stress_chest_pain'],
        ARRAY['prod_magnesium_glycinate'],
        ARRAY['rem_box_breathing', 'rem_grounding_54321'],
        'published',
        $$Acute stress activates the nervous system and can lead to restlessness, racing thoughts, and difficulty sleeping. Symptoms typically improve when stressors are reduced and calming routines are applied.

Breathing and grounding techniques can help regulate the stress response. Reducing stimulants and improving sleep habits are often helpful. Seek care if symptoms are severe or include chest pain or fainting.$$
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
    status = EXCLUDED.status,
    content_text = EXCLUDED.content_text;

-- --------------------------------------------
-- Disease-Symptom links
-- --------------------------------------------
INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_hallmark, typical) VALUES
    ('dis_allergic_rhinitis', 'sym_sneezing', 0.85, true, 'common'),
    ('dis_allergic_rhinitis', 'sym_itchy_eyes', 0.75, false, 'common'),
    ('dis_allergic_rhinitis', 'sym_congestion', 0.70, false, 'common'),
    ('dis_tension_headache', 'sym_head_tightness', 0.85, true, 'common'),
    ('dis_tension_headache', 'sym_neck_stiffness', 0.65, false, 'less_common'),
    ('dis_mild_gerd', 'sym_heartburn', 0.90, true, 'common'),
    ('dis_mild_gerd', 'sym_regurgitation', 0.70, false, 'common'),
    ('dis_mild_gerd', 'sym_nausea', 0.45, false, 'less_common'),
    ('dis_acute_stress', 'sym_restlessness', 0.80, true, 'common'),
    ('dis_acute_stress', 'sym_racing_thoughts', 0.75, false, 'common'),
    ('dis_acute_stress', 'sym_sleep_difficulty', 0.70, false, 'common'),
    ('dis_acute_stress', 'sym_muscle_tension', 0.55, false, 'less_common')
ON CONFLICT (disease_id, symptom_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    is_hallmark = EXCLUDED.is_hallmark,
    typical = EXCLUDED.typical;

-- --------------------------------------------
-- Health issue foods links (include/avoid)
-- --------------------------------------------
INSERT INTO health_issue_foods (health_issue_id, food_id, relationship_type, priority, reason, notes) VALUES
    ('dis_allergic_rhinitis', 'food_leafy_greens', 'include', 4, 'Nutrient-dense and low irritant', NULL),
    ('dis_allergic_rhinitis', 'food_chamomile_tea', 'include', 3, 'Calming and soothing', NULL),
    ('dis_allergic_rhinitis', 'food_caffeinated_coffee', 'avoid', 6, 'Can increase restlessness and dehydration', NULL),

    ('dis_tension_headache', 'food_leafy_greens', 'include', 4, 'Supports overall nutrition', NULL),
    ('dis_tension_headache', 'food_steel_cut_oats', 'include', 5, 'Steady energy and low irritation', NULL),
    ('dis_tension_headache', 'food_caffeinated_coffee', 'avoid', 7, 'Can worsen tension and sleep', NULL),

    ('dis_mild_gerd', 'food_steel_cut_oats', 'include', 3, 'Low acid and gentle on stomach', NULL),
    ('dis_mild_gerd', 'food_ripe_banana', 'include', 4, 'Easy to digest', NULL),
    ('dis_mild_gerd', 'food_citrus_fruits', 'avoid', 8, 'High acidity can worsen reflux', NULL),
    ('dis_mild_gerd', 'food_tomato_products', 'avoid', 8, 'High acidity can worsen reflux', NULL),

    ('dis_acute_stress', 'food_chamomile_tea', 'include', 3, 'Supports calm and sleep routines', NULL),
    ('dis_acute_stress', 'food_leafy_greens', 'include', 5, 'Supports micronutrient intake', NULL),
    ('dis_acute_stress', 'food_caffeinated_coffee', 'avoid', 7, 'Stimulant effects can worsen symptoms', NULL)
ON CONFLICT (health_issue_id, food_id) DO UPDATE SET
    relationship_type = EXCLUDED.relationship_type,
    priority = EXCLUDED.priority,
    reason = EXCLUDED.reason,
    notes = EXCLUDED.notes;

-- --------------------------------------------
-- Food-Symptom links (helps/worsens)
-- --------------------------------------------
INSERT INTO food_symptoms (food_id, symptom_id, relationship_type, priority, reason) VALUES
    ('food_chamomile_tea', 'sym_restlessness', 'helps', 3, 'Calming herbal infusion'),
    ('food_chamomile_tea', 'sym_sleep_difficulty', 'helps', 3, 'Supports bedtime routine'),
    ('food_ginger_tea', 'sym_nausea', 'helps', 3, 'Ginger can reduce nausea'),
    ('food_steel_cut_oats', 'sym_heartburn', 'helps', 5, 'Low acid and gentle'),
    ('food_ripe_banana', 'sym_nausea', 'helps', 4, 'Easy to digest'),
    ('food_citrus_fruits', 'sym_heartburn', 'worsens', 8, 'High acidity'),
    ('food_tomato_products', 'sym_heartburn', 'worsens', 8, 'High acidity'),
    ('food_caffeinated_coffee', 'sym_restlessness', 'worsens', 7, 'Stimulant effects'),
    ('food_caffeinated_coffee', 'sym_sleep_difficulty', 'worsens', 7, 'Reduces sleep quality')
ON CONFLICT (food_id, symptom_id) DO UPDATE SET
    relationship_type = EXCLUDED.relationship_type,
    priority = EXCLUDED.priority,
    reason = EXCLUDED.reason;

COMMIT;
