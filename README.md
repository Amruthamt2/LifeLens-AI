# LifeLens AI
### AI-Based Ingredient Extraction, Comparison and Healthier-Alternative Recommendation for Packaged Foods

LifeLens AI is an intelligent food-label analysis system designed to help users understand packaged-food ingredients, analyze nutritional information, and discover healthier product alternatives.

## Features

- **User Authentication:** Registration and login functionality.
- **Ingredient Extraction:** Extracts ingredients using a trained Conditional Random Field (CRF) machine learning model.
- **OCR-Based Scanning:** Reads ingredient labels from uploaded food images using RapidOCR.
- **Product Search:** Retrieves packaged-food information from an Open Food Facts India catalogue.
- **Nutrition Analysis:** Evaluates sugar, salt, saturated fat, total fat, and energy values.
- **Product Comparison:** Compares nutritional information between products.
- **Healthier Alternatives:** Recommends alternatives based on nutritional improvements within the same product category.
- **AI Ingredient Explanation:** Uses Ollama with Llama 3.2 (3B) to explain unfamiliar ingredients.
- **Scan History:** Stores users' previous food analysis records.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | Python, FastAPI |
| Machine Learning | CRF, python-crfsuite, scikit-learn |
| OCR | RapidOCR |
| AI | Ollama, Llama 3.2 (3B) |
| Database | PostgreSQL, SQLAlchemy |
| Product Data | Open Food Facts |

## Machine Learning

The ingredient extraction model is trained using an ingredient detection dataset with BIO tagging:

- O – Outside an ingredient
- B-ING – Beginning of an ingredient
- I-ING – Inside an ingredient

The trained model is stored in `ml/models/ingredient_crf.pkl`.

## Project Structure

```text
LifeLens-AI/
├── backend/
│   ├── auth/
│   ├── db/
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
├── ml/
│   ├── models/
│   ├── ingredient_extractor.py
│   └── train_crf.py
├── data/
│   └── raw/
├── collect_product_data.py
├── preprocess_product_data.py
├── enrich_nutrition_data.py
├── validate_dataset.py
├── package.json
└── .env.example
```

## Getting Started

### Prerequisites
- Python
- Node.js and npm
- PostgreSQL
- Ollama (for AI ingredient explanations)

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

Configure the required environment variables using the root `.env.example` file and your local database settings.

Run the backend:

```bash
uvicorn main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Configure the frontend API connection according to your local backend setup.

## Data Sources

- Open Food Facts: https://world.openfoodfacts.org/
- Ingredient detection dataset: Used for training the ingredient extraction model.

## Project Objective

LifeLens AI aims to make packaged-food labels easier to understand by combining machine learning, OCR, nutritional analysis, and AI-powered ingredient explanations.

---

**Project:** LifeLens AI  
**Domain:** Artificial Intelligence | Machine Learning | Food Technology  
**Developed as:** MCA Academic Project
