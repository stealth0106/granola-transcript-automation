# Granola Transcript Automation

Automatically export your Granola meeting notes to organized markdown files for easy access, searching, and analysis with Claude Code.

## Features

- 🚀 **Automatic Export**: Batch export all Granola meetings to markdown files
- 📁 **Organized Structure**: Files organized by month (YYYY-MM) with proper naming (YYYY-MM-DD - Title.md)
- ⚡ **Incremental Sync**: Only export new or updated meetings
- 🔒 **Privacy-Focused**: 100% local processing, no external API calls
- 🎯 **State Tracking**: Maintains export history to avoid duplicates
- 🤖 **Claude Code Integration**: Use Claude Code to summarize meetings and extract action items

## Prerequisites

- **macOS** with Granola.ai installed
- **Python 3.9+** (comes with macOS)
- **uv** package manager
- **granola-ai-mcp-server** CLI tool

## Installation

### 1. Install uv (if not already installed)
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Clone this repository
```bash
git clone https://github.com/YOUR_USERNAME/granola-transcript-automation.git
cd granola-transcript-automation
```

### 3. Install the Granola MCP Server
```bash
git clone https://github.com/nehiljain/granola-ai-mcp-server.git
cd granola-ai-mcp-server
export PATH="$HOME/.local/bin:$PATH"
uv sync --python 3.13
```

Verify installation:
```bash
export PATH="$HOME/.local/bin:$PATH"
uv run granola list
```

### 4. Update paths in granola_sync.py (if needed)
The script assumes the following paths:
- Granola cache: `~/Library/Application Support/Granola/cache-v3.json`
- MCP server: `./granola-ai-mcp-server/`
- Output: `./Meeting Transcripts/`

If you need different paths, edit the configuration section at the top of `granola_sync.py`.

## Usage

### Initial Export
Export all your Granola meetings:
```bash
python3 granola_sync.py
```

Output:
```
Loading Granola cache...
Found 34 meetings in Granola cache

Exporting 34 meetings...
[1/34] interview wayfair - maneesh... ✓
[2/34] Wayfair Interview - Engg Loop - Pushkar... ✓
...

Summary:
  - 34 meetings exported successfully
  - Saved to: ./Meeting Transcripts/
```

### Incremental Update
After new meetings, run incremental sync:
```bash
python3 granola_sync.py --incremental
```

### Dry Run
See what would be exported without actually exporting:
```bash
python3 granola_sync.py --dry-run
```

### Force Re-export
Re-export all meetings, even if already exported:
```bash
python3 granola_sync.py --force
```

### Export Specific Date Range
```bash
python3 granola_sync.py --from 2025-12-01 --to 2025-12-31
```

## Folder Structure

After running the script:

```
granola-transcript-automation/
├── granola_sync.py                    # Main sync script
├── .granola_sync_state.json           # Tracks exported meetings (auto-generated)
├── granola-ai-mcp-server/             # MCP tool (git ignored)
├── README.md                          # This file
├── .gitignore                         # Excludes transcripts from git
└── Meeting Transcripts/               # Exported meetings (git ignored)
    ├── 2025-11/
    │   ├── 2025-11-04 - Amazon-Interview.md
    │   ├── 2025-11-05 - Pipeline-Medical.md
    │   └── ...
    └── 2025-12/
        ├── 2025-12-01 - Wayfair-Presentation.md
        ├── 2025-12-05 - interview-wayfair-maneesh.md
        └── ...
```

## Exported File Format

Each meeting markdown file includes:
- **Meeting Metadata**: Title, date, participants, duration, platform
- **Transcript**: Full transcript if available (most meetings only have notes)
- **Meeting Notes**: Structured notes from Granola

Example:
```markdown
# Meeting: interview wayfair - maneesh

## Meeting Metadata
- **Date:** 2025-12-05 08:26
- **Duration:** Not available
- **Platform:** Not available

## Transcript
*No transcript available*

## Documents/Notes
### Background & Experience Overview
- Rushab: 11 years experience...
- Previous roles progression...

### Deep Dive: Refund Reduction Case Study
- Problem: 15% refund rate...
- Solution: Live orthodontist consultations...
- Results: 15% → 6-7% refunds...
```

## Summarizing with Claude Code

Once meetings are exported, use Claude Code to analyze them:

```bash
# Summarize a specific meeting
"Please summarize Meeting Transcripts/2025-12/2025-12-05 - interview-wayfair-maneesh.md
and list key points and action items"

# Analyze multiple meetings
"Summarize all meetings from December in Meeting Transcripts/2025-12/"

# Search across transcripts
"Search all transcripts for discussions about product strategy"

# Extract patterns
"Analyze all interview meetings and extract common themes"
```

## Command-Line Options

```
usage: granola_sync.py [-h] [--incremental] [--force] [--from FROM_DATE]
                       [--to TO_DATE] [--dry-run]

Sync Granola meeting notes to organized markdown files

optional arguments:
  -h, --help           show this help message and exit
  --incremental        Only export new or updated meetings
  --force              Force re-export all meetings, even if already exported
  --from FROM_DATE     Export meetings from this date (YYYY-MM-DD)
  --to TO_DATE         Export meetings until this date (YYYY-MM-DD)
  --dry-run            Show what would be exported without actually exporting
```

## How It Works

1. **Reads Granola Cache**: The script reads from Granola's local cache file at `~/Library/Application Support/Granola/cache-v3.json`
2. **Filters Meetings**: Extracts meeting documents and filters out non-meetings and deleted items
3. **Exports via MCP Tool**: Uses the `granola-ai-mcp-server` CLI to export each meeting
4. **Organizes by Month**: Saves files in monthly folders with proper naming
5. **Tracks State**: Maintains `.granola_sync_state.json` to avoid re-exporting unchanged meetings

## Troubleshooting

### Cache file not found
Make sure Granola is installed and has processed some meetings:
```bash
ls -la ~/Library/Application\ Support/Granola/cache-v3.json
```

### uv command not found
Add uv to your PATH:
```bash
export PATH="$HOME/.local/bin:$PATH"
```

Or reinstall:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### MCP tool errors
Reinstall dependencies:
```bash
cd granola-ai-mcp-server
uv sync --python 3.13
```

### Verify installation
Test the MCP tool directly:
```bash
export PATH="$HOME/.local/bin:$PATH"
cd granola-ai-mcp-server
uv run granola list
```

## Important Notes

### What Gets Exported

The local cache contains **meeting notes** (not full verbatim transcripts). These include:
- Structured meeting notes
- Key discussion points
- Decisions and outcomes
- Meeting metadata

Most meetings will show "No transcript available" because Granola stores notes locally, not full verbatim transcripts. If you need full transcripts, you would need to use Granola's API (not implemented for privacy/simplicity).

### Privacy

- ✅ **100% Local**: All processing happens on your machine
- ✅ **No External APIs**: No data sent to external services
- ✅ **No Cloud Storage**: Files stay on your computer
- ✅ **Git Ignored**: Transcripts are excluded from version control

## Credits

- Built with [granola-ai-mcp-server](https://github.com/nehiljain/granola-ai-mcp-server) by nehiljain
- Automation script developed with Claude Code

## License

MIT License - feel free to use, modify, and distribute.

## Contributing

Contributions welcome! Feel free to:
- Report bugs
- Suggest features
- Submit pull requests

## Roadmap

Potential future enhancements:
- [ ] Automatic file watching for real-time sync
- [ ] Auto-summarization with Claude API integration
- [ ] Search index across all transcripts
- [ ] Web dashboard for browsing meetings
- [ ] API integration for full verbatim transcripts
