const slugify = (value: string) => {
  const normalized = value.trim().toLowerCase().replace(/\s+/g, "_");
  const cleaned = normalized.replace(/[^a-z0-9_]/g, "");
  return cleaned.replace(/_+/g, "_").replace(/^_+|_+$/g, "");
};

const nextAvailableId = (base: string, existingIds: string[]) => {
  if (!existingIds.includes(base)) {
    return base;
  }
  let counter = 2;
  let candidate = `${base}_${counter}`;
  while (existingIds.includes(candidate)) {
    counter += 1;
    candidate = `${base}_${counter}`;
  }
  return candidate;
};

export const generateHealthIssueId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `dis_${slug}` : "dis_issue";
  return nextAvailableId(base, existingIds);
};

export const generateSymptomId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `sym_${slug}` : "sym_symptom";
  return nextAvailableId(base, existingIds);
};

export const generateQuestionId = (text: string, existingIds: string[]) => {
  const slug = slugify(text);
  const base = slug ? `q_${slug}` : "q_question";
  return nextAvailableId(base, existingIds);
};

export const generateCategoryId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `cat_${slug}` : "cat_category";
  return nextAvailableId(base, existingIds);
};

export const generateRedFlagId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `rf_${slug}` : "rf_flag";
  return nextAvailableId(base, existingIds);
};

export const generateRemedyId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `rem_${slug}` : "rem_remedy";
  return nextAvailableId(base, existingIds);
};

export const generateProductId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `prod_${slug}` : "prod_product";
  return nextAvailableId(base, existingIds);
};

export const generateFoodId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `food_${slug}` : "food_item";
  return nextAvailableId(base, existingIds);
};

export const generateFoodCategoryId = (name: string, existingIds: string[]) => {
  const slug = slugify(name);
  const base = slug ? `fcat_${slug}` : "fcat_category";
  return nextAvailableId(base, existingIds);
};
