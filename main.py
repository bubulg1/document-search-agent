"""Document Search Agent - Main Entry Point.

This is the main entry point for the Document Search Agent application.
It handles command line arguments, environment setup, error handling,
and application lifecycle management.
"""

import sys
import os
import logging
import argparse
from pathlib import Path
from typing import Optional

# Add project root to Python path
PROJECT_ROOT = Path(__file__).parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT))

def setup_logging(log_level: str = "INFO") -> None:
    """Set up application logging.
    
    Args:
        log_level (str): Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("document_search_agent.log")
        ]
    )


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments.
    
    Returns:
        argparse.Namespace: Parsed command line arguments
    """
    parser = argparse.ArgumentParser(
        description="Document Search Agent - Search documents using local LLM",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Set the logging level"
    )
    
    parser.add_argument(
        "--directory",
        type=str,
        help="Default directory to search in"
    )
    
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Run in command-line mode (not implemented yet)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Document Search Agent 1.0.0"
    )
    
    return parser.parse_args()


def main() -> int:
    """Main application entry point.
    
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    try:
        # Parse command line arguments
        args = parse_arguments()
        
        # Set up logging
        setup_logging(args.log_level)
        logger = logging.getLogger(__name__)
        
        logger.info("Starting Document Search Agent...")
        logger.info(f"Python version: {sys.version}")
        logger.info(f"Project root: {PROJECT_ROOT}")
        
        # Check if running in no-gui mode
        if args.no_gui:
            logger.error("Command-line mode not implemented yet")
            return 1
        
        # Import GUI components
        from PyQt6.QtWidgets import QApplication
        from desktop_app.ui.main_window import MainWindow
        
        # Create Qt application
        app = QApplication(sys.argv)
        app.setApplicationName("Document Search Agent")
        app.setApplicationVersion("1.0.0")
        app.setOrganizationName("Document Search Agent")
        
        # Create and show main window
        logger.info("Initializing GUI...")
        main_window = MainWindow()
        
        # Start event loop
        logger.info("Starting GUI event loop...")
        return app.exec()
            
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1
    finally:
        logging.info("Document Search Agent shutting down")


if __name__ == "__main__":
    sys.exit(main())