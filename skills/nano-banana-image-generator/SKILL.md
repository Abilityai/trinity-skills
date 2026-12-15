---
name: nano-banana-image-generator
description: Generate images using Google's Nano Banana 2 (Gemini 3.1 Flash Image). Use when creating infographics, diagrams, thumbnails, social media graphics, or any AI-generated images. Image output is billed by the vendor.
allowed-tools: Bash, Read, Write
category: visual-communication
requires:
  env: [GEMINI_API_KEY, GOOGLE_API_KEY]
  binaries: [python3]
metadata:
  version: "1.1.2"
  changelog:
    - "1.1.2: Re-read 2026-12-13. A private person's name and private style-guide path removed: brand styling now follows the caller's own guide, the dark style is an example; complexity limits are recommended, not mandatory. Facts corrected against the vendor's pricing page (read 2026-12-13): image output has no free tier, one dated price for the model and size the scripts use, no stale second price or Preview naming; what a no-billing error and a retired model ID mean. The two Python scripts send the key in the x-goog-api-key header instead of the URL. Same arguments, flags, output files and requires:"
    - "1.1.1: Fix — the runtime replaces every dollar-digit placeholder in a skill body with the words the skill was invoked with, so dollar-digit text here was rewritten on runs with arguments. Shell positionals are now ${0}/${1}, intended placeholders $ARGUMENTS[0], and prices are written in USD (library validator rule arg-substitution, 2026-10-10)"
    - "1.1: GA model ID gemini-3.1-flash-image across all three scripts (was the -preview ID; both resolve today, the GA one is the stable contract); generate_image.py is now the preferred entry point (proper JSON escaping + aspect ratio) and generate.sh is documented as the fallback that breaks on prompts containing double quotes; stale Gemini 2.5 header comments fixed. Folded back from a field copy's 2026-07-11 audit (library becomes the single source)"
    - "1.0: Promoted to trinity-skills library (2026-08-04)"
---

# Nano Banana Image Generator

Generate images using Google's Gemini 3.1 Flash Image model (model ID: `gemini-3.1-flash-image`, codename: Nano Banana 2).

Script paths below are relative to **this skill's directory**.

## Quick Start

**Preferred - Python script (handles JSON escaping, aspect ratio control):**
```bash
python3 scripts/generate_image.py "A red apple on white background" /tmp/apple.png
```

**Generate a 16:9 thumbnail:**
```bash
python3 scripts/generate_thumbnail.py "YouTube thumbnail showing AI agents" /tmp/thumb.png
```

**Bash fallback (breaks on prompts containing double quotes - prefer the Python script):**
```bash
OUTPUT_DIR=/tmp bash scripts/generate.sh "Sunset over mountains" sunset.png
```

## Scripts

| Script | Purpose | Output |
|--------|---------|--------|
| `scripts/generate_image.py` | **Preferred.** Python with aspect ratio control + proper JSON escaping | Configurable |
| `scripts/generate_thumbnail.py` | 16:9 thumbnails | 1344x768 PNG |
| `scripts/generate.sh` | Bash fallback (no escaping - fails on double quotes in prompts) | 1024x1024 PNG |

All three scripts call the same model: `gemini-3.1-flash-image`.

## Pricing & Limits

- **Cost**: USD 0.067 per 1K image for `gemini-3.1-flash-image`, the size these scripts make (the vendor's Gemini API pricing page, read 2026-12-13). Prices change: check that page before quoting a cost to anyone.
- **Billing**: image output has no free tier. A key on a project without billing gets a quota or permission error from the API: enable billing on the key's project, then run again.
- **Model retired**: the scripts call `gemini-3.1-flash-image` by name. If calls fail with "model not found", check the vendor's model list for its successor.
- **Generation time**: ~22 seconds (not re-measured 2026-12-13)
- **Resolution**: 1024x1024 (square), 1344x768 (16:9)

## Best Practices

For detailed prompt engineering and brand styling guidelines, see [best_practices.md](best_practices.md).

### Recommended Limits

| Element | Maximum |
|---------|---------|
| Visual boxes/shapes | **10 maximum** |
| Text pieces/labels | **10 maximum** |
| Hierarchy levels | **3 maximum** |

### Prompt Structure

**DO:** Write narrative descriptions
```
Create a simple infographic with black background showing a central concept
with 4-5 supporting elements. Use white text, DM Sans font, bold titles.
```

**DON'T:** Use keyword lists
```
LinkedIn post, gradient, red, white, large text, 15 boxes, arrows everywhere
```

### Brand Styling

When the caller gives a brand guide, put its colours and font in the prompt. Otherwise this dark style is an example, not a rule:
```
Use this style: black background (#000000), white text (#ffffff),
DM Sans font, bold 700 weight for titles, clean minimal design.
```

## Use Cases

**Perfect For:**
- Social media infographics and carousels
- YouTube thumbnails
- Diagrams and technical documentation
- Product mockups
- Mobile-optimized content

**Not Ideal For:**
- Hyper-realistic photography
- Complex multi-font typography
- Fine detail technical renders

## Environment Variables

- `GOOGLE_API_KEY` or `GEMINI_API_KEY` - API key (required)
- `OUTPUT_DIR` - Output directory (default: current directory)

## Examples

**Infographic:**
```bash
python3 scripts/generate_image.py "Simple framework diagram with black background. CENTER: 'AI Agents' in large white text. SURROUNDING: 4 icons for Planning, Memory, Tools, Learning. DM Sans font, minimal design." agents_framework.png
```

**Thumbnail:**
```bash
python3 scripts/generate_thumbnail.py "Professional YouTube thumbnail: bold white text 'DEEP AGENTS' on dramatic black background with subtle blue glow, tech aesthetic" deep_agents_thumb.png
```
