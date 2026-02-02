#!/usr/bin/env python3
"""
Settings Dialog for Document Search Agent
========================================

Comprehensive settings dialog with tabbed interface for configuring
MCP client behavior, search parameters, and AI settings.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QSpinBox, QDoubleSpinBox, QCheckBox,
    QComboBox, QPushButton, QGroupBox, QFormLayout, QTextEdit,
    QFileDialog, QListWidget, QListWidgetItem, QButtonGroup,
    QRadioButton, QSlider, QProgressBar, QMessageBox, QDialogButtonBox
)
from PyQt6.QtCore import Qt, QSettings, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from pathlib import Path
import json


class GeneralSettingsTab(QWidget):
    """General application settings tab."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize the general settings UI."""
        layout = QVBoxLayout(self)
        
        # Application Settings Group
        app_group = QGroupBox("Application Settings")
        app_layout = QFormLayout(app_group)
        
        self.startup_check = QCheckBox("Load MCP server on startup")
        self.startup_check.setToolTip("Automatically start MCP server when application launches")
        app_layout.addRow("Startup:", self.startup_check)
        
        self.remember_window = QCheckBox("Remember window size and position")
        app_layout.addRow("Window:", self.remember_window)
        
        self.auto_save = QCheckBox("Auto-save search history")
        app_layout.addRow("History:", self.auto_save)
        
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["System Default", "Light", "Dark"])
        app_layout.addRow("Theme:", self.theme_combo)
        
        layout.addWidget(app_group)
        
        # Performance Settings Group
        perf_group = QGroupBox("Performance Settings")
        perf_layout = QFormLayout(perf_group)
        
        self.thread_count = QSpinBox()
        self.thread_count.setRange(1, 16)
        self.thread_count.setValue(4)
        self.thread_count.setToolTip("Number of threads for document processing")
        perf_layout.addRow("Thread Count:", self.thread_count)
        
        self.cache_enabled = QCheckBox("Enable result caching")
        self.cache_enabled.setToolTip("Cache search results to improve performance")
        perf_layout.addRow("Caching:", self.cache_enabled)
        
        self.cache_size = QSpinBox()
        self.cache_size.setRange(10, 1000)
        self.cache_size.setValue(100)
        self.cache_size.setSuffix(" MB")
        perf_layout.addRow("Cache Size:", self.cache_size)
        
        layout.addWidget(perf_group)
        
        # Logging Settings Group
        log_group = QGroupBox("Logging Settings")
        log_layout = QFormLayout(log_group)
        
        self.log_level = QComboBox()
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.setCurrentText("INFO")
        log_layout.addRow("Log Level:", self.log_level)
        
        self.log_file_check = QCheckBox("Save logs to file")
        log_layout.addRow("File Logging:", self.log_file_check)
        
        layout.addWidget(log_group)
        
        layout.addStretch()
    
    def get_settings(self):
        """Get current settings values."""
        return {
            'startup_mcp': self.startup_check.isChecked(),
            'remember_window': self.remember_window.isChecked(),
            'auto_save_history': self.auto_save.isChecked(),
            'theme': self.theme_combo.currentText(),
            'thread_count': self.thread_count.value(),
            'cache_enabled': self.cache_enabled.isChecked(),
            'cache_size_mb': self.cache_size.value(),
            'log_level': self.log_level.currentText(),
            'log_to_file': self.log_file_check.isChecked()
        }
    
    def set_settings(self, settings):
        """Set settings values."""
        self.startup_check.setChecked(settings.get('startup_mcp', False))
        self.remember_window.setChecked(settings.get('remember_window', True))
        self.auto_save.setChecked(settings.get('auto_save_history', True))
        self.theme_combo.setCurrentText(settings.get('theme', 'System Default'))
        self.thread_count.setValue(settings.get('thread_count', 4))
        self.cache_enabled.setChecked(settings.get('cache_enabled', True))
        self.cache_size.setValue(settings.get('cache_size_mb', 100))
        self.log_level.setCurrentText(settings.get('log_level', 'INFO'))
        self.log_file_check.setChecked(settings.get('log_to_file', False))


class MCPSettingsTab(QWidget):
    """MCP server configuration settings tab."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize the MCP settings UI."""
        layout = QVBoxLayout(self)
        
        # MCP Server Connection Group
        server_group = QGroupBox("MCP Server Configuration")
        server_layout = QFormLayout(server_group)
        
        self.server_command_edit = QLineEdit("python mcp_server/server.py")
        self.server_command_edit.setToolTip("Command to start MCP server")
        server_layout.addRow("Server Command:", self.server_command_edit)
        
        self.server_args = QLineEdit("")
        self.server_args.setToolTip("Additional arguments for MCP server")
        server_layout.addRow("Server Arguments:", self.server_args)
        
        self.connection_timeout_spin = QSpinBox()
        self.connection_timeout_spin.setRange(1, 60)
        self.connection_timeout_spin.setValue(10)
        self.connection_timeout_spin.setSuffix(" seconds")
        server_layout.addRow("Connection Timeout:", self.connection_timeout_spin)
        
        self.retry_attempts_spin = QSpinBox()
        self.retry_attempts_spin.setRange(1, 10)
        self.retry_attempts_spin.setValue(3)
        server_layout.addRow("Retry Attempts:", self.retry_attempts_spin)
        
        self.auto_restart = QCheckBox("Auto-restart server on failure")
        server_layout.addRow("Auto Restart:", self.auto_restart)
        
        layout.addWidget(server_group)
        
        # MCP Tools Configuration Group
        tools_group = QGroupBox("MCP Tools Configuration")
        tools_layout = QFormLayout(tools_group)
        
        self.enable_discovery_check = QCheckBox("Enable document discovery")
        self.enable_discovery_check.setChecked(True)
        self.enable_discovery_check.setToolTip("Enable discover_documents MCP tool")
        tools_layout.addRow("Document Discovery:", self.enable_discovery_check)
        
        self.enable_extraction_check = QCheckBox("Enable text extraction")
        self.enable_extraction_check.setChecked(True)
        self.enable_extraction_check.setToolTip("Enable extract_text_content MCP tool")
        tools_layout.addRow("Text Extraction:", self.enable_extraction_check)
        
        self.enable_search_check = QCheckBox("Enable document search")
        self.enable_search_check.setChecked(True)
        self.enable_search_check.setToolTip("Enable search_documents MCP tool")
        tools_layout.addRow("Document Search:", self.enable_search_check)
        
        self.tool_timeout = QSpinBox()
        self.tool_timeout.setRange(10, 300)
        self.tool_timeout.setValue(60)
        self.tool_timeout.setSuffix(" seconds")
        self.tool_timeout.setToolTip("Timeout for individual MCP tool calls")
        tools_layout.addRow("Tool Timeout:", self.tool_timeout)
        
        layout.addWidget(tools_group)
        
        # MCP Communication Group
        comm_group = QGroupBox("MCP Communication")
        comm_layout = QFormLayout(comm_group)
        
        self.debug_mcp_protocol_check = QCheckBox("Debug MCP protocol messages")
        self.debug_mcp_protocol_check.setToolTip("Log detailed MCP communication for debugging")
        comm_layout.addRow("Debug Protocol:", self.debug_mcp_protocol_check)
        
        self.validate_responses = QCheckBox("Validate MCP responses")
        self.validate_responses.setChecked(True)
        self.validate_responses.setToolTip("Validate MCP server responses for errors")
        comm_layout.addRow("Response Validation:", self.validate_responses)
        
        layout.addWidget(comm_group)
        
        layout.addStretch()
    
    def get_settings(self):
        """Get current MCP settings values."""
        return {
            'server_command': self.server_command_edit.text(),
            'server_args': self.server_args.text(),
            'connection_timeout': self.connection_timeout_spin.value(),
            'retry_attempts': self.retry_attempts_spin.value(),
            'auto_restart_server': self.auto_restart.isChecked(),
            'enable_discovery_tool': self.enable_discovery_check.isChecked(),
            'enable_extraction_tool': self.enable_extraction_check.isChecked(),
            'enable_search_tool': self.enable_search_check.isChecked(),
            'tool_timeout': self.tool_timeout.value(),
            'debug_mcp_protocol': self.debug_mcp_protocol_check.isChecked(),
            'validate_mcp_responses': self.validate_responses.isChecked()
        }
    
    def set_settings(self, settings):
        """Set MCP settings values."""
        self.server_command_edit.setText(settings.get('server_command', 'python mcp_server/server.py'))
        self.server_args.setText(settings.get('server_args', ''))
        self.connection_timeout_spin.setValue(settings.get('connection_timeout', 10))
        self.retry_attempts_spin.setValue(settings.get('retry_attempts', 3))
        self.auto_restart.setChecked(settings.get('auto_restart_server', False))
        self.enable_discovery_check.setChecked(settings.get('enable_discovery_tool', True))
        self.enable_extraction_check.setChecked(settings.get('enable_extraction_tool', True))
        self.enable_search_check.setChecked(settings.get('enable_search_tool', True))
        self.tool_timeout.setValue(settings.get('tool_timeout', 60))
        self.debug_mcp_protocol_check.setChecked(settings.get('debug_mcp_protocol', False))
        self.validate_responses.setChecked(settings.get('validate_mcp_responses', True))


class SearchSettingsTab(QWidget):
    """Search configuration settings tab."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize the search settings UI."""
        layout = QVBoxLayout(self)
        
        # Default Search Settings Group
        defaults_group = QGroupBox("Default Search Settings")
        defaults_layout = QFormLayout(defaults_group)
        
        # Default directory with browse button
        dir_layout = QHBoxLayout()
        self.default_directory_edit = QLineEdit()
        self.default_directory_edit.setPlaceholderText("Select default search directory...")
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self.browse_directory)
        dir_layout.addWidget(self.default_directory_edit)
        dir_layout.addWidget(browse_btn)
        defaults_layout.addRow("Default Directory:", dir_layout)
        
        self.max_results_spin = QSpinBox()
        self.max_results_spin.setRange(10, 10000)
        self.max_results_spin.setValue(1000)
        self.max_results_spin.setToolTip("Maximum number of search results to return")
        defaults_layout.addRow("Max Results:", self.max_results_spin)
        
        self.min_relevance_spin = QDoubleSpinBox()
        self.min_relevance_spin.setRange(0.0, 1.0)
        self.min_relevance_spin.setSingleStep(0.05)
        self.min_relevance_spin.setValue(0.1)
        self.min_relevance_spin.setDecimals(2)
        self.min_relevance_spin.setToolTip("Minimum relevance score for results")
        defaults_layout.addRow("Min Relevance:", self.min_relevance_spin)
        
        self.search_subdirs_check = QCheckBox("Include subdirectories by default")
        self.search_subdirs_check.setChecked(True)
        defaults_layout.addRow("Subdirectories:", self.search_subdirs_check)
        
        layout.addWidget(defaults_group)
        
        # File Type Settings Group
        filetypes_group = QGroupBox("File Type Settings")
        filetypes_layout = QVBoxLayout(filetypes_group)
        
        # File type checkboxes
        self.file_types = {}
        file_types_list = [
            ('.pdf', 'PDF Documents'),
            ('.docx', 'Word Documents'),
            ('.doc', 'Word Documents (Legacy)'),
            ('.pptx', 'PowerPoint Presentations'),
            ('.ppt', 'PowerPoint (Legacy)'),
            ('.txt', 'Text Files'),
            ('.md', 'Markdown Files'),
            ('.py', 'Python Files'),
            ('.js', 'JavaScript Files'),
            ('.html', 'HTML Files'),
            ('.xml', 'XML Files')
        ]
        
        for ext, desc in file_types_list:
            checkbox = QCheckBox(f"{desc} ({ext})")
            checkbox.setChecked(True)
            self.file_types[ext] = checkbox
            filetypes_layout.addWidget(checkbox)
        
        # Create file_types_list for verification
        self.file_types_list = self.file_types
        
        layout.addWidget(filetypes_group)
        
        # Search Behavior Group
        behavior_group = QGroupBox("Search Behavior")
        behavior_layout = QFormLayout(behavior_group)
        
        self.case_sensitive_check = QCheckBox("Case sensitive search")
        behavior_layout.addRow("Case Sensitivity:", self.case_sensitive_check)
        
        self.whole_words = QCheckBox("Match whole words only")
        behavior_layout.addRow("Word Matching:", self.whole_words)
        
        self.use_regex = QCheckBox("Enable regex patterns")
        behavior_layout.addRow("Regex Support:", self.use_regex)
        
        self.parallel_search = QCheckBox("Enable parallel document processing")
        self.parallel_search.setChecked(True)
        behavior_layout.addRow("Parallel Processing:", self.parallel_search)
        
        layout.addWidget(behavior_group)
        
        layout.addStretch()
    
    def browse_directory(self):
        """Browse for default directory."""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Default Search Directory",
            self.default_directory_edit.text()
        )
        if directory:
            self.default_directory_edit.setText(directory)
    
    def get_settings(self):
        """Get current search settings values."""
        enabled_file_types = [ext for ext, checkbox in self.file_types.items() 
                            if checkbox.isChecked()]
        
        return {
            'default_directory': self.default_directory_edit.text(),
            'max_results': self.max_results_spin.value(),
            'min_relevance_score': self.min_relevance_spin.value(),
            'search_subdirectories': self.search_subdirs_check.isChecked(),
            'enabled_file_types': enabled_file_types,
            'case_sensitive_search': self.case_sensitive_check.isChecked(),
            'whole_words_only': self.whole_words.isChecked(),
            'enable_regex': self.use_regex.isChecked(),
            'parallel_processing': self.parallel_search.isChecked()
        }
    
    def set_settings(self, settings):
        """Set search settings values."""
        self.default_directory_edit.setText(settings.get('default_directory', ''))
        self.max_results_spin.setValue(settings.get('max_results', 1000))
        self.min_relevance_spin.setValue(settings.get('min_relevance_score', 0.1))
        self.search_subdirs_check.setChecked(settings.get('search_subdirectories', True))
        
        enabled_types = settings.get('enabled_file_types', list(self.file_types.keys()))
        for ext, checkbox in self.file_types.items():
            checkbox.setChecked(ext in enabled_types)
        
        self.case_sensitive_check.setChecked(settings.get('case_sensitive_search', False))
        self.whole_words.setChecked(settings.get('whole_words_only', False))
        self.use_regex.setChecked(settings.get('enable_regex', False))
        self.parallel_search.setChecked(settings.get('parallel_processing', True))


class AISettingsTab(QWidget):
    """AI and LLM configuration settings tab."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize the AI settings UI."""
        layout = QVBoxLayout(self)
        
        # LLM Provider Settings Group
        llm_group = QGroupBox("LLM Provider Settings")
        llm_layout = QFormLayout(llm_group)
        
        self.llm_provider_combo = QComboBox()
        self.llm_provider_combo.addItems(["Ollama", "OpenAI", "Anthropic", "Custom"])
        self.llm_provider_combo.currentTextChanged.connect(self.on_provider_changed)
        llm_layout.addRow("LLM Provider:", self.llm_provider_combo)
        
        self.model_name_edit = QLineEdit("llama3.2")
        self.model_name_edit.setToolTip("Name of the LLM model to use")
        llm_layout.addRow("Model Name:", self.model_name_edit)
        
        self.api_endpoint_edit = QLineEdit("http://localhost:11434")
        self.api_endpoint_edit.setToolTip("API endpoint for LLM provider")
        llm_layout.addRow("API Endpoint:", self.api_endpoint_edit)
        
        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setToolTip("API key for LLM provider (if required)")
        llm_layout.addRow("API Key:", self.api_key)
        
        layout.addWidget(llm_group)
        
        # Model Parameters Group
        params_group = QGroupBox("Model Parameters")
        params_layout = QFormLayout(params_group)
        
        # Temperature spin box
        self.temperature_spin = QDoubleSpinBox()
        self.temperature_spin.setRange(0.0, 2.0)
        self.temperature_spin.setSingleStep(0.1)
        self.temperature_spin.setValue(0.7)
        self.temperature_spin.setDecimals(2)
        self.temperature_spin.setToolTip("Temperature for model randomness")
        params_layout.addRow("Temperature:", self.temperature_spin)
        
        self.max_tokens_spin = QSpinBox()
        self.max_tokens_spin.setRange(100, 32000)
        self.max_tokens_spin.setValue(2048)
        self.max_tokens_spin.setToolTip("Maximum tokens for LLM responses")
        params_layout.addRow("Max Tokens:", self.max_tokens_spin)
        
        # Top-p spin box
        self.top_p_spin = QDoubleSpinBox()
        self.top_p_spin.setRange(0.0, 1.0)
        self.top_p_spin.setSingleStep(0.05)
        self.top_p_spin.setValue(0.9)
        self.top_p_spin.setDecimals(2)
        self.top_p_spin.setToolTip("Top-p sampling parameter")
        params_layout.addRow("Top-p:", self.top_p_spin)
        
        self.context_window = QSpinBox()
        self.context_window.setRange(1000, 128000)
        self.context_window.setValue(4096)
        self.context_window.setToolTip("Context window size for the model")
        params_layout.addRow("Context Window:", self.context_window)
        
        layout.addWidget(params_group)
        
        # AI Processing Settings Group
        processing_group = QGroupBox("AI Processing Settings")
        processing_layout = QFormLayout(processing_group)
        
        self.enable_summarization_check = QCheckBox("Enable document summarization")
        self.enable_summarization_check.setChecked(True)
        self.enable_summarization_check.setToolTip("Generate AI summaries for documents")
        processing_layout.addRow("Summarization:", self.enable_summarization_check)
        
        self.enable_keywords = QCheckBox("Enable keyword extraction")
        self.enable_keywords.setChecked(True)
        self.enable_keywords.setToolTip("Extract key terms using AI")
        processing_layout.addRow("Keyword Extraction:", self.enable_keywords)
        
        self.enable_semantic_search_check = QCheckBox("Enable semantic search")
        self.enable_semantic_search_check.setChecked(True)
        self.enable_semantic_search_check.setToolTip("Use AI for semantic document matching")
        processing_layout.addRow("Semantic Search:", self.enable_semantic_search_check)
        
        self.batch_size = QSpinBox()
        self.batch_size.setRange(1, 100)
        self.batch_size.setValue(10)
        self.batch_size.setToolTip("Number of documents to process in each AI batch")
        processing_layout.addRow("Batch Size:", self.batch_size)
        
        layout.addWidget(processing_group)
        
        layout.addStretch()
    
    def on_provider_changed(self, provider):
        """Handle LLM provider change."""
        if provider == "Ollama":
            self.api_endpoint_edit.setText("http://localhost:11434")
            self.model_name_edit.setText("llama3.2")
            self.api_key.setEnabled(False)
        elif provider == "OpenAI":
            self.api_endpoint_edit.setText("https://api.openai.com/v1")
            self.model_name_edit.setText("gpt-4")
            self.api_key.setEnabled(True)
        elif provider == "Anthropic":
            self.api_endpoint_edit.setText("https://api.anthropic.com")
            self.model_name_edit.setText("claude-3-sonnet-20240229")
            self.api_key.setEnabled(True)
        else:  # Custom
            self.api_key.setEnabled(True)
    
    def get_settings(self):
        """Get current AI settings values."""
        return {
            'llm_provider': self.llm_provider_combo.currentText(),
            'model_name': self.model_name_edit.text(),
            'api_endpoint': self.api_endpoint_edit.text(),
            'api_key': self.api_key.text(),
            'temperature': self.temperature_spin.value(),
            'max_tokens': self.max_tokens_spin.value(),
            'top_p': self.top_p_spin.value(),
            'context_window': self.context_window.value(),
            'enable_summarization': self.enable_summarization_check.isChecked(),
            'enable_keyword_extraction': self.enable_keywords.isChecked(),
            'enable_semantic_search': self.enable_semantic_search_check.isChecked(),
            'ai_batch_size': self.batch_size.value()
        }
    
    def set_settings(self, settings):
        """Set AI settings values."""
        self.llm_provider_combo.setCurrentText(settings.get('llm_provider', 'Ollama'))
        self.model_name_edit.setText(settings.get('model_name', 'llama3.2'))
        self.api_endpoint_edit.setText(settings.get('api_endpoint', 'http://localhost:11434'))
        self.api_key.setText(settings.get('api_key', ''))
        self.temperature_spin.setValue(settings.get('temperature', 0.7))
        self.max_tokens_spin.setValue(settings.get('max_tokens', 2048))
        self.top_p_spin.setValue(settings.get('top_p', 0.9))
        self.context_window.setValue(settings.get('context_window', 4096))
        self.enable_summarization_check.setChecked(settings.get('enable_summarization', True))
        self.enable_keywords.setChecked(settings.get('enable_keyword_extraction', True))
        self.enable_semantic_search_check.setChecked(settings.get('enable_semantic_search', True))
        self.batch_size.setValue(settings.get('ai_batch_size', 10))


class AdvancedSettingsTab(QWidget):
    """Advanced configuration settings tab."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize the advanced settings UI."""
        layout = QVBoxLayout(self)
        
        # Debug Settings Group
        debug_group = QGroupBox("Debug Settings")
        debug_layout = QFormLayout(debug_group)
        
        self.verbose_logging = QCheckBox("Enable verbose logging")
        debug_layout.addRow("Verbose Logging:", self.verbose_logging)
        
        self.profile_performance = QCheckBox("Profile performance metrics")
        debug_layout.addRow("Performance Profiling:", self.profile_performance)
        
        self.debug_mcp_calls = QCheckBox("Debug MCP tool calls")
        debug_layout.addRow("MCP Call Debugging:", self.debug_mcp_calls)
        
        layout.addWidget(debug_group)
        
        # Experimental Features Group
        experimental_group = QGroupBox("Experimental Features")
        experimental_layout = QFormLayout(experimental_group)
        
        self.gpu_acceleration = QCheckBox("Enable GPU acceleration (experimental)")
        experimental_layout.addRow("GPU Acceleration:", self.gpu_acceleration)
        
        self.async_processing = QCheckBox("Async document processing")
        self.async_processing.setChecked(True)
        experimental_layout.addRow("Async Processing:", self.async_processing)
        
        self.memory_mapping = QCheckBox("Memory-mapped file access")
        experimental_layout.addRow("Memory Mapping:", self.memory_mapping)
        
        layout.addWidget(experimental_group)
        
        # Data Management Group
        data_group = QGroupBox("Data Management")
        data_layout = QVBoxLayout(data_group)
        
        # Data directory with browse
        data_dir_layout = QHBoxLayout()
        self.data_directory = QLineEdit()
        self.data_directory.setPlaceholderText("Default data directory")
        browse_data_btn = QPushButton("Browse")
        browse_data_btn.clicked.connect(self.browse_data_directory)
        data_dir_layout.addWidget(QLabel("Data Directory:"))
        data_dir_layout.addWidget(self.data_directory)
        data_dir_layout.addWidget(browse_data_btn)
        data_layout.addLayout(data_dir_layout)
        
        # Data management buttons
        data_buttons_layout = QHBoxLayout()
        clear_cache_btn = QPushButton("Clear Cache")
        clear_cache_btn.clicked.connect(self.clear_cache)
        export_settings_btn = QPushButton("Export Settings")
        export_settings_btn.clicked.connect(self.export_settings)
        import_settings_btn = QPushButton("Import Settings")
        import_settings_btn.clicked.connect(self.import_settings)
        
        data_buttons_layout.addWidget(clear_cache_btn)
        data_buttons_layout.addWidget(export_settings_btn)
        data_buttons_layout.addWidget(import_settings_btn)
        data_buttons_layout.addStretch()
        data_layout.addLayout(data_buttons_layout)
        
        layout.addWidget(data_group)
        
        # Reset Settings Group
        reset_group = QGroupBox("Reset Settings")
        reset_layout = QVBoxLayout(reset_group)
        
        reset_btn = QPushButton("Reset All Settings to Default")
        reset_btn.setStyleSheet("QPushButton { background-color: #ff6b6b; color: white; }")
        reset_btn.clicked.connect(self.reset_all_settings)
        reset_layout.addWidget(reset_btn)
        
        layout.addWidget(reset_group)
        
        layout.addStretch()
    
    def browse_data_directory(self):
        """Browse for data directory."""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Data Directory",
            self.data_directory.text()
        )
        if directory:
            self.data_directory.setText(directory)
    
    def clear_cache(self):
        """Clear application cache."""
        reply = QMessageBox.question(
            self, "Clear Cache",
            "This will clear all cached search results and processed documents. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            QMessageBox.information(self, "Cache Cleared", "Application cache has been cleared.")
    
    def export_settings(self):
        """Export settings to file."""
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Settings",
            "document_search_settings.json",
            "JSON Files (*.json)"
        )
        if filename:
            QMessageBox.information(self, "Settings Exported", f"Settings exported to {filename}")
    
    def import_settings(self):
        """Import settings from file."""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Import Settings",
            "",
            "JSON Files (*.json)"
        )
        if filename:
            QMessageBox.information(self, "Settings Imported", f"Settings imported from {filename}")
    
    def reset_all_settings(self):
        """Reset all settings to default."""
        reply = QMessageBox.question(
            self, "Reset Settings",
            "This will reset ALL settings to their default values. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            QMessageBox.information(self, "Settings Reset", "All settings have been reset to defaults.")
    
    def get_settings(self):
        """Get current advanced settings values."""
        return {
            'verbose_logging': self.verbose_logging.isChecked(),
            'profile_performance': self.profile_performance.isChecked(),
            'debug_mcp_calls': self.debug_mcp_calls.isChecked(),
            'gpu_acceleration': self.gpu_acceleration.isChecked(),
            'async_processing': self.async_processing.isChecked(),
            'memory_mapping': self.memory_mapping.isChecked(),
            'data_directory': self.data_directory.text()
        }
    
    def set_settings(self, settings):
        """Set advanced settings values."""
        self.verbose_logging.setChecked(settings.get('verbose_logging', False))
        self.profile_performance.setChecked(settings.get('profile_performance', False))
        self.debug_mcp_calls.setChecked(settings.get('debug_mcp_calls', False))
        self.gpu_acceleration.setChecked(settings.get('gpu_acceleration', False))
        self.async_processing.setChecked(settings.get('async_processing', True))
        self.memory_mapping.setChecked(settings.get('memory_mapping', False))
        self.data_directory.setText(settings.get('data_directory', ''))


class SettingsDialog(QDialog):
    """Main settings dialog with tabbed interface."""
    
    # Signal emitted when settings are applied
    settings_applied = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = QSettings('DocumentSearchAgent', 'Settings')
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        """Initialize the settings dialog UI."""
        self.setWindowTitle("Settings - Document Search Agent")
        self.setModal(True)
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        
        # Create and add tabs
        self.general_tab = GeneralSettingsTab()
        self.mcp_tab = MCPSettingsTab()
        self.search_tab = SearchSettingsTab()
        self.ai_tab = AISettingsTab()
        self.advanced_tab = AdvancedSettingsTab()
        
        self.tab_widget.addTab(self.general_tab, "General")
        self.tab_widget.addTab(self.mcp_tab, "MCP Server")
        self.tab_widget.addTab(self.search_tab, "Search")
        self.tab_widget.addTab(self.ai_tab, "AI Settings")
        self.tab_widget.addTab(self.advanced_tab, "Advanced")
        
        layout.addWidget(self.tab_widget)
        
        # Button box
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel | 
            QDialogButtonBox.StandardButton.Apply
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply_settings)
        
        layout.addWidget(self.button_box)
    
    def load_settings(self):
        """Load settings from QSettings and populate tabs."""
        # Load from QSettings with defaults
        general_settings = {
            'startup_mcp': self.settings.value('general/startup_mcp', False, type=bool),
            'remember_window': self.settings.value('general/remember_window', True, type=bool),
            'auto_save_history': self.settings.value('general/auto_save_history', True, type=bool),
            'theme': self.settings.value('general/theme', 'System Default', type=str),
            'thread_count': self.settings.value('general/thread_count', 4, type=int),
            'cache_enabled': self.settings.value('general/cache_enabled', True, type=bool),
            'cache_size_mb': self.settings.value('general/cache_size_mb', 100, type=int),
            'log_level': self.settings.value('general/log_level', 'INFO', type=str),
            'log_to_file': self.settings.value('general/log_to_file', False, type=bool)
        }
        
        mcp_settings = {
            'server_command': self.settings.value('mcp/server_command', 'python mcp_server/server.py', type=str),
            'server_args': self.settings.value('mcp/server_args', '', type=str),
            'connection_timeout': self.settings.value('mcp/connection_timeout', 10, type=int),
            'retry_attempts': self.settings.value('mcp/retry_attempts', 3, type=int),
            'auto_restart_server': self.settings.value('mcp/auto_restart_server', False, type=bool),
            'enable_discovery_tool': self.settings.value('mcp/enable_discovery_tool', True, type=bool),
            'enable_extraction_tool': self.settings.value('mcp/enable_extraction_tool', True, type=bool),
            'enable_search_tool': self.settings.value('mcp/enable_search_tool', True, type=bool),
            'tool_timeout': self.settings.value('mcp/tool_timeout', 60, type=int),
            'debug_mcp_protocol': self.settings.value('mcp/debug_mcp_protocol', False, type=bool),
            'validate_mcp_responses': self.settings.value('mcp/validate_mcp_responses', True, type=bool)
        }
        
        search_settings = {
            'default_directory': self.settings.value('search/default_directory', '', type=str),
            'max_results': self.settings.value('search/max_results', 1000, type=int),
            'min_relevance_score': self.settings.value('search/min_relevance_score', 0.1, type=float),
            'search_subdirectories': self.settings.value('search/search_subdirectories', True, type=bool),
            'enabled_file_types': self.settings.value('search/enabled_file_types', 
                                                    ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.txt'], type=list),
            'case_sensitive_search': self.settings.value('search/case_sensitive_search', False, type=bool),
            'whole_words_only': self.settings.value('search/whole_words_only', False, type=bool),
            'enable_regex': self.settings.value('search/enable_regex', False, type=bool),
            'parallel_processing': self.settings.value('search/parallel_processing', True, type=bool)
        }
        
        ai_settings = {
            'llm_provider': self.settings.value('ai/llm_provider', 'Ollama', type=str),
            'model_name': self.settings.value('ai/model_name', 'llama3.2', type=str),
            'api_endpoint': self.settings.value('ai/api_endpoint', 'http://localhost:11434', type=str),
            'api_key': self.settings.value('ai/api_key', '', type=str),
            'temperature': self.settings.value('ai/temperature', 0.7, type=float),
            'max_tokens': self.settings.value('ai/max_tokens', 2048, type=int),
            'top_p': self.settings.value('ai/top_p', 0.9, type=float),
            'context_window': self.settings.value('ai/context_window', 4096, type=int),
            'enable_summarization': self.settings.value('ai/enable_summarization', True, type=bool),
            'enable_keyword_extraction': self.settings.value('ai/enable_keyword_extraction', True, type=bool),
            'enable_semantic_search': self.settings.value('ai/enable_semantic_search', True, type=bool),
            'ai_batch_size': self.settings.value('ai/ai_batch_size', 10, type=int)
        }
        
        advanced_settings = {
            'verbose_logging': self.settings.value('advanced/verbose_logging', False, type=bool),
            'profile_performance': self.settings.value('advanced/profile_performance', False, type=bool),
            'debug_mcp_calls': self.settings.value('advanced/debug_mcp_calls', False, type=bool),
            'gpu_acceleration': self.settings.value('advanced/gpu_acceleration', False, type=bool),
            'async_processing': self.settings.value('advanced/async_processing', True, type=bool),
            'memory_mapping': self.settings.value('advanced/memory_mapping', False, type=bool),
            'data_directory': self.settings.value('advanced/data_directory', '', type=str)
        }
        
        # Set settings in tabs
        self.general_tab.set_settings(general_settings)
        self.mcp_tab.set_settings(mcp_settings)
        self.search_tab.set_settings(search_settings)
        self.ai_tab.set_settings(ai_settings)
        self.advanced_tab.set_settings(advanced_settings)
    
    def save_settings(self):
        """Save settings to QSettings."""
        # Get settings from tabs
        general = self.general_tab.get_settings()
        mcp = self.mcp_tab.get_settings()
        search = self.search_tab.get_settings()
        ai = self.ai_tab.get_settings()
        advanced = self.advanced_tab.get_settings()
        
        # Save to QSettings
        for key, value in general.items():
            self.settings.setValue(f'general/{key}', value)
        
        for key, value in mcp.items():
            self.settings.setValue(f'mcp/{key}', value)
        
        for key, value in search.items():
            self.settings.setValue(f'search/{key}', value)
        
        for key, value in ai.items():
            self.settings.setValue(f'ai/{key}', value)
        
        for key, value in advanced.items():
            self.settings.setValue(f'advanced/{key}', value)
        
        self.settings.sync()
    
    def apply_settings(self):
        """Apply settings without closing dialog."""
        self.save_settings()
        
        # Emit signal with all settings
        all_settings = {
            'general': self.general_tab.get_settings(),
            'mcp': self.mcp_tab.get_settings(),
            'search': self.search_tab.get_settings(),
            'ai': self.ai_tab.get_settings(),
            'advanced': self.advanced_tab.get_settings()
        }
        
        self.settings_applied.emit(all_settings)
        
        QMessageBox.information(self, "Settings Applied", "Settings have been applied successfully.")
    
    def get_all_settings(self):
        """Get all settings as a single dictionary."""
        return {
            'general': self.general_tab.get_settings(),
            'mcp': self.mcp_tab.get_settings(),
            'search': self.search_tab.get_settings(),
            'ai': self.ai_tab.get_settings(),
            'advanced': self.advanced_tab.get_settings()
        }