-- ============================================
-- Seed Data: Food Categories
-- ============================================

INSERT INTO food_categories (id, name, description, icon, display_order, status, version) VALUES
('fcat_fruits', 'Fruits', 'Fresh and dried fruits rich in vitamins and antioxidants', 'apple', 1, 'active', 1),
('fcat_vegetables', 'Vegetables', 'Leafy greens, root vegetables, and other plant-based foods', 'carrot', 2, 'active', 1),
('fcat_grains', 'Grains & Cereals', 'Whole grains, cereals, and bread products', 'wheat', 3, 'active', 1),
('fcat_proteins', 'Proteins', 'Meat, fish, poultry, eggs, and legumes', 'fish', 4, 'active', 1),
('fcat_dairy', 'Dairy', 'Milk, cheese, yogurt, and dairy alternatives', 'milk', 5, 'active', 1),
('fcat_nuts_seeds', 'Nuts & Seeds', 'Tree nuts, seeds, and nut butters', 'almond', 6, 'active', 1),
('fcat_spices', 'Herbs & Spices', 'Culinary and medicinal herbs and spices', 'herb', 7, 'active', 1),
('fcat_beverages', 'Beverages', 'Teas, juices, and health drinks', 'cup', 8, 'active', 1),
('fcat_oils', 'Oils & Fats', 'Cooking oils, healthy fats, and spreads', 'droplet', 9, 'active', 1),
('fcat_fermented', 'Fermented Foods', 'Probiotic-rich fermented foods', 'jar', 10, 'active', 1)
ON CONFLICT (id) DO NOTHING;

-- ============================================
-- Seed Data: Foods
-- ============================================

-- FRUITS
INSERT INTO foods (id, name, category_id, overview, benefits, risks, nutritional_context, preparation_tips, serving_suggestions, tags, aliases, status, version) VALUES
('food_ginger', 'Ginger', 'fcat_spices',
'Ginger is a flowering plant whose rhizome (ginger root) is widely used as a spice and folk medicine. It has powerful anti-inflammatory and antioxidant effects.',
ARRAY['Reduces nausea and vomiting', 'Has anti-inflammatory properties', 'May reduce muscle pain and soreness', 'Can help with digestion', 'May lower blood sugar levels'],
ARRAY['May cause heartburn in some people', 'Can interact with blood thinners', 'Excessive consumption may cause digestive issues'],
'{"anti_inflammatory": true, "heating": true, "antioxidant_rich": true}',
'Can be consumed fresh, dried, powdered, or as an oil or juice. Fresh ginger should be peeled before use.',
'Add to teas, smoothies, stir-fries, or use in baking. Start with small amounts if new to ginger.',
ARRAY['digestive', 'anti-inflammatory', 'nausea', 'warming'],
ARRAY['ginger root', 'fresh ginger'],
'published', 1),

('food_turmeric', 'Turmeric', 'fcat_spices',
'Turmeric is a golden-yellow spice commonly used in Asian cuisine. Its main active compound, curcumin, has powerful anti-inflammatory and antioxidant properties.',
ARRAY['Strong anti-inflammatory effects', 'Powerful antioxidant', 'May improve brain function', 'May help with arthritis', 'Supports heart health'],
ARRAY['May cause stomach upset in large doses', 'Can interact with blood thinners', 'May affect iron absorption'],
'{"anti_inflammatory": true, "antioxidant_rich": true, "heating": true}',
'Combine with black pepper to increase absorption by up to 2000%. Can be used fresh or as powder.',
'Add to curries, golden milk, smoothies, or take as a supplement. Pair with healthy fats for better absorption.',
ARRAY['anti-inflammatory', 'antioxidant', 'immune', 'joint-health'],
ARRAY['curcumin', 'haldi'],
'published', 1),

('food_banana', 'Banana', 'fcat_fruits',
'Bananas are one of the most popular fruits worldwide. They are rich in potassium, vitamin B6, and fiber, making them excellent for digestive health.',
ARRAY['Rich in potassium for heart health', 'Good source of dietary fiber', 'Provides quick energy', 'May improve digestive health', 'Contains antioxidants'],
ARRAY['High in natural sugars', 'May cause constipation if eaten unripe', 'Not suitable for low-carb diets'],
'{"high_sugar": true, "high_fiber": true, "prebiotic": true}',
'Best eaten when yellow with brown spots for optimal sweetness and digestibility. Can be frozen for smoothies.',
'Eat fresh, add to smoothies, oatmeal, or use in baking. Pair with protein for sustained energy.',
ARRAY['digestive', 'energy', 'potassium', 'easy-to-digest'],
ARRAY['plantain'],
'published', 1),

('food_blueberries', 'Blueberries', 'fcat_fruits',
'Blueberries are small, sweet berries packed with antioxidants. They are considered one of the most nutrient-dense foods available.',
ARRAY['Extremely high in antioxidants', 'May improve brain function', 'May help lower blood pressure', 'Support heart health', 'May help regulate blood sugar'],
ARRAY['May cause allergic reactions in rare cases', 'Can interact with blood thinners'],
'{"low_sugar": true, "antioxidant_rich": true, "anti_inflammatory": true}',
'Best consumed fresh or frozen. Wash just before eating to prevent mold. Frozen berries retain most nutrients.',
'Add to cereals, yogurt, smoothies, or eat as a snack. About 1 cup daily is beneficial.',
ARRAY['antioxidant', 'brain-health', 'heart-health', 'superfood'],
ARRAY['bilberries'],
'published', 1),

('food_spinach', 'Spinach', 'fcat_vegetables',
'Spinach is a leafy green vegetable high in nutrients and low in calories. It is an excellent source of iron, vitamins A, C, and K.',
ARRAY['Rich in iron and vitamins', 'High in antioxidants', 'Supports eye health', 'May help lower blood pressure', 'Supports bone health'],
ARRAY['High in oxalates which may affect kidney stones', 'Can interact with blood thinners due to vitamin K', 'May reduce calcium absorption'],
'{"anti_inflammatory": true, "high_fiber": true, "low_carb": true, "alkaline": true}',
'Can be eaten raw in salads or cooked. Light cooking increases iron absorption. Pair with vitamin C for better iron absorption.',
'Use in salads, smoothies, soups, or as a side dish. Steam or sauté briefly to preserve nutrients.',
ARRAY['iron', 'leafy-green', 'bone-health', 'eye-health'],
ARRAY['palak'],
'published', 1),

('food_oatmeal', 'Oatmeal', 'fcat_grains',
'Oatmeal is a whole grain food made from oats. It is high in fiber, particularly beta-glucan, which has numerous health benefits.',
ARRAY['High in soluble fiber', 'May lower cholesterol', 'Helps regulate blood sugar', 'Keeps you feeling full longer', 'Good source of protein for a grain'],
ARRAY['Contains gluten (cross-contamination)', 'May cause bloating in some people', 'Instant varieties often have added sugar'],
'{"high_fiber": true, "high_protein": true, "prebiotic": true}',
'Use steel-cut or rolled oats for best nutrition. Avoid instant oatmeal with added sugars. Soak overnight for easier digestion.',
'Prepare with water or milk. Add fruits, nuts, or honey for flavor. Great for breakfast or as a flour substitute in baking.',
ARRAY['fiber', 'heart-health', 'cholesterol', 'breakfast', 'digestive'],
ARRAY['oats', 'porridge'],
'published', 1),

('food_salmon', 'Salmon', 'fcat_proteins',
'Salmon is a nutrient-dense fatty fish that is an excellent source of high-quality protein and omega-3 fatty acids.',
ARRAY['Rich in omega-3 fatty acids', 'High-quality protein source', 'Contains vitamin D', 'Supports brain health', 'May reduce inflammation'],
ARRAY['May contain mercury (choose wild-caught)', 'Can cause allergic reactions', 'Farm-raised may have contaminants'],
'{"high_protein": true, "anti_inflammatory": true}',
'Wild-caught is preferable to farm-raised. Can be baked, grilled, or poached. Cook to internal temperature of 145°F.',
'Aim for 2 servings per week. Pair with vegetables and whole grains for a complete meal.',
ARRAY['omega-3', 'protein', 'brain-health', 'heart-health', 'anti-inflammatory'],
ARRAY['atlantic salmon', 'wild salmon'],
'published', 1),

('food_yogurt', 'Yogurt (Plain)', 'fcat_dairy',
'Plain yogurt is a fermented dairy product rich in probiotics, protein, and calcium. It supports gut health and provides essential nutrients.',
ARRAY['Rich in probiotics for gut health', 'High in calcium and protein', 'May improve digestion', 'Supports bone health', 'May boost immune function'],
ARRAY['Contains lactose (avoid if intolerant)', 'Some brands high in added sugar', 'May cause issues for those with dairy allergies'],
'{"probiotic": true, "high_protein": true}',
'Choose plain, unsweetened varieties. Greek yogurt has more protein. Look for live active cultures on the label.',
'Eat as a snack, add to smoothies, use as a substitute for sour cream, or top with fruits and nuts.',
ARRAY['probiotic', 'gut-health', 'calcium', 'protein', 'digestive'],
ARRAY['greek yogurt', 'dahi', 'curd'],
'published', 1),

('food_green_tea', 'Green Tea', 'fcat_beverages',
'Green tea is made from unoxidized leaves and is one of the least processed types of tea. It contains antioxidants and nutrients that have powerful effects on the body.',
ARRAY['High in antioxidants (EGCG)', 'May boost metabolism', 'May improve brain function', 'May lower risk of certain cancers', 'Supports heart health'],
ARRAY['Contains caffeine', 'May interfere with iron absorption', 'Can interact with certain medications'],
'{"antioxidant_rich": true, "cooling": true, "hydrating": true}',
'Steep in water around 175°F for 2-3 minutes. Avoid boiling water which can make it bitter. Can be enjoyed hot or cold.',
'Drink 2-3 cups daily for health benefits. Best consumed between meals rather than with food.',
ARRAY['antioxidant', 'metabolism', 'brain-health', 'hydration'],
ARRAY['matcha', 'sencha'],
'published', 1),

('food_almonds', 'Almonds', 'fcat_nuts_seeds',
'Almonds are tree nuts that are high in healthy fats, fiber, protein, magnesium, and vitamin E. They are one of the healthiest nuts available.',
ARRAY['High in healthy fats', 'Rich in vitamin E', 'Good source of protein', 'May help control blood sugar', 'Supports brain health'],
ARRAY['High in calories', 'May cause allergic reactions', 'Can be difficult to digest if eaten in excess'],
'{"high_protein": true, "high_fiber": true, "anti_inflammatory": true}',
'Raw or dry-roasted are healthiest. Soak overnight for better digestion. Avoid salted or sugar-coated varieties.',
'Eat as a snack (about 23 almonds = 1 oz serving), add to salads, or use almond butter.',
ARRAY['heart-health', 'brain-health', 'protein', 'vitamin-e'],
ARRAY['badam'],
'published', 1),

('food_garlic', 'Garlic', 'fcat_spices',
'Garlic is a species in the onion family known for its pungent flavor and numerous health benefits. It has been used medicinally for thousands of years.',
ARRAY['Natural antibiotic properties', 'May boost immune function', 'May lower blood pressure', 'Has antioxidant effects', 'May help reduce cholesterol'],
ARRAY['Can cause bad breath and body odor', 'May cause digestive upset in some', 'Can interact with blood thinners'],
'{"anti_inflammatory": true, "heating": true}',
'Crush or chop garlic and let sit for 10 minutes before cooking to maximize health benefits. Can be roasted for milder flavor.',
'Add to almost any savory dish. Raw garlic is most potent but cooked garlic is easier to digest.',
ARRAY['immune', 'antibiotic', 'heart-health', 'antioxidant'],
ARRAY['lahsun'],
'published', 1),

('food_honey', 'Honey (Raw)', 'fcat_oils',
'Raw honey is a natural sweetener made by bees from flower nectar. It contains antioxidants, enzymes, and has antibacterial properties.',
ARRAY['Natural antibacterial properties', 'May soothe sore throats', 'Contains antioxidants', 'May help with wound healing', 'Natural energy source'],
ARRAY['High in sugar and calories', 'Not safe for infants under 1 year', 'May affect blood sugar levels'],
'{"high_sugar": true, "antioxidant_rich": true}',
'Choose raw, unprocessed honey for maximum benefits. Store at room temperature. Never heat above 95°F to preserve enzymes.',
'Use in tea, on toast, or as a natural sweetener. A small amount goes a long way due to its sweetness.',
ARRAY['antibacterial', 'throat', 'natural-sweetener', 'immune'],
ARRAY['raw honey', 'manuka honey', 'shahad'],
'published', 1),

-- FOODS TO AVOID (commonly problematic)
('food_coffee', 'Coffee', 'fcat_beverages',
'Coffee is a brewed drink prepared from roasted coffee beans. While it has some health benefits, it can worsen certain conditions.',
ARRAY['May improve mental alertness', 'Contains antioxidants', 'May boost metabolism'],
ARRAY['Can cause anxiety and insomnia', 'May worsen acid reflux', 'Can increase heart rate', 'May cause dependence'],
'{"acidic": true, "diuretic": true}',
'Limit consumption if experiencing digestive issues. Avoid on an empty stomach. Choose organic when possible.',
'If consuming, limit to 1-2 cups daily. Avoid after 2 PM to prevent sleep issues.',
ARRAY['caffeine', 'stimulant', 'acidic'],
ARRAY['espresso', 'java'],
'published', 1),

('food_fried_foods', 'Fried Foods', 'fcat_oils',
'Fried foods are cooked by submerging in hot oil. They are typically high in calories, unhealthy fats, and can cause various health issues.',
ARRAY['Provides energy'],
ARRAY['High in unhealthy trans fats', 'Increases inflammation', 'Hard to digest', 'May worsen digestive conditions', 'Linked to weight gain'],
'{"inflammatory": true, "high_sugar": false}',
'Avoid deep-fried foods. If frying at home, use healthier oils like olive or avocado oil and do not reuse oil.',
'Limit consumption significantly. Choose baked, grilled, or air-fried alternatives.',
ARRAY['unhealthy', 'inflammatory', 'avoid'],
ARRAY['deep fried', 'fast food'],
'published', 1),

('food_alcohol', 'Alcohol', 'fcat_beverages',
'Alcoholic beverages include beer, wine, and spirits. While moderate consumption may have some benefits, alcohol can be harmful for many conditions.',
ARRAY['May have some heart benefits in moderation (wine)'],
ARRAY['Damages liver', 'Worsens anxiety and depression', 'Disrupts sleep', 'Can interact with medications', 'Dehydrating'],
'{"diuretic": true, "inflammatory": true}',
'If consuming, do so in moderation. Avoid when taking medications. Stay hydrated.',
'For most health conditions, avoidance is recommended. If consumed, limit to 1 drink for women, 2 for men daily.',
ARRAY['avoid', 'liver', 'dehydrating'],
ARRAY['beer', 'wine', 'spirits', 'liquor'],
'published', 1),

('food_processed_sugar', 'Processed Sugar', 'fcat_oils',
'Processed sugar refers to refined sugars added to foods and beverages. It provides empty calories with no nutritional value.',
ARRAY['Provides quick energy'],
ARRAY['Causes blood sugar spikes', 'Promotes inflammation', 'Contributes to weight gain', 'May worsen mood disorders', 'Bad for dental health'],
'{"high_sugar": true, "inflammatory": true}',
'Read labels to identify hidden sugars. Choose natural sweeteners like honey or maple syrup in moderation.',
'Minimize consumption. Look for sugar-free or naturally sweetened alternatives.',
ARRAY['avoid', 'inflammatory', 'blood-sugar'],
ARRAY['refined sugar', 'white sugar', 'added sugar'],
'published', 1),

('food_spicy_foods', 'Spicy Foods', 'fcat_spices',
'Spicy foods contain capsaicin or other compounds that create a burning sensation. They can be beneficial or harmful depending on the condition.',
ARRAY['May boost metabolism', 'Has pain-relieving properties', 'May have antimicrobial effects'],
ARRAY['Can worsen acid reflux', 'May irritate digestive tract', 'Can trigger heartburn', 'May worsen hemorrhoids'],
'{"heating": true}',
'Start with mild spices and gradually increase. Avoid if experiencing digestive issues.',
'Consume in moderation. Pair with dairy products to reduce burning sensation.',
ARRAY['heating', 'capsaicin', 'digestive-caution'],
ARRAY['chili', 'hot peppers', 'capsicum'],
'published', 1)
ON CONFLICT (id) DO NOTHING;

-- ============================================
-- Sample Health Issue Food Links
-- (These link foods to existing health issues)
-- Only inserts links if the health issue exists
-- ============================================

-- For Common Cold (dis_common_cold) - only if it exists
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM health_issues WHERE id = 'dis_common_cold') THEN
        INSERT INTO health_issue_foods (health_issue_id, food_id, relationship_type, priority, reason) VALUES
        ('dis_common_cold', 'food_ginger', 'include', 1, 'Helps reduce inflammation and soothe throat'),
        ('dis_common_cold', 'food_garlic', 'include', 2, 'Natural immune booster with antibacterial properties'),
        ('dis_common_cold', 'food_honey', 'include', 3, 'Soothes sore throat and has antibacterial effects'),
        ('dis_common_cold', 'food_green_tea', 'include', 4, 'Rich in antioxidants and provides hydration'),
        ('dis_common_cold', 'food_alcohol', 'avoid', 1, 'Dehydrating and weakens immune system'),
        ('dis_common_cold', 'food_processed_sugar', 'avoid', 2, 'May suppress immune function')
        ON CONFLICT (health_issue_id, food_id) DO NOTHING;
    END IF;
END $$;

-- For Acid Reflux/Heartburn (dis_acid_reflux) - only if it exists
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM health_issues WHERE id = 'dis_acid_reflux') THEN
        INSERT INTO health_issue_foods (health_issue_id, food_id, relationship_type, priority, reason) VALUES
        ('dis_acid_reflux', 'food_oatmeal', 'include', 1, 'Absorbs stomach acid and is easy to digest'),
        ('dis_acid_reflux', 'food_banana', 'include', 2, 'Low acid fruit that coats and protects stomach'),
        ('dis_acid_reflux', 'food_ginger', 'include', 3, 'Natural anti-inflammatory that aids digestion'),
        ('dis_acid_reflux', 'food_coffee', 'avoid', 1, 'Increases stomach acid production'),
        ('dis_acid_reflux', 'food_spicy_foods', 'avoid', 2, 'Irritates stomach lining and triggers reflux'),
        ('dis_acid_reflux', 'food_fried_foods', 'avoid', 3, 'Slows digestion and increases acid production'),
        ('dis_acid_reflux', 'food_alcohol', 'avoid', 4, 'Relaxes esophageal sphincter allowing acid up')
        ON CONFLICT (health_issue_id, food_id) DO NOTHING;
    END IF;
END $$;

-- For Gastritis (dis_gastritis) - only if it exists
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM health_issues WHERE id = 'dis_gastritis') THEN
        INSERT INTO health_issue_foods (health_issue_id, food_id, relationship_type, priority, reason) VALUES
        ('dis_gastritis', 'food_banana', 'include', 1, 'Gentle on stomach and helps coat lining'),
        ('dis_gastritis', 'food_oatmeal', 'include', 2, 'High fiber, easy to digest, absorbs acid'),
        ('dis_gastritis', 'food_yogurt', 'include', 3, 'Probiotics support gut healing'),
        ('dis_gastritis', 'food_coffee', 'avoid', 1, 'Highly acidic and irritates stomach'),
        ('dis_gastritis', 'food_spicy_foods', 'avoid', 2, 'Directly irritates inflamed stomach lining'),
        ('dis_gastritis', 'food_alcohol', 'avoid', 3, 'Damages stomach lining')
        ON CONFLICT (health_issue_id, food_id) DO NOTHING;
    END IF;
END $$;

-- For Headache/Migraine (dis_headache) - only if it exists
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM health_issues WHERE id = 'dis_headache') THEN
        INSERT INTO health_issue_foods (health_issue_id, food_id, relationship_type, priority, reason) VALUES
        ('dis_headache', 'food_ginger', 'include', 1, 'Natural pain reliever and anti-inflammatory'),
        ('dis_headache', 'food_spinach', 'include', 2, 'Rich in magnesium which may prevent migraines'),
        ('dis_headache', 'food_almonds', 'include', 3, 'Good source of magnesium'),
        ('dis_headache', 'food_coffee', 'avoid', 1, 'Can trigger or worsen headaches (caffeine withdrawal)'),
        ('dis_headache', 'food_alcohol', 'avoid', 2, 'Known migraine trigger, causes dehydration'),
        ('dis_headache', 'food_processed_sugar', 'avoid', 3, 'Blood sugar fluctuations can trigger headaches')
        ON CONFLICT (health_issue_id, food_id) DO NOTHING;
    END IF;
END $$;

-- For Insomnia (dis_insomnia) - only if it exists
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM health_issues WHERE id = 'dis_insomnia') THEN
        INSERT INTO health_issue_foods (health_issue_id, food_id, relationship_type, priority, reason) VALUES
        ('dis_insomnia', 'food_banana', 'include', 1, 'Contains magnesium and tryptophan for relaxation'),
        ('dis_insomnia', 'food_almonds', 'include', 2, 'Rich in magnesium, promotes sleep'),
        ('dis_insomnia', 'food_green_tea', 'avoid', 1, 'Contains caffeine that disrupts sleep'),
        ('dis_insomnia', 'food_coffee', 'avoid', 2, 'Caffeine interferes with sleep patterns'),
        ('dis_insomnia', 'food_alcohol', 'avoid', 3, 'Disrupts sleep cycles and reduces sleep quality')
        ON CONFLICT (health_issue_id, food_id) DO NOTHING;
    END IF;
END $$;
