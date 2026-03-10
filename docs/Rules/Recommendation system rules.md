Ok so now we would rewire the routes for recommendation (prescription) system
Two pathways

1- the questions have not been entered

What is happening:

This means that there is no additional layer of any instructions to be followed

The LLM is also generating question for each symptoms just by reading its overview (this is just confirmation question that says if you have this symptom or not)

LLM only asks one question per Symptom

What to do:

When you are giving prescription/recommendation first keep in memory what the user has given information about themselves i.e. their disease and symptoms

After that you need to know what products are:

Baseline product / remedy: this is above all only recommended. For the whole disease

Symptom recommended product / remedy: this is the product / remedy that will relieve/ cure the symptom ultimately curing the disease (or relieving some tension).

Now you have to show the prescription is a professional and well-structured way

Give an overview of the Health Disease

Show the products/remedy that are recommended

Routing:

Baseline product route: this takes the LLM to baseline product.

It will give the recommended dose to the system for display and give a link to access it later if wanted

It will load the data in the following way (this is for later Follow-up q/a):

Route: Link of Health issue with Product Overview (HI<->Product)

Route: Product information (formulation)

Symptoms : this take LLM to symptoms products and gives the relation of HI<->Symptom, HI->symptom<->product in short HI<->Symptom product

It will give the recommended dose to the system for display and give a link to access it later if wanted but this time the recommended dosage system is different. (HI<-> Symp)

It will give the dosage that was mentioned inside Health Issue inside symptom. (HI->Symp<-> Product) or you can say (HI<->Symptom_product)

Loading of routes and how the recommendation should be given:

HI<->Symptom: Health issue and symptom have a direct relation. In there we have mentioned how a symptom is related with Health issue

how much dosage of the product must be given.

Informing that this product is for this symptom

It will load the data in the following way (this is for later Follow-up q/a):

Route (Health Issue): Basic overview and  detailed overview of the Health Issue

Route (Symptom): Basic overview and  detailed overview of the Symptom

Route: (Symptom<->Product): Now this is the relation of the product and symptom. We need to get these symptoms to be loaded and the product that are assigned to it. We have to load both overviews, the overall overview of the symptom and the relational overview how this product cure this symptom then how each ingredient plays a role. This is located in symptoms admin page

Route: (Hi<-> Symptom): How a HI is related to this symptom. This is located in Health Issue admin page and this is a Continuation of how the symptom form being what it is (Symptoms overview and detailed overview) is now related with the health Issue. It is located inside the Health Issue admin page.

Route (HI<->Symptom_Rec_Products): this is the link of how the products of the symptoms are related to the health issue. So for this we need to have symptom, HI<->symptom, Symptom<->Product. It is a continuation of Symptom<->Product (located in symptoms admin page) where we write how each ingredient of this product helps in curing this symptom similarly in health issue admin page we have entered how each ingredient now helps Health issue. This should be taken as:

first how each ingredient helps in curing symptom ultimately curing health issue

Overlapping of recommendation: Sometimes a product may be recommended by two or more symptoms and may consist of different dosages. In that case we only recommend the dose that is higher. Also we would write that this product is for these two symptoms instead of mentioning one, but most importantly :the data will be loaded the same way for both symptoms.

Rules:

Now most important information is that we need these routes to be there.

If there are existing routes that perform the same thing rename those and make them not do any thing extra.
