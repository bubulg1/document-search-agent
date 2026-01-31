# Document Search Agent

A desktop application for searching documents using local LLM integration with MCP (Model Context Protocol).

## Features

- **Desktop GUI**: Built with PyQt6 for a native desktop experience  
- **Multiple Document Formats**: Support for PDF, DOCX, PPTX, TXT, and XLSX files
- **Local LLM Integration**: Uses Ollama with Llama3.2 for intelligent document search
- **MCP Server**: Model Context Protocol server for document processing
- **Caching System**: Efficient caching for improved performance
- **Extensible Architecture**: Plugin-based document processors

## Project Structure

```
document-search-agent/
├── desktop_app/          # PyQt6 desktop application
│   ├── ui/              # UI components  
│   └── resources/       # Icons and styles
├── mcp_server/          # MCP server implementation
│   ├── tools/           # MCP tools
│   └── document_processors/  # Document format processors
├── llm_integration/     # Ollama LLM client
├── config/             # Configuration management
├── tests/              # Test suite
├── main.py             # Application entry point
├── requirements.txt    # Python dependencies
└── setup.py           # Package setup
```

## Installation

### Prerequisites

- Python 3.9 or higher
- Ollama installed and running locally
- Git (for development)

### Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Install and start Ollama:
```bash
# Install Ollama from https://ollama.ai
ollama pull llama3.2
ollama serve
```

## Usage

### Desktop Application

Run the main application:
```bash
python main.py
```

### Command Line Options

```bash
python main.py --help
```

Available options:
- `--config PATH`: Use custom configuration file
- `--log-level LEVEL`: Set logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)  
- `--directory PATH`: Set default search directory
- `--no-gui`: Run in command-line mode (coming soon)

## Phase 1 Status - ✅ Complete

### ✅ Completed Tasks
- [x] Project structure created
- [x] Requirements.txt with all dependencies
- [x] Configuration system with JSON settings
- [x] Base document processor abstract class
- [x] Entry point script with argument parsing
- [x] Python environment configured
- [x] All directories and __init__.py files

### Ready for Phase 2
The foundation is ready for MCP Server implementation.

## Development

### Running Tests
```bash
pytest tests/
```

## Contributing

1. Fork the repository
2. Create a feature branch  
3. Make your changes
4. Add tests
5. Submit a pull request

## License

[Add your license information here]