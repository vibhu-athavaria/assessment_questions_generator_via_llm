# Perplexity Pro API Integration - Changes Summary

## Overview

The question generation system has been updated to use **Perplexity Pro API** instead of Anthropic Claude API. This provides significant benefits:

✅ **Web Search Integration** - Questions backed by current, accurate sources
✅ **Source Citations** - Every question includes references to reliable educational resources
✅ **Real-time Information** - Access to current curriculum standards and educational materials
✅ **Fact Verification** - Questions verified against authoritative sources

---

## Key Changes Made

### 1. **API Client Update**

**Before (Anthropic):**
```python
import anthropic
self.client = anthropic.Anthropic(api_key=anthropic_api_key)
```

**After (Perplexity):**
```python
from openai import OpenAI
self.client = OpenAI(
    api_key=perplexity_api_key,
    base_url="https://api.perplexity.ai"
)
```

### 2. **Model Selection**

Now uses Perplexity's **sonar-pro** model which includes web search capabilities:

```python
response = self.client.chat.completions.create(
    model="sonar-pro",  # Perplexity Pro with search
    messages=[...],
    temperature=0.7,
    max_tokens=2000,
)
```

### 3. **Enhanced Question Structure**

Added **sources** field to track citations and references:

```python
@dataclass
class Question:
    # ... existing fields ...
    sources: List[Dict[str, str]] = None  # NEW: Source citations
```

Example source structure:
```json
{
  "sources": [
    {
      "url": "https://www.example.com/resource",
      "type": "citation"
    },
    {
      "description": "Common Core State Standards for Mathematics",
      "type": "reference"
    }
  ]
}
```

### 4. **Updated Prompt**

The generation prompt now emphasizes:
- Searching for current, accurate information
- Using reliable educational sources
- Verifying facts from authoritative resources
- Citing sources when relevant

Key prompt additions:
```
IMPORTANT: Search for current, accurate information from educational sources, 
textbooks, curriculum standards, and academic resources to ensure the question 
content is factually correct and aligned with current educational standards.
```

### 5. **Source Extraction**

The system now extracts and stores sources from Perplexity responses:

```python
# Extract citations from Perplexity response
sources = []
if hasattr(response.choices[0].message, 'citations'):
    citations = response.choices[0].message.citations
    if citations:
        sources = [
            {"url": citation, "type": "citation"}
            for citation in citations
        ]
```

### 6. **Database Schema Update**

Added `sources` column to questions table:

```sql
-- Sources and citations (from Perplexity)
sources JSONB DEFAULT '[]',
```

---

## Configuration Changes

### Environment Variables

**Old (.env):**
```bash
ANTHROPIC_API_KEY=sk-ant-xxxxx
```

**New (.env):**
```bash
PERPLEXITY_API_KEY=pplx-xxxxx
```

### Dependencies (requirements.txt)

**Old:**
```
anthropic==0.39.0
```

**New:**
```
openai==1.54.0
```

---

## Usage

### Getting Perplexity API Key

1. Visit [Perplexity API Console](https://www.perplexity.ai/settings/api)
2. Create an API key
3. Copy the key (starts with `pplx-`)

### Configuration

```bash
# Edit .env file
PERPLEXITY_API_KEY=pplx-your-key-here
```

### Running the System

No changes to the execution commands:

```bash
# Same as before
python run_workflow.py --setup-sample-data
```

---

## Benefits of Perplexity Integration

### 1. **Factual Accuracy**
Questions are generated with access to current educational resources, ensuring accuracy and alignment with modern curriculum standards.

### 2. **Source Attribution**
Each question can include references to authoritative sources, helpful for:
- Validating question accuracy
- Providing additional context to educators
- Supporting evidence-based assessment

### 3. **Current Information**
Access to up-to-date information, especially important for:
- Science topics (new discoveries)
- Current events in social studies
- Updated curriculum standards
- Modern pedagogical practices

### 4. **Quality Assurance**
Sources can be reviewed to ensure:
- Questions based on authoritative materials
- Content aligned with recognized standards
- Factual correctness verified

---

## Example Question with Sources

```json
{
  "question_text": "What is 7 × 8?",
  "question_type": "multiple_choice",
  "options": {
    "A": "54",
    "B": "56",
    "C": "63",
    "D": "64"
  },
  "correct_answer": "B",
  "difficulty_level": 1,
  "bloom_taxonomy_level": "Remember",
  "explanation": "7 × 8 = 56. This is a fundamental multiplication fact...",
  "sources": [
    {
      "description": "Common Core State Standards for Mathematics - Grade 3",
      "type": "reference"
    },
    {
      "url": "https://www.mathsisfun.com/tables.html",
      "type": "citation"
    }
  ]
}
```

---

## Source Types

The system tracks two types of sources:

### 1. **Citations** (type: "citation")
Direct URLs from Perplexity's web search results
```json
{
  "url": "https://example.com/resource",
  "type": "citation"
}
```

### 2. **References** (type: "reference")
Described sources from the question content
```json
{
  "description": "Common Core State Standards",
  "type": "reference"
}
```

---

## Validation

The validation script automatically checks for sources:

```bash
python validate_questions.py question_bank_*.json
```

Output will show:
- Questions with sources: X
- Questions without sources: Y
- Average sources per question: Z

---

## Cost Considerations

### Perplexity Pro Pricing (as of Feb 2025)
- **Sonar Pro**: ~$5 per 1M tokens
- Comparable to other premium models
- Additional value from web search integration

### Estimated Costs
- **285 questions**: ~430K tokens ≈ **$2.15**
- **1,000 questions**: ~1.5M tokens ≈ **$7.50**

*Note: Prices may vary; check current Perplexity pricing*

---

## Migration Guide

If you were using the Anthropic version:

### Step 1: Update Dependencies
```bash
pip uninstall anthropic
pip install -r requirements.txt
```

### Step 2: Update Environment
```bash
# Remove old key
# ANTHROPIC_API_KEY=...

# Add new key
PERPLEXITY_API_KEY=pplx-your-key-here
```

### Step 3: Update Database Schema
```bash
# Add sources column to existing questions table
psql educational_platform -c "
ALTER TABLE questions 
ADD COLUMN IF NOT EXISTS sources JSONB DEFAULT '[]';
"
```

### Step 4: Run as Normal
```bash
python run_workflow.py
```

---

## Backward Compatibility

The system maintains backward compatibility:
- ✅ All existing fields still present
- ✅ Sources field optional (defaults to empty array)
- ✅ Old questions without sources still valid
- ✅ Same JSON structure

---

## Advanced Features

### Customizing Source Requirements

Edit the prompt in `question_generator.py` to require specific sources:

```python
prompt = f"""
...
IMPORTANT: Search specifically for:
- Official curriculum standards (Common Core, state standards)
- Peer-reviewed educational research
- Textbook content from reputable publishers
- Government educational resources (.gov, .edu domains)
...
"""
```

### Filtering by Source Quality

Add validation to ensure high-quality sources:

```python
def validate_sources(sources):
    """Ensure sources are from reputable domains"""
    trusted_domains = ['.edu', '.gov', '.org']
    for source in sources:
        if 'url' in source:
            if not any(domain in source['url'] for domain in trusted_domains):
                return False
    return True
```

---

## Troubleshooting

### "PERPLEXITY_API_KEY not set"
- Ensure you've created `.env` from `env.example`
- Verify the key starts with `pplx-`
- Check the file is in the working directory

### No sources in generated questions
- Normal for some question types
- Perplexity may not find relevant sources
- Sources are optional; questions still valid

### API rate limits
- Perplexity Pro has generous rate limits
- System includes retry logic
- Errors logged if limits hit

---

## Future Enhancements

Potential improvements with Perplexity:

1. **Source Quality Scoring** - Rank questions by source authority
2. **Citation Requirements** - Require minimum number of sources
3. **Fact Checking** - Cross-reference answers with multiple sources
4. **Dynamic Updates** - Regenerate questions when sources update
5. **Source Diversity** - Ensure variety of source types

---

## Support

For Perplexity API issues:
- [Perplexity API Documentation](https://docs.perplexity.ai/)
- [Perplexity Support](https://www.perplexity.ai/support)

For system issues:
- See README.md
- Check QUICKSTART.md

---

**Version:** 2.0.0 (Perplexity Integration)  
**Last Updated:** February 2025  
**Migration Status:** Complete ✅

---

## Summary

The Perplexity integration enhances the question generation system with:
- ✅ Real-time web search
- ✅ Source citations
- ✅ Improved accuracy
- ✅ Better quality assurance
- ✅ Same easy workflow

**No changes needed to your existing workflow - just update the API key and go!**
