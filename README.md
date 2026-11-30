# AI Portfolio Builder (Streamlit)

Upload a resume, enter the job role you are applying for, paste the job description - a GenAI model builds a tailored portfolio (name, summary, skills, projects, experience, education) from the resume alone, scores it against the job description and gives a downloadable HTML page.

## Setup

1. Get a **free** Groq API key (no credit card): https://console.groq.com/keys
2. Copy `.env.example` to `.env` and paste the key after `GROQ_API_KEY=`.
3. Install and run:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   streamlit run app.py
   ```

## Choosing a GenAI provider (`AI_PROVIDER` in `.env`)

| Provider | Cost | Speed | Notes |
|---|---|---|---|
| `groq` (default) | Free tier | Very fast | Default model `llama-3.3-70b-versatile`; set `GROQ_MODEL=llama-3.1-8b-instant` for a higher daily limit |
| `gemini` | Free tier | Fast | Google AI Studio key |
| `ollama` | Free, offline | Slow on most laptops | Needs `ollama pull llama3.2` |

Free tiers have rate limits; if you see a rate-limit error wait a minute and retry. Model names change over time - check the provider's model list if one stops working.

## How it works

1. `app.py` - Streamlit interface (resume, role, job description).
2. `resume_parser.py` - extracts text from PDF / DOCX / TXT.
3. `portfolio_service.py` - sends resume + role + job description to the model, gets JSON back, removes any skill or contact detail that is not literally in the resume, then scores the result.
4. The app shows the preview, scores and suggestions, and offers an HTML download.

The job-match percentage is simple keyword overlap, not a trained model or a hiring prediction. Resume text is sent to the selected provider (Groq/Google) - do not use it with data you cannot share. Always review the generated text before publishing.

## Tests

```
pip install -r requirements.txt
pytest
```
