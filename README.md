# 🏢 Reconciliation App

A comprehensive **Meter and Work Order Reconciliation Application** built with Streamlit for internal team use.

## ✨ Features

### 📊 Meter Reconciliation
- Upload 4 files: Assets, Service Points, Location Hierarchy, AVR Data
- Automated reconciliation logic
- Summary statistics and missing meter identification
- Excel export with detailed reports

### 📋 Work Order Reconciliation  
- Process AVR and KG work order files (CSV/Excel)
- Advanced filtering and categorization:
  - Closed & Billed in KG
  - Closed Not Billed in KG/not in KG
  - Open in AVR in KG/not in KG
  - Duplicate detection
- District-wise summary statistics
- Multi-sheet Excel export

## 🚀 Quick Start

### Local Installation
```bash
pip install -r requirements.txt
streamlit run app.py
```

### 🌐 Live Demo
[Access the deployed app here](your-streamlit-url-will-go-here)

## 📁 Project Structure
```
├── app.py                 # Main Streamlit application
├── reconcile_utils.py     # Work order reconciliation logic
├── meters/               
│   ├── __init__.py
│   └── meter_reconcile.py # Meter reconciliation logic
├── requirements.txt       # Dependencies
└── README.md             # This file
```

## 🎨 Features
- **Beautiful Blue Theme**: Professional Azure-inspired design
- **File Format Support**: CSV and Excel files
- **Real-time Processing**: Instant feedback and progress tracking
- **Comprehensive Reports**: Multi-sheet Excel downloads
- **Error Handling**: Robust validation and fallback mechanisms

## 🔧 Requirements
- Python 3.7+
- Streamlit
- Pandas
- NumPy
- OpenPyXL
- XlsxWriter

## 👥 Usage
1. **Select Tab**: Choose Meter or Work Order Reconciliation
2. **Upload Files**: Drag and drop your data files
3. **Process**: Click the process button
4. **Review**: Check summary statistics and preview data
5. **Download**: Get comprehensive Excel reports

## 🛡️ Security
- No data is stored permanently
- All processing happens in memory
- Files are automatically cleaned up after processing

---
*Built for internal reconciliation workflows*
