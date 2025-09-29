# Confluence MD Exporter

A powerful Python tool to export Confluence pages and folders to clean Markdown format with automatic content type detection and recursive downloading capabilities.

## 🚀 Features

- **Universal Content Export**: Supports both Confluence pages and folders
- **Smart Content Detection**: Automatically detects whether an ID is a page or folder
- **Recursive Downloads**: Download entire folder hierarchies with all nested content
- **Flexible Control**: Toggle recursive mode on/off as needed
- **Modern HTML-to-Markdown Conversion**: Uses the powerful `html-to-markdown` library with built-in preprocessing
- **Clean Markdown Output**: Converts HTML content to well-formatted Markdown
- **Preserve Structure**: Maintains folder and page hierarchy in the exported files
- **Robust Authentication**: Secure API token authentication

## 📦 Installation

This project uses `uv` for fast dependency management:

```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone the repository
git clone <your-repo-url>
cd confluence-md-exporter

# Dependencies are automatically managed by uv
```

## ⚙️ Configuration

Create a `.env` file in the project root with your Confluence credentials:

```bash
# Required - Your Confluence instance details
CONFLUENCE_URL=https://your-company.atlassian.net/wiki
CONFLUENCE_USERNAME=your-email@company.com
CONFLUENCE_API_TOKEN=your-api-token

# Content to export - can be either a page ID or folder ID
CONFLUENCE_ROOT_ID=123456789

# Optional - fallback if ROOT_ID not provided
CONFLUENCE_SPACE_KEY=YOUR_SPACE

# Optional - output settings
OUTPUT_DIR=confluence_export
RECURSIVE_DOWNLOAD=true
```

### 🔑 Getting Your API Token

1. Go to [Atlassian Account Settings](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click "Create API token"
3. Give it a descriptive name (e.g., "Confluence Exporter")
4. Copy the token and paste it into your `.env` file

## 🎯 Usage

### Basic Usage

```bash
uv run python main.py
```

### Configuration Options

| Variable               | Description                 | Default             | Required |
| ---------------------- | --------------------------- | ------------------- | -------- |
| `CONFLUENCE_URL`       | Your Confluence base URL    | -                   | ✅       |
| `CONFLUENCE_USERNAME`  | Your email address          | -                   | ✅       |
| `CONFLUENCE_API_TOKEN` | Your API token              | -                   | ✅       |
| `CONFLUENCE_ROOT_ID`   | Page or folder ID to export | -                   | ✅\*     |
| `CONFLUENCE_SPACE_KEY` | Space key (fallback)        | -                   | ✅\*     |
| `OUTPUT_DIR`           | Export directory            | `confluence_export` | ❌       |
| `RECURSIVE_DOWNLOAD`   | Download nested content     | `true`              | ❌       |

\*Either `CONFLUENCE_ROOT_ID` or `CONFLUENCE_SPACE_KEY` must be provided.

## 📋 Examples

### Example 1: Export a Specific Folder

To export the folder from URL `https://yourcompany.atlassian.net/wiki/spaces/DEV/folder/192315526`:

```bash
# In your .env file:
CONFLUENCE_ROOT_ID=192315526
RECURSIVE_DOWNLOAD=true

# Run the export
uv run python main.py
```

**Result:** Downloads the folder and ALL its subfolders and pages recursively.

### Example 2: Export a Single Page

```bash
# In your .env file:
CONFLUENCE_ROOT_ID=311230632
RECURSIVE_DOWNLOAD=false

# Run the export
uv run python main.py
```

**Result:** Downloads only the specified page, no child content.

### Example 3: Export Entire Space

```bash
# In your .env file:
CONFLUENCE_SPACE_KEY=DEV
RECURSIVE_DOWNLOAD=true
# Don't set CONFLUENCE_ROOT_ID - it will use space homepage

# Run the export
uv run python main.py
```

**Result:** Downloads the entire space starting from the homepage.

### Example 4: Quick Folder Preview

```bash
# In your .env file:
CONFLUENCE_ROOT_ID=192315526
RECURSIVE_DOWNLOAD=false
OUTPUT_DIR=preview_export

# Run the export
uv run python main.py
```

**Result:** Downloads only the folder metadata to preview its structure.

## 📁 Output Structure

The exported content maintains the Confluence hierarchy:

```
confluence_export/
├── Quality/                          # Folder
│   ├── index.md                     # Folder metadata
│   ├── Best Practices/             # Subfolder
│   │   ├── index.md
│   │   ├── GitLab/                 # Sub-subfolder
│   │   │   ├── index.md
│   │   │   └── Managing Releases/   # Page
│   │   │       └── index.md
│   │   └── SonarQube/              # Another subfolder
│   │       └── index.md
│   └── Quality Model/              # Another subfolder
│       ├── index.md
│       └── Testing Guidelines/      # Page
│           └── index.md
```

Each `index.md` file contains:

- Content title and metadata
- Content type (page/folder)
- Original Confluence URL
- Clean Markdown content

## 🔧 How It Works

1. **Content Detection**: Automatically determines if the provided ID is a page or folder
2. **API Calls**: Uses Confluence REST API v2 for folders and v1 for page content
3. **Recursive Processing**: If enabled, recursively processes all child content
4. **Content Conversion**: Converts HTML content to clean Markdown
5. **File Organization**: Creates a directory structure matching Confluence hierarchy

## 🛠️ Advanced Usage

### Environment Variables in Commands

```bash
# Override settings for a single run
RECURSIVE_DOWNLOAD=false OUTPUT_DIR=quick_export uv run python main.py

# Export with different settings
CONFLUENCE_ROOT_ID=999888777 RECURSIVE_DOWNLOAD=true uv run python main.py
```

### Batch Processing

```bash
# Export multiple folders (create a simple script)
export RECURSIVE_DOWNLOAD=true
export OUTPUT_DIR=exports

export CONFLUENCE_ROOT_ID=192315526
uv run python main.py

export CONFLUENCE_ROOT_ID=987654321
export OUTPUT_DIR=exports2
uv run python main.py
```

## 🚨 Important Notes

- **Recursive Mode**: When `RECURSIVE_DOWNLOAD=true`, large folders can take significant time and space
- **Rate Limiting**: The tool includes automatic rate limiting to respect Confluence API limits
- **Permissions**: You can only export content you have permission to view in Confluence
- **API Limits**: Confluence has API rate limits; the tool handles this gracefully

## 🐛 Troubleshooting

### Common Issues

**"API_TOKEN is not set"**

- Check your `.env` file exists and has the correct token

**"Root content ID not accessible"**

- Verify the ID exists and you have permission to view it
- Check if the ID is from the correct Confluence instance

**"No content found"**

- The ID might be wrong or the content might be deleted
- Try with a known working page/folder ID

### Debug Mode

```bash
# Add debug info (check what IDs are being processed)
CONFLUENCE_ROOT_ID=192315526 RECURSIVE_DOWNLOAD=false uv run python main.py
```

## 📝 Requirements

- Python 3.8+
- Valid Confluence API access token
- Network access to your Confluence instance

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
