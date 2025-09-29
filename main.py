import os
import re
import time
from typing import Optional, List, Dict, Any

from html_to_markdown import convert_to_markdown
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
CONFIG = {
    "base_url": os.getenv(
        "CONFLUENCE_URL", "https://your-confluence-instance.atlassian.net/wiki"
    ),
    "username": os.getenv("CONFLUENCE_USERNAME", "a.annini@teamsystem.com"),
    "api_token": os.getenv("CONFLUENCE_API_TOKEN", ""),
    "space_key": os.getenv("CONFLUENCE_SPACE_KEY", ""),
    "root_id": os.getenv("CONFLUENCE_ROOT_ID", ""),  # Renamed from ROOT_PAGE_ID
    "output_dir": os.getenv("OUTPUT_DIR", "confluence_export"),
    "recursive": os.getenv("RECURSIVE_DOWNLOAD", "true").lower() == "true",
    "auth": None,
    "headers": {"Accept": "application/json"},
}

# Set auth after config is created
CONFIG["auth"] = (CONFIG["username"], CONFIG["api_token"])


# Create output directory
os.makedirs(CONFIG["output_dir"], exist_ok=True)


# API Functions (DRY: reusable API calls)
def make_api_request_v2(
    endpoint: str, silent_404: bool = False
) -> Optional[Dict[Any, Any]]:
    """Make a v2 API request to Confluence."""
    url = f"{CONFIG['base_url']}/api/v2/{endpoint}"
    try:
        response = requests.get(url, headers=CONFIG["headers"], auth=CONFIG["auth"])
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        # Don't log expected 404s during content type detection
        if silent_404 and "404" in str(e):
            return None
        print(f"API v2 request failed for {endpoint}: {e}")
        return None


def make_api_request_v1(endpoint: str) -> Optional[Dict[Any, Any]]:
    """Make a v1 API request to Confluence."""
    url = f"{CONFIG['base_url']}/rest/api/{endpoint}"
    try:
        response = requests.get(url, headers=CONFIG["headers"], auth=CONFIG["auth"])
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"API v1 request failed for {endpoint}: {e}")
        return None


# Content Type Detection
def detect_content_type(content_id: str) -> Optional[str]:
    """
    Detect if content ID is a page, folder, or invalid.
    Returns: 'page', 'folder', or None if not found/accessible.
    """
    # Try folder endpoint first (v2 API) - suppress expected 404s
    folder_data = make_api_request_v2(f"folders/{content_id}", silent_404=True)
    if folder_data and folder_data.get("type") == "folder":
        return "folder"

    # Try page endpoint (v2 API) - suppress expected 404s
    page_data = make_api_request_v2(f"pages/{content_id}", silent_404=True)
    if page_data:
        return "page"

    return None


def sanitize_filename(title: str) -> str:
    """Convert a string to a safe filename."""
    safe_title = re.sub(r'[\\/*?:"<>|]', "_", title)
    return safe_title[:197] + "..." if len(safe_title) > 200 else safe_title


# Content Fetching Functions
def get_folder_children(folder_id: str) -> List[Dict[Any, Any]]:
    """
    Fetch all children (pages + subfolders) from a folder with pagination.
    Returns list of child objects with id, title, type, etc.
    """
    all_children = []
    cursor = None
    limit = 100  # Higher limit for efficiency

    while True:
        endpoint = f"folders/{folder_id}/direct-children?limit={limit}"
        if cursor:
            endpoint += f"&cursor={cursor}"

        data = make_api_request_v2(endpoint)
        if not data:
            break

        children = data.get("results", [])
        if not children:
            break

        all_children.extend(children)

        # Check for next page
        links = data.get("_links", {})
        if "next" in links:
            next_url = links["next"]
            if "cursor=" in next_url:
                cursor = next_url.split("cursor=")[1].split("&")[0]
            else:
                break
        else:
            break

        time.sleep(0.2)  # Rate limiting

    return all_children


def get_page_children(page_id: str) -> List[Dict[Any, Any]]:
    """
    Fetch all children from a page with pagination.
    Returns list of child objects with id, title, type, etc.
    """
    all_children = []
    cursor = None
    limit = 100

    while True:
        endpoint = f"pages/{page_id}/direct-children?limit={limit}"
        if cursor:
            endpoint += f"&cursor={cursor}"

        data = make_api_request_v2(endpoint)
        if not data:
            break

        children = data.get("results", [])
        if not children:
            break

        all_children.extend(children)

        # Check for next page
        links = data.get("_links", {})
        if "next" in links:
            next_url = links["next"]
            if "cursor=" in next_url:
                cursor = next_url.split("cursor=")[1].split("&")[0]
            else:
                break
        else:
            break

        time.sleep(0.2)  # Rate limiting

    return all_children


def get_page_content(page_id: str) -> Optional[Dict[Any, Any]]:
    """Fetch the content of a specific page using v1 API (for body content)."""
    return make_api_request_v1(f"content/{page_id}?expand=body.storage")


def html_to_markdown(html_content: str) -> str:
    """Convert HTML to markdown using modern html-to-markdown library with built-in preprocessing."""
    # Handle empty or whitespace-only content
    if not html_content or not html_content.strip():
        return ""

    try:
        return convert_to_markdown(
            html_content,
            heading_style="atx",  # Use # style headings (like before)
            wrap=False,  # No line wrapping (equivalent to body_width=0)
            preprocess_html=True,  # Enable built-in HTML preprocessing
            preprocessing_preset="standard",  # Use standard cleaning (replaces our custom patterns)
            strip=["script", "style"],  # Remove script and style elements
            parser="lxml",  # Use fast lxml parser for better performance
        )
    except Exception as e:
        # Fallback for problematic content - return empty string like old implementation
        print(f"⚠️  HTML conversion warning for content: {e}")
        return ""


def create_page_metadata(title: str, content_id: str, content_type: str) -> str:
    """Create consistent content metadata header."""
    return (
        f"# {title}\n\n"
        f"Content ID: {content_id}\n"
        f"Type: {content_type}\n"
        f"URL: {CONFIG['base_url']}/pages/viewpage.action?pageId={content_id}\n\n"
        f"---\n\n"
    )


def save_content_to_file(content_dir: str, content: str) -> None:
    """Save content to index.md file."""
    os.makedirs(content_dir, exist_ok=True)
    filename = os.path.join(content_dir, "index.md")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)


def get_root_content_id() -> Optional[str]:
    """Get the root content ID from config or space homepage."""
    # Use explicit root ID if provided
    if CONFIG["root_id"]:
        return CONFIG["root_id"]

    # Try to get space homepage
    if CONFIG["space_key"]:
        space_data = make_api_request_v1(f"space/{CONFIG['space_key']}?expand=homepage")
        if space_data and "homepage" in space_data and space_data["homepage"]:
            root_id = space_data["homepage"]["id"]
            print(f"Using space home page as root: {root_id}")
            return root_id
        else:
            print(f"Could not find home page for space {CONFIG['space_key']}")

    return None


# Main Processing Functions
def process_page(page_id: str, path: str = "", recursive: bool = True) -> None:
    """Process a page and optionally its child content."""
    # Get page data using v1 API for body content
    page_data = get_page_content(page_id)
    if not page_data:
        print(f"❌ Failed to fetch page content: {page_id}")
        return

    # Extract page information
    title = page_data["title"]
    html_content = page_data["body"]["storage"]["value"]

    # Create page path and directory
    safe_title = sanitize_filename(title)
    page_path = os.path.join(path, safe_title)
    page_dir = os.path.join(CONFIG["output_dir"], page_path)

    # Process content: HTML -> markdown (with built-in preprocessing)
    markdown_content = html_to_markdown(html_content)

    # Create complete page content
    metadata = create_page_metadata(title, page_id, "page")
    full_content = metadata + markdown_content

    # Save to file
    save_content_to_file(page_dir, full_content)
    print(f"📄 Exported page: {page_path}")

    # Process child content recursively if requested
    if recursive:
        child_content = get_page_children(page_id)
        for child in child_content:
            process_content(child["id"], page_path, recursive)


def process_folder(folder_id: str, path: str = "", recursive: bool = True) -> None:
    """Process a folder and optionally its child content."""
    # Get folder data
    folder_data = make_api_request_v2(f"folders/{folder_id}")
    if not folder_data:
        print(f"❌ Failed to fetch folder: {folder_id}")
        return

    # Extract folder information
    title = folder_data["title"]

    # Create folder path and directory
    safe_title = sanitize_filename(title)
    folder_path = os.path.join(path, safe_title)
    folder_dir = os.path.join(CONFIG["output_dir"], folder_path)

    # Create folder metadata
    metadata = create_page_metadata(title, folder_id, "folder")
    folder_content = metadata + f"This is a folder containing child content.\n"

    # Save folder index
    save_content_to_file(folder_dir, folder_content)
    print(f"📁 Exported folder: {folder_path}")

    # Process child content recursively if requested
    if recursive:
        child_content = get_folder_children(folder_id)
        for child in child_content:
            process_content(child["id"], folder_path, recursive)


def process_content(content_id: str, path: str = "", recursive: bool = True) -> None:
    """Universal content processor for pages and folders."""
    content_type = detect_content_type(content_id)

    if content_type == "page":
        process_page(content_id, path, recursive)
    elif content_type == "folder":
        process_folder(content_id, path, recursive)
    else:
        print(f"❌ Unknown or inaccessible content ID: {content_id}")


def main() -> None:
    """Main entry point for the enhanced exporter."""
    # Validate configuration
    if not CONFIG["api_token"]:
        print("❌ API_TOKEN is not set. Please set it in the .env file.")
        return

    # Get root content ID
    root_id = get_root_content_id()
    if not root_id:
        print(
            "❌ No root content ID specified. Set CONFLUENCE_ROOT_ID or CONFLUENCE_SPACE_KEY."
        )
        return

    # Detect root content type
    root_type = detect_content_type(root_id)
    if not root_type:
        print(f"❌ Root content ID {root_id} is not accessible or doesn't exist.")
        return

    # Start export process
    print(f"🚀 Starting export from root {root_type} ID: {root_id}")
    print(f"📂 Output directory: {CONFIG['output_dir']}")
    print(f"🔄 Recursive: {CONFIG['recursive']}")

    process_content(root_id, "", CONFIG["recursive"])
    print("✅ Export completed!")


if __name__ == "__main__":
    main()
