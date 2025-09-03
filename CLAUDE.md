# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PRX (Paired Ratio eXplorer) is a financial analysis tool for statistical arbitrage research. It analyzes ratio changes between two time series based on mean reversion theory, generating interactive HTML reports with technical indicators.

## Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the main application
python prx.py input.csv output.html

# Run with custom parameters
python prx.py input.csv output.html --window 30 --bb-k 2.5 --table-rows 50
```

## Architecture

The project follows a simple single-file architecture with clear functional separation:

### Core Functions (prx.py)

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

- No formal testing framework - consider adding pytest for validation
- No linting configuration - consider adding flake8 or black
- Single-file architecture makes it easy to understand and modify
- Type hints are used throughout the codebase
- Chinese comments and documentation are acceptable in this codebase