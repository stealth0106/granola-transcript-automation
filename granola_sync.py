#!/usr/bin/env python3
"""
Granola Meeting Notes Sync Script

Automatically exports Granola meeting notes to organized markdown files.
Uses the granola-ai-mcp-server CLI tool for exporting.
"""

import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime
import argparse
import re


# Configuration
GRANOLA_CACHE_PATH = Path.home() / "Library/Application Support/Granola/cache-v3.json"
MCP_SERVER_PATH = Path.home() / "Personal OS/granola meeting transcripts/granola-ai-mcp-server"
SCRIPT_DIR = Path.home() / "Personal OS/granola meeting transcripts"
MEETING_TRANSCRIPTS_DIR = SCRIPT_DIR / "Meeting Transcripts"
STATE_FILE = SCRIPT_DIR / ".granola_sync_state.json"
UV_PATH = Path.home() / ".local/bin/uv"


def sanitize_filename(title):
    """Sanitize meeting title for use as filename."""
    # Replace invalid characters with dash
    sanitized = re.sub(r'[<>:"/\\|?*]', '-', title)
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    # Collapse multiple spaces/dashes
    sanitized = re.sub(r'[\s-]+', '-', sanitized)
    # Limit length to 100 characters
    if len(sanitized) > 100:
        sanitized = sanitized[:100].rstrip('-')
    return sanitized or "untitled"


def load_cache():
    """Load Granola cache file."""
    if not GRANOLA_CACHE_PATH.exists():
        print(f"Error: Granola cache file not found at {GRANOLA_CACHE_PATH}")
        print("Make sure Granola is installed and has processed some meetings.")
        sys.exit(1)

    try:
        with open(GRANOLA_CACHE_PATH, 'r') as f:
            data = json.load(f)
            cache = json.loads(data['cache'])
            return cache['state']
    except Exception as e:
        print(f"Error reading cache file: {e}")
        sys.exit(1)


def load_state():
    """Load sync state from state file."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load state file: {e}")
            return {"exported_documents": {}}
    return {"exported_documents": {}}


def save_state(state):
    """Save sync state to state file."""
    state['last_sync'] = datetime.now().isoformat()
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print(f"Warning: Could not save state file: {e}")


def get_meetings_list(state, include_deleted=False):
    """Get list of meetings from cache."""
    documents = state.get('documents', {})
    meetings = []

    for doc_id, doc in documents.items():
        # Skip non-meeting documents
        if doc.get('type') != 'meeting':
            continue

        # Skip deleted meetings unless requested
        if not include_deleted and doc.get('deleted_at'):
            continue

        meetings.append({
            'id': doc_id,
            'title': doc.get('title', 'Untitled'),
            'created_at': doc.get('created_at'),
            'updated_at': doc.get('updated_at'),
            'people': doc.get('people', {}),
        })

    return meetings


def parse_date(date_str):
    """Parse ISO date string and return timezone-aware datetime object."""
    if not date_str:
        return None
    try:
        # Handle ISO format with timezone
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        # Ensure timezone-aware (if naive, assume UTC)
        if dt.tzinfo is None:
            from datetime import timezone
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except:
        return None


def get_output_path(meeting, output_dir):
    """Get output path for a meeting, organized by month."""
    created = parse_date(meeting['created_at'])
    if not created:
        # Fallback to current month if date parsing fails
        created = datetime.now()

    # Create monthly folder (YYYY-MM)
    month_folder = created.strftime('%Y-%m')
    month_dir = output_dir / month_folder
    month_dir.mkdir(parents=True, exist_ok=True)

    # Create filename (YYYY-MM-DD - Title.md)
    date_prefix = created.strftime('%Y-%m-%d')
    safe_title = sanitize_filename(meeting['title'])
    filename = f"{date_prefix} - {safe_title}.md"

    # Handle duplicate filenames
    output_path = month_dir / filename
    counter = 2
    while output_path.exists():
        filename = f"{date_prefix} - {safe_title} ({counter}).md"
        output_path = month_dir / filename
        counter += 1

    return output_path


def export_meeting(meeting_id, output_path):
    """Export a meeting using the MCP tool."""
    try:
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Call granola MCP tool to export
        cmd = [
            str(UV_PATH),
            "run",
            "granola",
            "get",
            meeting_id,
            "--output",
            str(output_path)
        ]

        # Set up environment with PATH
        import os
        env = os.environ.copy()
        env['PATH'] = f"{UV_PATH.parent}:{env.get('PATH', '')}"

        result = subprocess.run(
            cmd,
            cwd=str(MCP_SERVER_PATH),
            capture_output=True,
            text=True,
            env=env
        )

        if result.returncode == 0:
            return True, None
        else:
            return False, result.stderr or "Unknown error"
    except Exception as e:
        return False, str(e)


def should_export(meeting, state, force=False):
    """Check if meeting should be exported."""
    if force:
        return True

    meeting_id = meeting['id']
    exported = state['exported_documents'].get(meeting_id)

    if not exported:
        return True

    # Check if meeting was updated since last export
    meeting_updated = parse_date(meeting['updated_at'])
    last_exported = parse_date(exported.get('exported_at'))

    if meeting_updated and last_exported and meeting_updated > last_exported:
        return True

    return False


def sync_meetings(incremental=False, force=False, from_date=None, to_date=None, dry_run=False):
    """Sync meetings from Granola to local markdown files."""
    print("Loading Granola cache...")
    cache_state = load_cache()
    meetings = get_meetings_list(cache_state)
    print(f"Found {len(meetings)} meetings in Granola cache")

    # Load sync state
    state = load_state()

    # Filter by date range if specified
    if from_date or to_date:
        filtered = []
        for meeting in meetings:
            created = parse_date(meeting['created_at'])
            if not created:
                continue
            if from_date and created < from_date:
                continue
            if to_date and created > to_date:
                continue
            filtered.append(meeting)
        meetings = filtered
        print(f"Filtered to {len(meetings)} meetings in date range")

    # Determine which meetings to export
    to_export = []
    for meeting in meetings:
        if incremental and not should_export(meeting, state, force):
            continue
        to_export.append(meeting)

    if dry_run:
        print(f"\nDry run - would export {len(to_export)} meetings:")
        for meeting in to_export:
            output_path = get_output_path(meeting, MEETING_TRANSCRIPTS_DIR)
            print(f"  - {meeting['title']} -> {output_path.relative_to(SCRIPT_DIR)}")
        return

    print(f"\nExporting {len(to_export)} meetings...")

    success_count = 0
    error_count = 0

    for i, meeting in enumerate(to_export, 1):
        title = meeting['title']
        print(f"[{i}/{len(to_export)}] {title}...", end=' ')

        output_path = get_output_path(meeting, MEETING_TRANSCRIPTS_DIR)
        success, error = export_meeting(meeting['id'], output_path)

        if success:
            print("✓")
            success_count += 1

            # Update state
            state['exported_documents'][meeting['id']] = {
                'title': title,
                'exported_at': datetime.now().isoformat(),
                'file_path': str(output_path.relative_to(SCRIPT_DIR)),
                'updated_at': meeting['updated_at']
            }
        else:
            print(f"✗ ({error})")
            error_count += 1

    # Save state
    save_state(state)

    print(f"\nSummary:")
    print(f"  - {success_count} meetings exported successfully")
    if error_count > 0:
        print(f"  - {error_count} meetings failed")
    print(f"  - Saved to: {MEETING_TRANSCRIPTS_DIR}")


def main():
    parser = argparse.ArgumentParser(
        description="Sync Granola meeting notes to organized markdown files"
    )
    parser.add_argument(
        '--incremental',
        action='store_true',
        help="Only export new or updated meetings"
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help="Force re-export all meetings, even if already exported"
    )
    parser.add_argument(
        '--from',
        dest='from_date',
        type=str,
        help="Export meetings from this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        '--to',
        dest='to_date',
        type=str,
        help="Export meetings until this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Show what would be exported without actually exporting"
    )

    args = parser.parse_args()

    # Parse dates
    from_date = None
    to_date = None
    if args.from_date:
        try:
            from_date = datetime.strptime(args.from_date, '%Y-%m-%d')
        except ValueError:
            print(f"Error: Invalid from date format. Use YYYY-MM-DD")
            sys.exit(1)
    if args.to_date:
        try:
            to_date = datetime.strptime(args.to_date, '%Y-%m-%d')
        except ValueError:
            print(f"Error: Invalid to date format. Use YYYY-MM-DD")
            sys.exit(1)

    # Check if MCP tool is installed
    if not MCP_SERVER_PATH.exists():
        print(f"Error: MCP server not found at {MCP_SERVER_PATH}")
        print("Please run setup first.")
        sys.exit(1)

    if not UV_PATH.exists():
        print(f"Error: uv not found at {UV_PATH}")
        print("Please install uv: curl -LsSf https://astral.sh/uv/install.sh | sh")
        sys.exit(1)

    # Run sync
    sync_meetings(
        incremental=args.incremental,
        force=args.force,
        from_date=from_date,
        to_date=to_date,
        dry_run=args.dry_run
    )


if __name__ == '__main__':
    main()
