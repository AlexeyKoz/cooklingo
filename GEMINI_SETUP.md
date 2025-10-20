# Google Gemini Integration Setup Guide

## Overview
CookLingo now supports Google Gemini API for AI-powered translations. Groq has been temporarily commented out.

## Getting Your Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated API key (starts with `AI...`)

## Configuration

### 1. Update your `.env` file:

```env
# Database Configuration
DATABASE_PATH=cooklingo.db

# Google Gemini Configuration (Active)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TEMPERATURE=0.3
GEMINI_MAX_TOKENS=2048

# Groq Configuration (Temporarily Commented Out)
# GROQ_API_KEY=your_groq_api_key_here
# GROQ_MODEL=llama-3.3-70b-versatile
# GROQ_TEMPERATURE=0.3
# GROQ_MAX_TOKENS=1000

# Brave Search Configuration
BRAVE_API_KEY=your_brave_api_key_here
BRAVE_MAX_RESULTS=10
BRAVE_SAFE_SEARCH=moderate

# Cache Configuration
CACHE_TTL_HOURS=4
CACHE_EMPTY_SEARCH_TTL_HOURS=1
CACHE_MAX_SIZE_MB=50

# Batch Processing
BATCH_SIZE=50
MAX_CONCURRENT_TRANSLATIONS=5
SEARCH_DELAY_MS=100

# Quality Settings
MIN_CONFIDENCE_FOR_SYNC=75
REQUIRE_VERIFICATION_FOR_BASIC=true

# Logging
LOG_LEVEL=INFO
LOG_FILE=cooklingo.log
```

### 2. Available Gemini Models (Updated for 2025):

- **`gemini-2.5-flash`** (Recommended - Latest, fast and efficient)
- `gemini-2.0-flash` (Previous version, still good)
- `gemini-2.5-pro` (More powerful but slower and more expensive)
- `gemini-pro-latest` (Latest stable Pro model)

**Note:** The old `gemini-1.5-flash` model has been deprecated. Use `gemini-2.5-flash` instead.

## Testing the Integration

Run a simple test:

```bash
python -m cooklingo.main translate "bake" --language ru
```

Or test batch translation:

```bash
python -m cooklingo.main batch-run -l ru -b 5
```

## Switching Back to Groq

To switch back to Groq in the future:

1. **Uncomment in `cooklingo/config.py`:**
   - Uncomment Groq configuration properties
   - Comment out Gemini configuration properties

2. **Uncomment in `cooklingo/services/__init__.py`:**
   - Uncomment: `from .groq_service import GroqService, get_groq_service`
   - Comment out: `from .gemini_service import GeminiService, get_gemini_service`

3. **Update `cooklingo/agents/translation_agent.py`:**
   - Change `from ..services import get_gemini_service` back to `get_groq_service`
   - Change `self.gemini = gemini_service or get_gemini_service()` back to `self.groq`
   - Update the translate call from `self.gemini.translate_term()` to `self.groq.translate_term()`

4. **Update `.env`:**
   - Uncomment `GROQ_API_KEY` and other Groq settings
   - Comment out `GEMINI_API_KEY` and other Gemini settings

## Benefits of Gemini

- **Free Tier:** More generous free tier compared to many alternatives
- **Speed:** `gemini-1.5-flash` is very fast
- **Quality:** High-quality translations especially for complex terms
- **JSON Mode:** Native JSON output support
- **Rate Limits:** 15 requests per minute (free tier)

## Troubleshooting

### Error: "Invalid API Key"
- Make sure your API key starts with `AI...`
- Verify the key is correctly copied to `.env`
- Check that the key hasn't expired

### Error: "Model not found"
- Use `gemini-2.5-flash` or `gemini-2.5-pro`
- Avoid deprecated models like `gemini-1.5-flash` or `gemini-pro` v1

### Error: "Response truncated (MAX_TOKENS)"
- **This means the response was cut off**
- Increase `GEMINI_MAX_TOKENS` in your `.env` file:
  ```env
  GEMINI_MAX_TOKENS=2048  # or higher: 4096
  ```
- Hebrew translations typically need more tokens (1500-2000)
- Russian translations typically need 800-1200 tokens

### Rate Limit Errors
- Reduce batch size: `--batch-size 3`
- Increase delay: `SEARCH_DELAY_MS=500` in `.env`
- Upgrade to paid tier for higher limits

## Cost Comparison (as of 2025)

**Gemini 1.5 Flash (Free Tier):**
- 15 requests per minute
- 1 million tokens per day
- FREE

**Gemini 1.5 Flash (Paid):**
- $0.075 per 1M input tokens
- $0.30 per 1M output tokens

**Groq (Free Tier):**
- Rate limits vary by model
- Limited free tier
- Sometimes deprecated models

## Next Steps

1. Get your Gemini API key
2. Update your `.env` file
3. Test with a small batch: `python -m cooklingo.main batch-run -l ru -b 3`
4. Monitor the success rate
5. Adjust `GEMINI_TEMPERATURE` and `GEMINI_MAX_TOKENS` as needed

