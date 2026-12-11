import Login from "./pages/Login";
import Register from "./pages/Register";
import { getCurrentUser, logout } from "./auth/auth";
import { useEffect, useState } from "react";

import "./App.css";
import CameraScanner from "./components/CameraScanner";

const API = "http://127.0.0.1:8000";
const ingredientKey = (value) =>
  String(value || "").trim().toLowerCase().replace(/\s+/g, " ");

const PREFERENCES = [

  "vegetarian",

  "vegan",

  "gluten-free",

  "dairy-free",

];

const NUTRIENTS = [

  ["Energy", "energy_kcal_100g", "kcal"],

  ["Sugars", "sugars_100g", "g"],

  ["Salt", "salt_100g", "g"],

  ["Total fat", "fat_100g", "g"],

  ["Saturated fat", "saturated_fat_100g", "g"],

  ["Protein", "proteins_100g", "g"],

  ["Carbohydrates", "carbohydrates_100g", "g"],

];

const EXPLANATIONS = [

  {

    id: "invert-sugar",

    match: /\binvert sugar\b/i,

    name: "Invert sugar",

    category: "Sweetener",

    what: "A sweetener made from glucose and fructose produced by breaking down sucrose.",

    why: "It adds sweetness and can help retain moisture and control texture.",

    note: "It contributes to total sugars. Check the nutrition panel for the amount per 100 g."

  },

  {

    id: "glucose-syrup",

    match: /\bglucose syrup\b|\bcorn syrup\b/i,

    name: "Glucose syrup",

    category: "Sweetener",

    what: "A syrup containing glucose and other carbohydrates, often made from starch.",

    why: "It adds sweetness and can affect texture and consistency.",

    note: "It contributes carbohydrates and may contribute to sugars; check the nutrition panel."

  },

  {

    id: "fructose",

    match: /\bfructose\b/i,

    name: "Fructose",

    category: "Sweetener",

    what: "A simple sugar found naturally in fruit and honey and also used in food products.",

    why: "It provides sweetness.",

    note: "It contributes to total sugars. The ingredient name does not show the amount used."

  },

  {

    id: "dextrose",

    match: /\bdextrose\b/i,

    name: "Dextrose",

    category: "Sweetener",

    what: "Dextrose is another name for glucose, a simple sugar.",

    why: "It adds sweetness and can support browning and texture.",

    note: "It contributes to total sugars. Check the nutrition panel."

  },

  {

    id: "palmolein",

    match: /\bpalmolein\b/i,

    name: "Palmolein oil",

    category: "Fat source",

    what: "A liquid fraction of palm oil used as an edible cooking or food-processing oil.",

    why: "It provides fat and can influence flavour and texture.",

    note: "Check the nutrition panel for total and saturated fat; the ingredient name alone does not give the amount."

  },

  {

    id: "fractionated-fat",

    match: /\bfractionated fat\b/i,

    name: "Fractionated fat",

    category: "Fat source",

    what: "Fat separated into fractions with different melting and texture properties.",

    why: "It can help produce a particular texture or stability in packaged foods.",

    note: "The source and nutritional profile depend on the fat used. Check the full label and nutrition panel."

  },

  {

    id: "palm-oil",

    match: /\bpalm oil\b/i,

    name: "Palm oil",

    category: "Fat source",

    what: "An edible vegetable oil obtained from the fruit of the oil palm.",

    why: "It provides fat and can help with texture and shelf stability.",

    note: "Palm oil contains saturated fat. Compare the saturated-fat value per 100 g."

  },

  {

    id: "sunflower-oil",

    match: /\bsunflower oil\b/i,

    name: "Sunflower oil",

    category: "Fat source",

    what: "A vegetable oil obtained from sunflower seeds.",

    why: "It provides fat and can be used in cooking or food manufacturing.",

    note: "The nutrition panel gives the total and saturated fat amounts."

  },

  {

    id: "vegetable-oil",

    match: /\bedible vegetable oil\b|\bvegetable oil\b/i,

    name: "Vegetable oil",

    category: "Fat source",

    what: "Oil obtained from plant sources. The exact plant may not be stated in this general term.",

    why: "It provides fat and can affect flavour and texture.",

    note: "Check the package for the specific oil source if it matters to your diet."

  },

  {

    id: "butter",

    match: /\bbutter\b/i,

    name: "Butter",

    category: "Dairy / fat source",

    what: "A dairy product made mainly from milk fat.",

    why: "It contributes flavour, richness and texture.",

    note: "Butter is milk-derived and contains saturated fat. Check allergen information if avoiding dairy."

  },

  {

    id: "milk-powder",

    match: /\bskimmed milk powder\b|\bskim milk powder\b|\bmilk powder\b|\bmilk solids\b/i,

    name: "Milk powder / milk solids",

    category: "Dairy ingredient",

    what: "Dried milk components used in powdered form.",

    why: "They can add dairy flavour, protein, lactose and texture.",

    note: "Milk is a major allergen. People with milk allergy should follow the package allergen statement."

  },

  {

    id: "whey",

    match: /\bwhey powder\b|\bwhey\b/i,

    name: "Whey",

    category: "Dairy ingredient",

    what: "A milk-derived ingredient separated during cheese-making or related dairy processing.",

    why: "It can contribute protein, lactose, flavour and texture.",

    note: "Whey is milk-derived and is not suitable for people who must avoid milk proteins."

  },

  {

    id: "lecithin",

    match: /\bsoya lecithin\b|\bsoy lecithin\b|\blecithin\b|\be322\b/i,

    name: "Lecithin (E322)",

    category: "Emulsifier",

    what: "A substance used to help fat and water mix. It may be sourced from soy, sunflower or other materials.",

    why: "It helps ingredients mix evenly and can improve texture.",

    note: "The source may matter for allergies or dietary needs; check the package allergen statement."

  },

  {

    id: "sodium-bicarbonate",

    match: /\bsodium bicarbonate\b|\bbicarbonate of soda\b|\bbaking soda\b|\b500\(i\)/i,

    name: "Sodium bicarbonate",

    category: "Raising agent",

    what: "A leavening agent also known as baking soda.",

    why: "It releases gas under suitable conditions, helping baked foods rise.",

    note: "It contains sodium. Check the product's salt/sodium information if monitoring sodium intake."

  },

  {

    id: "ammonium-bicarbonate",

    match: /\bammonium bicarbonate\b|\b503\(ii\)/i,

    name: "Ammonium bicarbonate",

    category: "Raising agent",

    what: "A raising agent used in some baked foods, particularly dry biscuits and crackers.",

    why: "It decomposes during baking and helps create a light, crisp texture.",

    note: "Additive codes identify particular substances; consult a reliable additive reference if you need more detail."

  },

  {

    id: "citric-acid",

    match: /\bcitric acid\b/i,

    name: "Citric acid",

    category: "Acidity regulator",

    what: "An acid found naturally in citrus fruits and also manufactured for food use.",

    why: "It adjusts acidity and can provide a tart taste.",

    note: "Its role and amount depend on the recipe."

  },

  {

    id: "maltodextrin",

    match: /\bmaltodextrin\b/i,

    name: "Maltodextrin",

    category: "Carbohydrate",

    what: "A carbohydrate ingredient produced by breaking down starch.",

    why: "It can add bulk, improve texture or carry flavours in processed foods.",

    note: "It contributes carbohydrates. Its presence alone does not indicate the total sugar amount."

  },

  {

    id: "modified-starch",

    match: /\bmodified starch\b|\bmodified corn starch\b/i,

    name: "Modified starch",

    category: "Texture ingredient",

    what: "Starch that has been treated to change how it behaves during food processing.",

    why: "It can help thicken, stabilise or improve the texture of a product.",

    note: "The source may not be clear from the label term alone."

  },

  {

    id: "salt",

    match: /\biodi[sz]ed salt\b|\bsalt\b|\bsodium\b/i,

    name: "Salt / Iodised salt",

    category: "Seasoning",

    what: "Salt adds flavour. Iodised salt also supplies iodine, a nutrient needed for normal thyroid function.",

    why: "It improves flavour and helps balance sweetness.",

    note: "Salt contributes sodium. Compare the salt value per 100 g, especially if you are monitoring sodium intake."

  },

  {

    id: "sugar",

    match: /\bsugar\b|\bsyrup\b|\bglucose\b|\bjaggery\b|\bhoney\b/i,

    name: "Sugar and sweeteners",

    category: "Sweetener",

    what: "Ingredients used to make food taste sweet.",

    why: "They add sweetness and can also affect browning, softness and texture.",

    note: "These ingredients may contribute to total sugars. Check the nutrition panel for the amount per 100 g."

  },

  {

    id: "wheat",

    match: /\b(?:refined\s+)?wheat flour\b|\bmaida\b|\bwhole wheat flour\b/i,

    name: "Wheat flour / Maida",

    category: "Grain",

    what: "Flour made by milling wheat. Maida is refined wheat flour.",

    why: "It gives biscuits their body and structure and helps create their texture.",

    note: "Refined flour usually contains less fibre than whole-wheat flour. Wheat contains gluten."

  },

  {

    id: "sugar",

    match: /\bsugar\b|\binvert sugar\b|\bsyrup\b|\bdextrose\b|\bglucose\b|\bfructose\b|\bjaggery\b/i,

    name: "Sugar and sweeteners",

    category: "Sweetener",

    what: "Ingredients used to make food taste sweet. Invert sugar is a mixture of glucose and fructose.",

    why: "They add sweetness and can also affect browning, softness and texture.",

    note: "These ingredients contribute to total sugars. Check the nutrition panel for the amount per 100 g."

  },

  {

    id: "fat",

    match: /\bfat\b/i,

    name: "Oil or fat",

    category: "Fat source",

    what: "An edible fat or oil. Palmolein is a fraction of palm oil; fractionated fat refers to fat separated into portions with different properties.",

    why: "Fat improves flavour and texture and can help make biscuits crisp or tender.",

    note: "The ingredient name alone does not tell you the amount of saturated fat. Check the nutrition values."

  },

  {

    id: "cocoa",

    match: /\bcocoa\b|\bchocolate\b/i,

    name: "Cocoa solids",

    category: "Flavour",

    what: "Material obtained from cocoa beans.",

    why: "It contributes cocoa flavour and a darker colour.",

    note: "The amount used and the full recipe affect its nutritional contribution."

  },

  {

    id: "leavening",

    match: /\bleavening agents?\b|\braising agents?\b|\bbicarbonate\b|\bbaking soda\b|\bbaking powder\b/i,

    name: "Leavening / Raising agents",

    category: "Baking ingredient",

    what: "Ingredients that release gas or help dough expand during baking.",

    why: "They help create a lighter, less dense texture.",

    note: "Codes such as 500(i) and 503(ii) identify specific additives. The label code should be checked against a reliable additive reference."

  },

  {

    id: "starch",

    match: /\bstarch\b|\bcorn starch\b|\bmodified starch\b/i,

    name: "Starch",

    category: "Thickener / texture",

    what: "A carbohydrate found in plants, often made from corn, potato, wheat or other crops.",

    why: "It can help control texture, absorb moisture or improve consistency.",

    note: "The exact source may not be clear from the word 'starch' alone."

  },

  {

    id: "salt",

    match: /\biodi[sz]ed salt\b|\bsalt\b|\bsodium\b/i,

    name: "Salt / Iodised salt",

    category: "Seasoning",

    what: "Salt adds flavour. Iodised salt also supplies iodine, a nutrient needed for normal thyroid function.",

    why: "It improves flavour and helps balance sweetness.",

    note: "Salt contributes sodium. Compare the salt value per 100 g, especially if you are monitoring sodium intake."

  },

  {

    id: "emulsifier",

    match: /\bemulsifiers?\b|\blecithin\b|\be322\b|\b322\b/i,

    name: "Emulsifier (E322 / Lecithin when specified)",

    category: "Texture",

    what: "An ingredient that helps components such as fat and water mix more evenly. E322 refers to lecithins.",

    why: "It helps maintain a consistent mixture and texture.",

    note: "The code alone may not tell you the ingredient's source. Check the package or manufacturer if the source matters for your diet."

  },

  {

    id: "flavour",

    match: /\bnature identical flavouring substances\b|\bflavouring substances\b|\bflavoring substances\b|\bflavouring\b|\bflavoring\b|\bvanilla\b/i,

    name: "Flavouring substances",

    category: "Flavour",

    what: "Substances added to give food a particular smell or taste.",

    why: "They help provide a recognisable and consistent flavour.",

    note: "General label wording may not identify each individual flavouring substance or its source."

  },

  {

    id: "milk",

    match: /\bmilk solids\b|\bmilk powder\b|\bskimmed milk\b|\bwhey\b|\bcasein\b|\bcream\b|\bbutter\b|\bmilk\b/i,

    name: "Milk-derived ingredient",

    category: "Dietary consideration",

    what: "An ingredient obtained from milk, such as milk solids or whey.",

    why: "It may add flavour, protein, colour or texture, depending on the ingredient.",

    note: "Milk is a major food allergen. People with a milk allergy should follow the package allergen statement and professional advice."

  },

  {

    id: "soy",

    match: /\bsoy\b|\bsoya\b|\bsoybean\b/i,

    name: "Soy",

    category: "Allergen consideration",

    what: "Soy comes from soybeans and may appear as an ingredient or be identified in an allergen statement.",

    why: "Soy ingredients can provide protein, fat or functional properties depending on the form used.",

    note: "Soy is a major food allergen for some people. Check the product's allergen statement."

  },

  {

    id: "sulphite",

    match: /\bsulphite\b|\bsulfite\b/i,

    name: "Sulphites",

    category: "Allergen consideration",

    what: "Sulphites are compounds used in some foods for purposes such as preventing discolouration or preserving quality.",

    why: "They can help maintain colour or shelf life in certain products.",

    note: "Some people are sensitive to sulphites. Follow the package allergen information if this applies to you."

  },

  {

    id: "citric",

    match: /\bcitric acid\b/i,

    name: "Citric acid",

    category: "Acidity regulator",

    what: "An acid naturally found in citrus fruits and also produced for food use.",

    why: "It adjusts acidity and can provide a tart taste.",

    note: "Its role and amount depend on the product recipe."

  },

  {

    id: "milk-other",

    match: /\byoghurt\b|\byogurt\b|\bcheese\b|\blactose\b/i,

    name: "Milk-derived ingredient",

    category: "Dietary consideration",

    what: "An ingredient associated with milk or dairy.",

    why: "It may add flavour, texture or other properties.",

    note: "Check the full allergen statement if you need to avoid milk or dairy."

  },

  {

    id: "unknown",

    match: /$a/,

    name: "Ingredient not in the built-in guide",

    category: "Needs verification",

    what: "LifeLens could not confidently match this label term to its built-in ingredient guide.",

    why: "The ingredient name may be uncommon, abbreviated or written differently on the package.",

    note: "Check the package or a trusted food-additive reference. The app should not guess an explanation."

  }

];

function cleanIngredientText(text) {

  return String(text || "")

    .replace(/^\s\*ingredients?\s\*:\s\*/i, "")

    .replace(/\b(?:allergen information|nutrition information|nutrition facts)\b[\s\S]\*$/i, "")

    .replace(/\s+/g, " ")

    .trim();

}

function getIngredients(text) {

  const cleaned = cleanIngredientText(text);

  if (!cleaned) return [];

  const parts = [];

  let current = "";

  let depth = 0;

  let squareDepth = 0;

  for (const char of cleaned) {

    if (char === "(") depth += 1;

    if (char === ")") depth = Math.max(0, depth - 1);

    if (char === "[") squareDepth += 1;

    if (char === "]") squareDepth = Math.max(0, squareDepth - 1);

    if (

      (char === "," || char === ";" || char === "\n") &&

      depth === 0 &&

      squareDepth === 0

    ) {

      if (current.trim()) parts.push(current.trim());

      current = "";

    } else {

      current += char;

    }

  }

  if (current.trim()) parts.push(current.trim());

  const seen = new Set();

  return parts

    .map((item) => item.replace(/^[\s.:]+|[\s.:]+$/g, "").trim())

    .filter((item) => item.length > 1)

    .filter(

      (item) =>

        !/^(ingredients?|allergen information|contains|may contain|nutrition information)$/i.test(

          item

        )

    )

    .filter((item) => {

      const key = item.toLowerCase().replace(/\s+/g, " ");

      if (seen.has(key)) return false;

      seen.add(key);

      return true;

    })

    .slice(0, 50);

}

function getExplanations(text) {

  const ingredients = getIngredients(text);

  const matched = [];

  const seen = new Set();

  for (const ingredient of ingredients) {

    const guideItem = EXPLANATIONS.find(

      (item) => item.id !== "unknown" && item.match.test(ingredient)

    );

    const item = guideItem || EXPLANATIONS.find((entry) => entry.id === "unknown");

    const key = `${item.id}:${ingredient.toLocaleLowerCase()}`;

    if (seen.has(key)) continue;

    seen.add(key);

    matched.push({

      ...item,

      name: guideItem ? item.name : ingredient,

      sourceIngredient: ingredient,

    });

  }

  return matched;

}

function nutrientValue(nutrition, key, unit = "") {

  const value = nutrition?.[key];

  if (value === null || value === undefined || value === "") {

    return "Not available";

  }

  const number = Number(value);

  if (!Number.isFinite(number)) return "Not available";

  return `${Number(number.toFixed(2))}${unit ? ` ${unit}` : ""}`;

}
function isEstimated(estimates, key) {
  return estimates?.[key]?.is_estimated === true;
}



async function readResponse(response) {

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {

    throw new Error(

      typeof data.detail === "string"

        ? data.detail

        : "The request failed. Check that the backend is running."

    );

  }

  return data;

}

function ProductImage({ product }) {

  const [imageFailed, setImageFailed] = useState(false);

  if (!product.image_url || imageFailed) {

    return (

      <div className="ll-product-placeholder">

        Image unavailable

      </div>

    );

  }

  return (

    <img

      className="ll-product-image"

      src={product.image_url}

      alt={`${product.name} product packaging`}

      loading="lazy"

      onError={() => setImageFailed(true)}

    />

  );

}
function buildAlternativeReason(current, alternative) {
  const fields = [
    ["sugar", "sugars_100g", "g"],
    ["salt", "salt_100g", "g"],
    ["saturated fat", "saturated_fat_100g", "g"],
    ["total fat", "fat_100g", "g"],
    ["energy", "energy_kcal_100g", "kcal"],
  ];

  const lower = [];
  const higher = [];
  const same = [];

  fields.forEach(([label, key, unit]) => {
    const a = Number(current?.nutrition_per_100g?.[key]);
    const b = Number(alternative?.[key]);

    if (
      current?.nutrition_per_100g?.[key] == null ||
      alternative?.[key] == null ||
      !Number.isFinite(a) ||
      !Number.isFinite(b)
    ) return;

    const detail = `${label} (${b} ${unit} vs ${a} ${unit})`;

    if (b < a) lower.push(detail);
    else if (b > a) higher.push(detail);
    else same.push(label);
  });

  if (!lower.length && !higher.length && !same.length) {
    return "There is not enough comparable nutrition information to explain this option.";
  }

  return [
    lower.length ? `Lower: ${lower.join(", ")}.` : "",
    higher.length ? `Higher: ${higher.join(", ")}.` : "",
    same.length ? `Similar: ${same.join(", ")}.` : "",
    "These are nutritional differences per 100 g, not a guarantee of overall health benefits."
  ].filter(Boolean).join(" ");
}
export default function App() {

  const [page, setPage] = useState(
  getCurrentUser() ? "home" : "login"
);
  const [currentUser, setCurrentUser] = useState(getCurrentUser);
  function handleAuthSuccess() {
  setCurrentUser(getCurrentUser());
  navigate("home");
}

  const [query, setQuery] = useState("");

  const [products, setProducts] = useState([]);

  const [selectedProduct, setSelectedProduct] = useState(null);

  const [analysis, setAnalysis] = useState(null);

  const [compareItems, setCompareItems] = useState([]);

  const [history, setHistory] = useState(() => {

    try {

      return JSON.parse(localStorage.getItem("lifelens-history") || "[]");

    } catch {

      return [];

    }

  });

 

  const [preferences, setPreferences] = useState(["vegetarian"]);

  const [searchCount, setSearchCount] = useState(0);

  const [image, setImage] = useState(null);

  const [ocrResult, setOcrResult] = useState(null);

  const [editedText, setEditedText] = useState("");

  const [scanIngredients, setScanIngredients] = useState([]);

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [notice, setNotice] = useState("");

  const [aiExplanations, setAiExplanations] = useState({});

  const [aiExplanationLoading, setAiExplanationLoading] = useState(false);
  const [aiPageSummary, setAiPageSummary] = useState("");
  const [aiPageSummaryLoading, setAiPageSummaryLoading] = useState(false);
  const [aiNutritionSummary, setAiNutritionSummary] = useState("");
  const [aiDietarySummary, setAiDietarySummary] = useState("");
  const [aiDetailSummaryLoading, setAiDetailSummaryLoading] = useState(false);
  const [aiAlternativeReasons, setAiAlternativeReasons] = useState({});
  const [aiAlternativeLoading, setAiAlternativeLoading] = useState(false);

  useEffect(() => {

    try {

      localStorage.setItem("lifelens-history", JSON.stringify(history));

    } catch {

      // History remains available during this session if storage is unavailable.

    }

  }, [history]);

  function navigate(nextPage) {

    setPage(nextPage);

    setError("");

    setNotice("");

    window.scrollTo({ top: 0, behavior: "smooth" });

  }

  async function searchProducts(event, searchTerm = query) {

    event?.preventDefault();

    const term = searchTerm.trim();

    if (!term) {

      setError("Enter a product name or brand to search.");

      return;

    }

    setLoading(true);

    setError("");

    setNotice("");

    setQuery(term);

    try {

      const response = await fetch(

        `${API}/api/products?q=${encodeURIComponent(term)}&limit=30`

      );

      const data = await readResponse(response);

      setProducts(data.products || []);

      setSearchCount(data.total_products_loaded || 0);

      setSelectedProduct(null);

      setAnalysis(null);

      setNotice(

        `${data.count || 0} matching products found from ${

          data.total_products_loaded || 0

        } local dataset records.`

      );

      navigate("search");

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }

  async function analyzeProduct(product) {

    if (!product?.name) return;

    setLoading(true);

    setError("");

    setNotice("");

    setSelectedProduct(product);

    setAnalysis(null);

    try {

      const response = await fetch(`${API}/api/products/analyze`, {

        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify({

          product_name: product.name,
          barcode: product.barcode || null,
          age: 25,
          dietary_preferences: preferences,
          

        }),

      });

      const data = await readResponse(response);

      setSelectedProduct(product);

      setAnalysis(data);

      setHistory((previous) => {

        const entry = {

          name: data.name || product.name,

          brand: data.brand || product.brand || "",

          viewedAt: new Date().toLocaleString(),

        };

        return [

          entry,

          ...previous.filter(

            (item) => item.name.toLowerCase() !== entry.name.toLowerCase()

          ),

        ].slice(0, 30);

      });

      navigate("details");

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }

  async function scanLabel(event) {

    event.preventDefault();

    if (!image) {

      setError("Choose a JPG, PNG, or WEBP image first.");

      return;

    }

    setLoading(true);

    setError("");

    setNotice("");

    setOcrResult(null);

    setScanIngredients([]);

    try {

      const formData = new FormData();

      formData.append("file", image);

      const response = await fetch(`${API}/api/ocr/extract`, {

        method: "POST",

        body: formData,

      });

      const data = await readResponse(response);

      setOcrResult(data);

      setEditedText(

        data.ingredient_section || data.extracted_text || ""

      );

      setScanIngredients(data.extracted_ingredients || []);

      setNotice(data.message || "Label scan completed.");

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }

  async function extractEditedIngredients() {

    if (!editedText.trim()) {

      setError("Enter or scan an ingredient list first.");

      return;

    }

    setLoading(true);

    setError("");

    setNotice("");

    try {

      const response = await fetch(`${API}/api/ingredients/extract`, {

        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify({ text: editedText }),

      });

      const data = await readResponse(response);

      setScanIngredients(data.ingredients || []);

      setNotice(`${data.count || 0} ingredients recognised.`);

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }

  function toggleCompare(product) {

    setCompareItems((previous) => {

      const exists = previous.some(

        (item) => item.name === product.name

      );

      if (exists) {

        return previous.filter((item) => item.name !== product.name);

      }

      if (previous.length >= 3) {

        setError("Compare up to three products at a time.");

        return previous;

      }

      setError("");

      setNotice("");

      return [...previous, product];

    });

  }

  function togglePreference(value) {

    setPreferences((previous) =>

      previous.includes(value)

        ? previous.filter((item) => item !== value)

        : [...previous, value]

    );

  }

 
  const displayProduct = analysis
  ? { ...selectedProduct, ...analysis, image_url: analysis.image_url || selectedProduct?.image_url }
  : selectedProduct;
  const ingredientsText =

    analysis?.ingredients_text || selectedProduct?.ingredients_text ||
    (editedText && scanIngredients.length ? editedText : "");

  const baseExplanationCards = getExplanations(ingredientsText);
  
  const unknownIngredients = baseExplanationCards
  .map((item) => item.sourceIngredient)
  .filter(Boolean);
  const explanationCards = baseExplanationCards.map((item) =>
  aiExplanations[ingredientKey(item.sourceIngredient)]
    ? { ...item, ...aiExplanations[ingredientKey(item.sourceIngredient)] }
    : item
);

useEffect(() => {
  let cancelled = false;

  async function requestSummary(kind, facts) {
    const response = await fetch(`${API}/api/ai/summary`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind, facts }),
    });
    const data = await readResponse(response);
    return data.summary || "";
  }

  if (page === "details" && analysis) {
    setAiPageSummary("");
    setAiNutritionSummary("");
    setAiDietarySummary("");
    setAiDetailSummaryLoading(true);
    const nutritionFacts = {
      product: analysis.name,
      nutrition_per_100g: analysis.nutrition_per_100g || {},
      nutrition_flags: analysis.nutrition_flags || [],
    };
    const dietaryFacts = {
      product: analysis.name,
      selected_preferences: preferences,
      preference_warnings: analysis.preference_warnings || [],
      matched_ingredients: analysis.extracted_ingredients || [],
      allergen_information: analysis.allergens || analysis.allergens_from_ingredients || [],
    };
    Promise.all([
      requestSummary("nutrition", nutritionFacts),
      requestSummary("dietary", dietaryFacts),
    ]).then(([nutrition, dietary]) => {
      if (!cancelled) {
        setAiNutritionSummary(nutrition);
        setAiDietarySummary(dietary);
      }
    }).catch(() => {
      if (!cancelled) {
        setAiNutritionSummary("");
        setAiDietarySummary("");
      }
    }).finally(() => {
      if (!cancelled) setAiDetailSummaryLoading(false);
    });
    return () => { cancelled = true; };
  }

  if (page === "alternatives" && analysis) {
    setAiPageSummary("");
    setAiAlternativeReasons({});
    const alternatives = analysis.healthier_alternatives || [];
    if (!alternatives.length) {
      setAiAlternativeLoading(false);
      return () => { cancelled = true; };
    }
    setAiAlternativeLoading(true);
    Promise.all(alternatives.map(async (item) => {
      const summary = await requestSummary("alternative_reason", {
        current_product: {
          name: analysis.name,
          nutrition_per_100g: analysis.nutrition_per_100g || {},
        },
        alternative: {
          name: item.name,
          reason: item.reason || "",
          nutrition_per_100g: {
            sugars_100g: item.sugars_100g,
            salt_100g: item.salt_100g,
            saturated_fat_100g: item.saturated_fat_100g,
            fat_100g: item.fat_100g,
            energy_kcal_100g: item.energy_kcal_100g,
          },
        },
      }).then((summary) => [item.name, summary]);
    })).then((entries) => {
      if (!cancelled) setAiAlternativeReasons(Object.fromEntries(entries));
    }).catch(() => {
      if (!cancelled) setAiAlternativeReasons({});
    }).finally(() => {
      if (!cancelled) setAiAlternativeLoading(false);
    });
    return () => { cancelled = true; };
  }

  let kind = null;
  let facts = null;
  if (page === "compare" && compareItems.length >= 2) {
    kind = "comparison";
    facts = { products: compareItems.map((item) => ({
      name: item.name, brand: item.brand || null,
      nutrition_per_100g: item.nutrition_per_100g || {},
    })) };
  }
  setAiNutritionSummary("");
  setAiDietarySummary("");
  setAiAlternativeReasons({});
  setAiDetailSummaryLoading(false);
  setAiAlternativeLoading(false);
  if (!kind || !facts) {
    setAiPageSummary("");
    setAiPageSummaryLoading(false);
    return () => { cancelled = true; };
  }
  setAiPageSummary("");
  setAiPageSummaryLoading(true);
  requestSummary(kind, facts).then((summary) => {
    if (!cancelled) setAiPageSummary(summary);
  }).catch(() => {
    if (!cancelled) setAiPageSummary("");
  }).finally(() => {
    if (!cancelled) setAiPageSummaryLoading(false);
  });
  return () => { cancelled = true; };
}, [page, compareItems, analysis, preferences]);

useEffect(() => {
  const missing = unknownIngredients.filter(
    (ingredient) => !aiExplanations[ingredientKey(ingredient)]
  );

  if (!missing.length) return;

  let cancelled = false;

  async function loadAIExplanations() {
    setAiExplanationLoading(true);

    try {
      for (let i = 0; i < missing.length; i += 3) {
        const batch = missing.slice(i, i + 3);

        const response = await fetch(`${API}/api/ingredients/explain`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ingredients: batch }),
        });

        const data = await readResponse(response);

        if (cancelled) return;

        const updates = {};

        (data.explanations || []).forEach((item) => {
          const key = ingredientKey(item.sourceIngredient);

          if (key && item.source === "local_ai") {
            updates[key] = item;
          }
        });

        setAiExplanations((previous) => ({
          ...previous,
          ...updates,
        }));
      }
    } catch (err) {
      console.error("LifeLens AI error:", err);
    } finally {
      if (!cancelled) setAiExplanationLoading(false);
    }
  }

  loadAIExplanations();

  return () => {
    cancelled = true;
  };
}, [ingredientsText]);
  const alternatives = analysis?.healthier_alternatives || [];

  return (

    <div className="ll-app">

      <header className="ll-header">

        <button className="ll-brand" onClick={() => navigate("home")}>

          <span className="ll-brand-icon">L</span>

          <span>

            <strong>LifeLens AI</strong>

            <small>SMARTER FOOD CHOICES</small>

          </span>

        </button>

        {page !== "login" && page !== "register" && (
          <div className="ll-header-tools">
            <form className="ll-header-search" onSubmit={(event) => searchProducts(event)}>
              <span aria-hidden="true">⌕</span>
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search products, brands or ingredients..."
                aria-label="Search products"
              />
              <button type="submit" aria-label="Search">Search</button>
            </form>
            <div className="ll-header-user">
              <span className="ll-user-avatar">{(currentUser?.name || "U").slice(0, 1).toUpperCase()}</span>
              <span className="ll-user-name">{currentUser?.name || "Guest"}</span>
              {currentUser && (
                <button className="ll-logout" onClick={() => {
                  logout();
                  setCurrentUser(null);
                  navigate("login");
                }}>Logout</button>
              )}
            </div>
          </div>
        )}

      </header>

      <main className={`ll-main ll-page-${page}`}>
      
      {page === "login" && (
  <Login onNavigate={navigate} onSuccess={handleAuthSuccess} />
)}

{page === "register" && (
  <Register onNavigate={navigate} onSuccess={handleAuthSuccess} />
)}

        {page !== "login" && page !== "register" && (
          <div className="ll-layout">
            <aside className="ll-sidebar" aria-label="Main navigation">
              <div className="ll-sidebar-label">WORKSPACE</div>
              {[
                ["home", "⌂", "Home"],
                ["search", "⌕", "Search products"],
                ["scan", "▣", "Scan label"],
                ["details", "◇", "Product details"],
                ["ingredients", "✳", "Ingredients"],
                ["compare", "⇄", `Compare (${compareItems.length})`],
                ["alternatives", "❧", "Alternatives"],
                ["dashboard", "◷", "History"],
              ].map(([key, icon, label]) => (
                <button
                  key={key}
                  className={`ll-side-link ${page === key ? "is-active" : ""}`}
                  onClick={() => navigate(key)}
                >
                  <span className="ll-side-icon">{icon}</span>
                  <span>{label}</span>
                </button>
              ))}
              <div className="ll-sidebar-note">
                <span>✦</span>
                <strong>Smarter food choices</strong>
                <small>Understand every label with LifeLens AI.</small>
              </div>
            </aside>
            <div className="ll-content">

        {error && (

          <div className="ll-alert ll-error" role="alert">

            {error}

            <button onClick={() => setError("")}>Dismiss</button>

          </div>

        )}

        {notice && (

          <div className="ll-alert ll-success" role="status">

            {notice}

            <button onClick={() => setNotice("")}>Dismiss</button>

          </div>

        )}

      


        {page === "home" && (

          <>

            <section className="ll-hero">

              <div className="ll-hero-copy">
              <span className="ll-eyebrow">YOUR PERSONAL FOOD EXPLORER</span>

              <h1>

                Understand your food.

                <br />

                Make smarter choices.

              </h1>

              <p>

                Search packaged foods, scan ingredient labels, compare

                available nutrition, and explore age-aware food information.

              </p>

              <form

                className="ll-searchbar"

                onSubmit={(event) => searchProducts(event)}

              >

                <input

                  value={query}

                  onChange={(event) => setQuery(event.target.value)}

                  placeholder="Search any packaged food — biscuits, chips, noodles, drinks..."

                  aria-label="Search packaged food"

                />

                <button className="ll-primary" disabled={loading}>

                  {loading ? "Searching..." : "Search products →"}

                </button>

              </form>

              <div className="ll-tags">

                <span>Ingredient explanations</span>

                <span>Product comparison</span>

                <span>Food-label OCR</span>

                <span>Age-aware screening</span>

              </div>
              </div>

              <div className="ll-hero-visual" aria-label="Packaged food and nutrition illustration">
                <div className="ll-hero-orbit"></div>
                <div className="ll-package ll-package-cereal">
                  <span className="ll-package-top">WHOLE GRAIN</span>
                  <strong>CEREAL</strong>
                  <small>Crunchy breakfast</small>
                  <span className="ll-package-food">◉ ◉ ◉</span>
                </div>
                <div className="ll-package ll-package-chips">
                  <span>CRISPY</span>
                  <strong>CHIPS</strong>
                  <small>Potato snack</small>
                </div>
                <div className="ll-nutrition-lens">
                  <div className="ll-lens-title">Nutrition Facts</div>
                  <small>Per 100 g</small>
                  <span>Energy <b>458 kcal</b></span>
                  <span>Total fat <b>16.8 g</b></span>
                  <span>Sugars <b>24.5 g</b></span>
                  <span>Salt <b>0.8 g</b></span>
                </div>
                <span className="ll-hero-leaf leaf-one">✦</span>
                <span className="ll-hero-leaf leaf-two">✧</span>
              </div>

            </section>
            <section className="ll-profile">
  <h2>Your dietary preferences</h2>
  <p>Select the preferences you want LifeLens to consider.</p>

  <fieldset className="ll-preferences">
    {PREFERENCES.map((preference) => (
      <label key={preference}>
        <input
          type="checkbox"
          checked={preferences.includes(preference)}
          onChange={() => togglePreference(preference)}
        />
        {preference}
      </label>
    ))}
  </fieldset>
</section>

            <section className="ll-section">

              <div className="ll-section-heading">

                <div>

                  <span className="ll-eyebrow">EXPLORE</span>

                  <h2>What would you like to do?</h2>

                </div>

              </div>

              <div className="ll-feature-grid">

                {[

                  ["Search products", "Find packaged foods by name or brand.", "search"],

                  ["Scan food labels", "Upload a label image and extract its text.", "scan"],

                  ["Understand ingredients", "Read plain-language ingredient explanations.", "ingredients"],

                  ["Compare products", "Review nutrition values side by side.", "compare"],

                  ["Healthier alternatives", "Explore available lower-sugar comparisons.", "alternatives"],

                  ["Your history", "Revisit products analysed in this session.", "dashboard"],

                ].map(([title, description, target]) => (

                  <button

                    className="ll-feature"

                    key={target}

                    onClick={() => navigate(target)}

                  >

                    <span className="ll-feature-mark">↗</span>

                    <h3>{title}</h3>

                    <p>{description}</p>

                    <span className="ll-feature-link">Open feature →</span>

                  </button>

                ))}

              </div>

            </section>

          </>

        )}

        {page === "search" && (

          <section className="ll-section ll-panel">

            <span className="ll-eyebrow">PRODUCT DISCOVERY</span>

            <h1>Find a packaged food</h1>

            <form

              className="ll-searchbar"

              onSubmit={(event) => searchProducts(event)}

            >

              <input

                value={query}

                onChange={(event) => setQuery(event.target.value)}

                placeholder="Search any packaged food, brand, or product..."

                aria-label="Product name or brand"

              />

              <button className="ll-primary" disabled={loading}>

                {loading ? "Searching..." : "Search"}

              </button>

            </form>

            <p className="ll-muted">

              {products.length} results displayed. Dataset records loaded:{" "}

              {searchCount}.

            </p>

            <div className="ll-product-grid">

              {products.map((product, index) => (

                <article

                  className="ll-product-card"

                  key={product.barcode || `${product.name}-${index}`}

                >

                  <ProductImage product={product} />

                  <h3>{product.name}</h3>

                  <p className="ll-brand-name">

                    {product.brand || "Brand not listed"}

                  </p>

                  <p className="ll-product-description">

                    {product.ingredients_text ||

                      "Ingredient information unavailable."}

                  </p>

                  <div className="ll-card-nutrition">

                    <span>Sugars / 100 g</span>

                    <strong>

                      {nutrientValue(product.nutrition_per_100g, "sugars_100g", "g")}

                    </strong>
                    {isEstimated(product.nutrition_estimates, "sugars_100g") && (
  <small className="ll-estimated-label">Estimated</small>
)}

                  </div>

                  <div className="ll-card-actions">

                    <button

                      className="ll-primary"

                      onClick={() => analyzeProduct(product)}

                      disabled={loading}

                    >

                      View details

                    </button>

                    <button

                      className="ll-secondary"

                      onClick={() => toggleCompare(product)}

                    >

                      {compareItems.some((item) => item.name === product.name)

                        ? "Remove compare"

                        : "Add to compare"}

                    </button>

                  </div>

                </article>

              ))}

            </div>

            {products.length === 0 && (

              <p className="ll-empty">

                Search for a product to view matching records from the local

                dataset.

              </p>

            )}

          </section>

        )}

        {page === "details" && (

          <section className="ll-section ll-panel">

            <span className="ll-eyebrow">PRODUCT DETAILS</span>

            {displayProduct ? (

              <>

                <div className="ll-detail-product-layout">
                  <aside className="ll-detail-product-card">
                    <ProductImage product={displayProduct} />
                    <h2>{displayProduct.name}</h2>
                    <p>{displayProduct.brand || "Brand not listed"}</p>
                    <span className="ll-detail-category">Packaged food product</span>
                  </aside>
                  <div className="ll-detail-main">
                    <div className="ll-detail-tabs" aria-label="Product analysis sections">
                      <button className="active" onClick={() => navigate("details")}>Overview</button>
                      <button onClick={() => navigate("ingredients")}>Ingredients</button>
                      <button onClick={() => navigate("details")}>Nutrition</button>
                      <button onClick={() => navigate("alternatives")}>Alternatives</button>
                      <button onClick={() => navigate("compare")}>Compare</button>
                    </div>
                    <div className="ll-detail-heading">

                  <div>

                    <h1>{displayProduct.name}</h1>

                    <p>{displayProduct.brand || "Brand not listed"}</p>

                  </div>

                  

                </div>

                {!analysis && (

                  <button

                    className="ll-primary"

                    onClick={() => analyzeProduct(displayProduct)}

                    disabled={loading}

                  >

                    {loading ? "Analysing..." : "Analyse with my profile"}

                  </button>

                )}

                <h2>Nutrition per 100 g</h2>

                <div className="ll-nutrition-grid">

                  {NUTRIENTS.map(([label, key, unit]) => (

                    <article className="ll-nutrient" key={key}>

                      <span>{label}</span>

                      <strong>

                        
                        {nutrientValue(analysis?.nutrition_per_100g, key, unit)}

{isEstimated(analysis?.nutrition_estimates, key) && (
  <small className="ll-estimated-label">Estimated</small>
)}
                      </strong>

                    </article>

                  ))}

                </div>

                
                <p className="ll-muted">
  Values marked "Estimated" are calculated using category or
  global median values. They are estimates, not verified
  package-label values. Missing values are not assumed to be zero.
</p>

                <h2>Ingredient list</h2>

                <p className="ll-ingredient-text">

                  {analysis?.ingredients_text ||

                    displayProduct.ingredients_text ||

                    "Ingredient text is not available for this product."}

                </p>

                <h2>Extracted ingredients</h2>

                <div className="ll-chip-list">

                  {(analysis?.extracted_ingredients || getIngredients(ingredientsText)).map(

                    (ingredient, index) => (

                      <span className="ll-chip" key={`${ingredient}-${index}`}>

                        {ingredient}

                      </span>

                    )

                  )}

                </div>

                <h2>Nutrition screening</h2>

                <div className="ll-ai-explanation" aria-live="polite">
                  <strong>What this means for you</strong>
                  <p>
                    {aiDetailSummaryLoading
                      ? "LifeLens is putting your nutrition information into simple words…"
                      : aiNutritionSummary || "A clear explanation is not available right now. You can still review the nutrition values above."}
                  </p>
                </div>

                <h2>Dietary preference warnings</h2>

                <div className="ll-ai-explanation" aria-live="polite">
                  <strong>How this fits your preferences</strong>
                  <p>
                    {aiDetailSummaryLoading
                      ? "LifeLens is checking the ingredient information against your preferences…"
                      : aiDietarySummary || "A preference explanation is not available right now. Please check the ingredients and package label."}
                  </p>
                </div>

               

                <div className="ll-card-actions">

                  <button

                    className="ll-primary"

                    onClick={() => navigate("ingredients")}

                  >

                    Explain ingredients

                  </button>

                  <button

                    className="ll-secondary"

                    onClick={() => navigate("alternatives")}

                  >

                    View alternatives

                  </button>

                  <button

                    className="ll-secondary"

                    onClick={() => {

                      toggleCompare(displayProduct);

                      navigate("compare");

                    }}

                  >

                    Compare product

                  </button>

                </div>

                <p className="ll-disclaimer">

                  {analysis?.disclaimer ||

                    "Informational screening only. Verify the original package label."}

                </p>
                    </div>
                  </div>

              </>

            ) : (

              <div className="ll-empty">

                <h2>No product selected</h2>

                <p>Search for a product and open its details first.</p>

                <button className="ll-primary" onClick={() => navigate("search")}>

                  Search products

                </button>

              </div>

            )}

          </section>

        )}

        {page === "ingredients" && (

          <section className="ll-section ll-panel">

            <span className="ll-eyebrow">INGREDIENT EXPLANATION</span>

            <h1>Understand what ingredients mean</h1>

            <p>
              LifeLens uses its built-in guide first and requests a local AI
              explanation for ingredients not covered by the guide. These are
              informational explanations, not medical or allergy assessments.
            </p>
            {aiExplanationLoading && (
              <p className="ll-notice">Generating explanations for unfamiliar ingredients…</p>
            )}

            {ingredientsText ? (

              <>

                <h2>Ingredient list</h2>

                <p className="ll-ingredient-text">{ingredientsText}</p>

                <h2>Ingredient explanations</h2>

                <div className="ll-explanation-grid">

                  {explanationCards.map((item) => (

                    <article className="ll-explanation" key={`${item.id}-${item.sourceIngredient}`}>

                      <span className="ll-profile-badge">{item.category}</span>
                      {item.source === "local_ai" && (
                        <span className="ll-profile-badge">Local AI explanation</span>
                      )}

                      <h3>{item.sourceIngredient}</h3>

                      <p><strong>What it is:</strong> {item.what}</p>

                      <p><strong>Why it is used:</strong> {item.why}</p>

                      <p><strong>What to know:</strong> {item.note}</p>

                    </article>

                  ))}

                </div>

                {explanationCards.length === 0 && (

                  <p className="ll-empty">

                    No matching explanations were found. Select another

                    product or scan a label.

                  </p>

                )}

              </>

            ) : (

              <div className="ll-empty">

                <p>

                  Select a product with ingredient information, or scan a

                  packaged-food label first.

                </p>

                <button className="ll-primary" onClick={() => navigate("scan")}>

                  Scan label

                </button>

              </div>

            )}

          </section>

        )}

        {page === "compare" && (

          <section className="ll-section ll-panel">

            <span className="ll-eyebrow">PRODUCT COMPARISON</span>

            <h1>Compare products side by side</h1>

            <p>

              Choose up to three products from search results. Values are

              compared only when the dataset provides them.

            </p>

            {compareItems.length > 0 ? (

              <>

                <div className="ll-table-wrap">

                  <table className="ll-compare-table">

                    <thead>

                      <tr>

                        <th>Nutrition per 100 g</th>

                        {compareItems.map((product) => (

                          <th key={product.name}>

                            {product.name}

                            <button

                              className="ll-remove"

                              onClick={() => toggleCompare(product)}

                            >

                              Remove

                            </button>

                          </th>

                        ))}

                      </tr>

                    </thead>

                    <tbody>

                      {NUTRIENTS.map(([label, key, unit]) => (

                        <tr key={key}>

                          <th>{label}</th>

                          {compareItems.map((product) => (

                           
                            <td key={product.name}>
  {nutrientValue(product.nutrition_per_100g, key, unit)}
  {isEstimated(product.nutrition_estimates, key) && (
    <small className="ll-estimated-label">Estimated</small>
  )}
</td>

                          ))}

                        </tr>

                      ))}

                      <tr>

                        <th>Brand</th>

                        {compareItems.map((product) => (

                          <td key={product.name}>

                            {product.brand || "Not available"}

                          </td>

                        ))}

                      </tr>

                    </tbody>

                  </table>

                </div>

                {(aiPageSummaryLoading || aiPageSummary) && (
                  <div className="ll-ai-explanation" aria-live="polite" style={{ margin: "18px 0", padding: "16px 18px", border: "1px solid #d9e2dc", borderRadius: 14, background: "#f7faf8" }}>
                    <strong>LifeLens comparison</strong>
                    <p>{aiPageSummaryLoading ? "Putting the comparison into simple words…" : aiPageSummary}</p>
                    
                  </div>
                )}

                <p className="ll-muted">

                  These are dataset comparisons, not a complete assessment of

                  which food is healthiest.

                </p>

              </>

            ) : (

              <div className="ll-empty">

                <p>No products selected for comparison yet.</p>

                <button className="ll-primary" onClick={() => navigate("search")}>

                  Find products to compare

                </button>

              </div>

            )}

          </section>

        )}

        {page === "alternatives" && (
          <section className="ll-section ll-panel ll-alt-section">
            <span className="ll-eyebrow">PERSONALISED DISCOVERY</span>
            <h1>Possible Healthier Alternatives</h1>
            <p>
              Alternatives are ranked using available nutrition values per 100 g.
              Lower values are shown for the factors used by the recommendation model.
            </p>

            {analysis ? (
              <>
                <div className="ll-alt-current">
                  <div>
                    <span className="ll-eyebrow">CURRENT PRODUCT</span>
                    <h2>{analysis.name}</h2>
                    <p>{analysis.brand || "Brand not listed"}</p>
                  </div>
                  <div className="ll-alt-current-grid">
                    {[
                      ["Sugar", "sugars_100g", "g"],
                      ["Salt", "salt_100g", "g"],
                      ["Saturated fat", "saturated_fat_100g", "g"],
                      ["Total fat", "fat_100g", "g"],
                      ["Energy", "energy_kcal_100g", "kcal"],
                    ].map(([label, key, unit]) => (
                      <div className="ll-alt-stat" key={key}>
                        <span>{label}</span>
                        <strong>{nutrientValue(analysis.nutrition_per_100g, key, unit)}</strong>
                        <small>per 100 g</small>
                      </div>
                    ))}
                  </div>
                </div>

                {(aiPageSummaryLoading || aiPageSummary) && (
                  <div className="ll-ai-explanation" aria-live="polite" style={{ margin: "18px 0", padding: "16px 18px", border: "1px solid #d9e2dc", borderRadius: 14, background: "#f7faf8" }}>
                    <strong>LifeLens explanation</strong>
                    <p>{aiPageSummaryLoading ? "Explaining why these options differ…" : aiPageSummary}</p>
                    
                  </div>
                )}

                <div className="ll-alt-heading">
                  <div>
                    <span className="ll-eyebrow">TOP MATCHES</span>
                    <h2>Recommended alternatives</h2>
                  </div>
                  <span className="ll-profile-badge">{alternatives.length} products</span>
                </div>

                {alternatives.length > 0 ? (
                  <div className="ll-alt-grid">
                    {alternatives.map((item, index) => (
                      <article className="ll-alt-card" key={`${item.name}-${item.brand || "unknown"}-${index}`}>
                        <div className="ll-alt-card-top">
                          <span className="ll-profile-badge">Rank {index + 1}</span>
                        </div>
                        <ProductImage product={item} />
                        <h3>{item.name}</h3>
                        <p className="ll-alt-brand">{item.brand || "Brand not listed"}</p>

                        <div className="ll-alt-table-wrap">
                          <table className="ll-alt-table">
                            <thead>
                              <tr>
                                <th>Nutrition / 100 g</th>
                                <th>Current</th>
                                <th>Alternative</th>
                                <th>Difference</th>
                              </tr>
                            </thead>
                            <tbody>
                              {[
                                ["Sugar", "sugars_100g", "g"],
                                ["Salt", "salt_100g", "g"],
                                ["Saturated fat", "saturated_fat_100g", "g"],
                                ["Total fat", "fat_100g", "g"],
                                ["Energy", "energy_kcal_100g", "kcal"],
                              ].map(([label, key, unit]) => {
                                const currentValue = analysis.nutrition_per_100g?.[key];
                                const alternativeValue = item?.[key];
                                const currentNumber = Number(currentValue);
                                const alternativeNumber = Number(alternativeValue);
                                const hasBoth =
                                  currentValue !== null && currentValue !== undefined && currentValue !== "" &&
                                  alternativeValue !== null && alternativeValue !== undefined && alternativeValue !== "" &&
                                  Number.isFinite(currentNumber) && Number.isFinite(alternativeNumber);
                                const difference = !hasBoth
                                  ? "Not comparable"
                                  : alternativeNumber < currentNumber
                                    ? "Lower"
                                    : alternativeNumber > currentNumber
                                      ? "Higher"
                                      : "Same";
                                const directionClass = !hasBoth
                                  ? "is-unknown"
                                  : alternativeNumber < currentNumber
                                    ? "is-lower"
                                    : alternativeNumber > currentNumber
                                      ? "is-higher"
                                      : "is-same";
                                return (
                                  <tr key={key}>
                                    <th>{label}</th>
                                    <td>{nutrientValue(analysis.nutrition_per_100g, key, unit)}</td>
                                    <td>{nutrientValue(item, key, unit)}</td>
                                    <td><span className={`ll-alt-difference ${directionClass}`}>{difference}</span></td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>

                        <div className="ll-alt-reason">
                          <strong>Why this may be a better option</strong>
                          <p>
                            {aiAlternativeReasons[item.name] ||
  buildAlternativeReason(analysis, item) ||
  "Nutrition differences are shown in the table above."}
                          </p>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <div className="ll-empty">
                    <p>{analysis.alternative_note || "No suitable alternatives with enough comparable nutrition data were found in this product category."}</p>
                  </div>
                )}

                <p className="ll-disclaimer">
                  {analysis.alternative_note ? `${analysis.alternative_note} ` : ""}
                  Values are based on the available product dataset and are not a medical
                  assessment or a guarantee that a product is healthier for every person.
                </p>
              </>
            ) : (
              <div className="ll-empty">
                <p>Analyse a product first to see nutrition-based alternatives.</p>
                <button className="ll-primary" onClick={() => navigate("search")}>
                  Select a product
                </button>
              </div>
            )}
          </section>
        )}

        {page === "scan" && (

          <section className="ll-section ll-panel">

            <span className="ll-eyebrow">FOOD-LABEL OCR</span>

            <h1>Scan a food label</h1>

            <p>

              Upload a clear photo of the ingredients or nutrition label.

              Review the recognised text before using it.

            </p>

            <form className="ll-scan-form" onSubmit={scanLabel}>

              <label className="ll-upload">

                <span className="ll-upload-icon">↑</span>

                <strong>{image ? image.name : "Choose a label image"}</strong>

                <span>JPG, PNG or WEBP · Maximum 10 MB</span>

                <input

                  type="file"

                  accept="image/jpeg,image/png,image/webp"

                  onChange={(event) => {

                    const file = event.target.files?.[0];

                    if (!file) return;

                    if (file.size > 10 * 1024 * 1024) {

                      setError("The image must be 10 MB or smaller.");

                      setImage(null);

                      return;

                    }

                    setImage(file);

                    setError("");

                    setOcrResult(null);

                  }}

                />

              </label>

              {image && (

                <div className="ll-image-preview">

                  <img src={URL.createObjectURL(image)} alt="Selected food label" />

                  <button

                    type="button"

                    className="ll-secondary"

                    onClick={() => {

                      setImage(null);

                      setOcrResult(null);

                      setEditedText("");

                      setScanIngredients([]);

                    }}

                  >

                    Remove image

                  </button>

                </div>

              )}

              <button className="ll-primary" disabled={loading || !image}>

                {loading ? "Scanning label..." : "Scan food label →"}

              </button>

            </form>

<div className="ll-camera-section">
  <h2>Or scan using your camera</h2>

  <CameraScanner
    onScanComplete={(data) => {
      setOcrResult(data);
      setEditedText(
        data.ingredient_section || data.extracted_text || ""
      );
      setScanIngredients(data.extracted_ingredients || []);
      setNotice(data.message || "Camera scan completed.");
      setError("");
    }}
  />
</div>

            {ocrResult && (

              <div className="ll-scan-results">

                <h2>Extracted label text</h2>

                <textarea

                  className="ll-textarea"

                  rows={10}

                  value={editedText}

                  onChange={(event) => setEditedText(event.target.value)}

                  aria-label="Review or edit extracted ingredient text"

                />

                <p className="ll-muted">

                  Review or edit the text before extraction. OCR may confuse

                  words, numbers and columns on a label.

                </p>

                <button

                  className="ll-primary"

                  onClick={extractEditedIngredients}

                  disabled={loading}

                >

                  {loading ? "Extracting..." : "Extract ingredients →"}

                </button>

                <h2>Recognised ingredients</h2>

                <div className="ll-chip-list">

                  {scanIngredients.map((ingredient, index) => (

                    <span className="ll-chip" key={`${ingredient}-${index}`}>

                      {ingredient}

                    </span>

                  ))}

                </div>

                <button

                  className="ll-secondary"

                  onClick={() => {

                    setSelectedProduct({

                      name: image?.name || "Scanned food label",

                      brand: "",

                      ingredients_text: editedText,

                    });

                    setAnalysis(null);

                    navigate("ingredients");

                  }}

                >

                  Explain recognised ingredients

                </button>

              </div>

            )}

          </section>

        )}

        {page === "dashboard" && (

          <section className="ll-section ll-panel">

            <span className="ll-eyebrow">YOUR DASHBOARD</span>

            <h1>Your recent activity</h1>

            <p>

              This prototype stores recent product names in this browser.

              It does not include account login or cloud synchronisation.

            </p>

            <div className="ll-stats">

              <article>

                <strong>{history.length}</strong>

                <span>Products viewed</span>

              </article>

              <article>

                <strong>{compareItems.length}</strong>

                <span>Products selected to compare</span>

              </article>

              <article>

                <strong>{preferences.length}</strong>

                <span>Dietary preferences</span>

              </article>

            </div>

            <h2>Recent products</h2>

            {history.length > 0 ? (

              <div className="ll-history-list">

                {history.map((item, index) => (

                  <article

                    className="ll-history-item"

                    key={`${item.name}-${index}`}

                  >

                    <div>

                      <h3>{item.name}</h3>

                      <p>{item.brand || "Brand not listed"}</p>

                      <span>{item.viewedAt}</span>

                    </div>

                    <button

                      className="ll-secondary"

                      onClick={() => searchProducts(null, item.name)}

                    >

                      Find again

                    </button>

                  </article>

                ))}

              </div>

            ) : (

              <p className="ll-empty">

                Products you analyse will appear here.

              </p>

            )}

            <button

              className="ll-secondary"

              onClick={() => {

                setHistory([]);

                setNotice("Local browsing history cleared.");

              }}

            >

              Clear history

            </button>

          </section>

        )}

        <footer className="ll-footer">

          <span>LifeLens AI · MCA Major Project</span>

          <span>

            Informational screening only. OCR can be inaccurate. Verify

            packaging; this is not medical advice.

          </span>

        </footer>

            </div>
          </div>
        )}
      </main>

    </div>

  );

}
