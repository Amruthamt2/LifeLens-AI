# LifeLens local AI ingredient explanations

LifeLens keeps its existing 34-entry explanation guide. Ingredients not covered by that guide are sent to a locally running Ollama model through the FastAPI endpoint `/api/ingredients/explain`.

## One-time local setup (no paid API)

1. Install Ollama for Windows from https://ollama.com/download.
2. Open Command Prompt or PowerShell and download the default model:

   ```powershell
   ollama pull llama3.2:3b
   ```

3. Make sure Ollama is running. Its local API normally listens at `http://127.0.0.1:11434`.
4. Start the LifeLens FastAPI backend as usual. The backend reads the root `.env` file through the existing database configuration. Optional settings:

   ```env
   OLLAMA_URL=http://127.0.0.1:11434/api/generate
   OLLAMA_MODEL=llama3.2:3b
   ```

5. Start the React frontend and open a product's ingredient explanation page, or scan a label and open its ingredient explanation page.

## Behaviour

- Existing built-in explanations are shown immediately.
- Terms missing from the guide are sent together in one local-model request.
- Returned explanations include category, what it is, why it is used, and what consumers should know.
- If Ollama is not running, the existing safe "Needs verification" fallback remains visible. No paid API is called.
- AI-generated explanations are informational and may be wrong. They are not medical, allergy, or food-safety assessments. Ambiguous ingredient names should remain unverified.

## Notes

- First model download requires an internet connection and disk space. After download, inference runs locally.
- Speed depends on available RAM/CPU/GPU. The 3B model is selected as a relatively small starting point; it is not guaranteed to run quickly on every computer.
- The model must be installed on the computer that runs the backend. It is not bundled into the project ZIP.
