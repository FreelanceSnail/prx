# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PRX (Paired Ratio eXplorer) is a financial analysis tool for statistical arbitrage research. It analyzes ratio changes between two time series based on mean reversion theory, generating interactive HTML reports with technical indicators.

**New**: The codebase has been refactored with a modern layered architecture while maintaining backward compatibility. The refactored version (`prx_refactored.py`) offers improved modularity, additional technical indicators, and enhanced error handling.

## Development Commands

```bash
# Create python venv
python3 -m venv .venv

# Change to .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the original version (for comparison)
python prx.py input.csv output.html

# Run the refactored version (recommended)
python prx_refactored.py input.csv output.html

# Run with custom parameters
python prx_refactored.py input.csv output.html --window 30 --bb-k 2.5 --table-rows 50

# Run with verbose output
python prx_refactored.py input.csv output.html --verbose
```

## Architecture

The project now follows a modern layered architecture with separation of concerns:

### Refactored Architecture (Recommended)

```
prx_refactored.py (Main Controller)
├── data_loader.py (Data Layer)
├── algorithms.py (Algorithm Layer)  
└── visualization.py (Presentation Layer)
```

#### Core Modules

**Data Layer (data_loader.py)**
- **DataLoader**: CSV parsing, date formatting, data validation
- **Features**: Automatic column inference, flexible date parsing, data quality checks

**Algorithm Layer (algorithms.py)**
- **TechnicalIndicators**: Bollinger Bands, RSI, MACD, Stochastic
- **Analysis**: Mean reversion analysis, trading signal generation, performance metrics
- **Features**: Multiple technical indicators, statistical analysis, signal generation

**Visualization Layer (visualization.py)**
- **ChartBuilder**: Interactive Plotly charts with subplots
- **ReportGenerator**: Enhanced HTML reports with styling and interactivity
- **Features**: Professional charts, responsive design, export functionality

**Main Controller (prx_refactored.py)**
- **PRXAnalyzer**: Coordinates all modules, handles CLI, error management
- **Features**: Progress tracking, verbose output, comprehensive error handling

### Original Architecture (Legacy)

The project also maintains the original single-file version (`prx.py`) for comparison:

- **load_data()**: Handles CSV parsing, date formatting, and column inference
- **compute_indicators()**: Calculates ratio, moving averages, and Bollinger Bands
- **build_figure()**: Creates interactive Plotly visualization with subplots
- **main()**: Command-line interface and orchestration

### Data Processing Pipeline

1. **Input**: CSV with 3 columns (date, asset1, asset2)
2. **Processing**: Ratio calculation → Technical indicators → Visualization
3. **Output**: Interactive HTML report with charts and data table

### Key Parameters

- `--window`: Rolling window length for moving averages (default: 20)
- `--bb-k`: Bollinger Band multiplier (default: 2.0)
- `--table-rows`: Number of recent rows to display in table (default: 20)
- `--date-format`: Date parsing format (default: %Y%m%d)

## Technical Implementation

### Dependencies
- **pandas**: Data manipulation and time series handling
- **numpy**: Numerical computations
- **plotly**: Interactive visualization with subplots

### Data Handling
- Automatic column inference (defaults to first 3 columns)
- Flexible date parsing with custom format support
- Robust error handling for invalid data (errors='coerce')
- Automatic sorting and indexing by date

### Visualization Features
- Dual-subplot layout: 70% chart, 30% data table
- Bollinger Bands with shaded area between upper/lower bounds
- Interactive hover functionality with unified x-axis
- Responsive design with Plotly white template

### Financial Analysis
- Ratio calculation: asset1 / asset2
- Moving average with configurable window
- Standard deviation and Bollinger Band calculation
- Mean reversion analysis framework

## Development Notes

### Refactored Version (Recommended)
- **Modular Architecture**: Clean separation of concerns across modules
- **Enhanced Features**: Additional technical indicators (MACD, Stochastic, etc.)
- **Improved Error Handling**: Comprehensive validation and error management
- **Progress Tracking**: Verbose mode for detailed processing information
- **Testable Design**: Each module can be unit tested independently
- **Extensible**: Easy to add new indicators, data sources, or visualizations

### Usage Examples

```bash
# Basic analysis with refactoring
python prx_refactored.py sample.csv output.html --verbose

# Advanced analysis with custom parameters
python prx_refactored.py data.csv report.html --window 25 --bb-k 2.2 --table-rows 30

# Compare with original version
python prx.py sample.csv output_original.html
python prx_refactored.py sample.csv output_refactored.html
```

### Legacy Version
- Original single-file version (`prx.py`) maintained for comparison
- Same core functionality but without modular benefits
- No longer actively developed

### Code Quality
- Type hints used throughout all modules
- Comprehensive docstrings for all functions
- Error handling with informative messages
- Logging and progress indicators
- Both Chinese and English documentation acceptable