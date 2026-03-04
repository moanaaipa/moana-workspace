# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DealMemo is a Telegram bot that performs AI-powered analysis of startup pitch decks (PDF/PPTX) and generates professional investment memorandum PDFs. It uses Google Gemini 2.5 Flash as the AI backend with a graph-based processing pipeline.

## Common Commands

```bash
# Install dependencies
poetry install

# Run the bot locally
python main.py

# Docker deployment
docker-compose up -d
docker-compose logs -f

# Test Gemini API connection
python test_models.py
```

## Architecture

### Processing Pipeline (Node/Graph Pattern)

The core architecture uses a synchronous Node/Graph pipeline where each Node performs a specific analysis step:

```
ProcessDeckFileBytes (entry point)
  → ProcessDeckNode (orchestrates sub-nodes)
    → PdfAsImageParser (Gemini Vision for page-by-page analysis)
    → ReviewDeckNode (extracts basics, problem, solution, traction)
    → WebSearchNode (competitors + TAM/SAM/SOM via Gemini web search)
    → YCAnalyzingNode (Y Combinator criteria scoring)
    → DecisionTreeNode (VC investment recommendation)
    → BillGAnalysisNode (marketplace-specific analysis)
    → ReviewTeamNode (founder profile analysis)
    → YCQnANode (Q&A format analysis)
  → ReviewToPDFNode (Jinja2 LaTeX → pdflatex → PDF)
```

### Key Directories

- `src/bot/` - Telegram bot handlers and whitelist management
- `src/core/` - Configuration, Gemini adapter, LangChain patches
- `src/base/` - Abstract Node/Graph base classes
- `src/parsers/` - PDF/PPTX text and image extraction
- `src/analysis/` - All AI analysis nodes and Pydantic models

### Critical Implementation Details

**Gemini Adapter Pattern**: `src/core/patch_for_gemini.py` monkey-patches `langchain_openai.ChatOpenAI` with `GeminiChatModel`. This file MUST be imported before any analysis modules.

**Bot Initialization** (`src/bot/main.py`):
- Uses `python-telegram-bot` 21.0 with concurrent updates (5 workers)
- Whitelist-based access control via `WhitelistManager`
- Admin commands: `/adduser`, `/removeuser`, `/listusers`, `/stats`

**PDF Generation**: Uses Jinja2 templates to generate LaTeX, then `pdflatex` subprocess to compile. Requires `texlive` system package.

**File Processing**:
- Max size: 20MB
- PPTX → PDF conversion via LibreOffice (`soffice`)
- PDF → Images via PyMuPDF for Gemini Vision analysis

### Environment Variables

Required in `.env`:
```
TELEGRAM_BOT_TOKEN=<from BotFather>
GEMINI_API_KEY=<from Google AI Studio>
```

### System Dependencies

Docker handles these, but for local development:
- `texlive` (LaTeX compilation)
- `poppler-utils` (PDF to image)
- `libreoffice` (PPTX to PDF)
- `libmagic` (file type detection)

## Pydantic Models

All analysis data structures are in `src/analysis/models.py`. After importing, call `rebuild_models()` to resolve forward references.

## Stateless Design

No database - all analysis is ephemeral. Only `data/whitelist.json` persists user access.
