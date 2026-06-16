# 🤖 AI Data Analyst Agent

A **production-ready, AI-powered Data Analyst Agent** built with Python, Streamlit, LangChain, Google Gemini API, Pandas, and Plotly.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red) ![Gemini](https://img.shields.io/badge/Gemini-1.5_Pro-orange) ![LangChain](https://img.shields.io/badge/LangChain-0.2+-green)

---

## ✨ Features

| Feature | Description |
|---|---|
| 📂 **Smart Data Loading** | Upload CSV/XLSX with encoding detection, validation, and sanitization |
| 📊 **KPI Monitoring** | Auto-detect and display key metrics with trend indicators |
| 🔬 **Dataset Profiling** | Complete EDA: stats, correlations, outliers, quality score |
| 💬 **AI Chat** | Natural language queries powered by Gemini 1.5 Pro with memory |
| 📈 **Auto Visualizations** | 8 chart types auto-selected: bar, line, scatter, histogram, heatmap, pie, box, area |
| 💡 **Business Insights** | AI-generated findings, trends, risks, and recommendations |
| 📕 **PDF Reports** | Professional PDF with KPI cards, insights, and column profiles |
| 📗 **Excel Reports** | 6-sheet Excel workbook with styled tables and correlations |

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Your API Key
Get a free Gemini API key at [aistudio.google.com](https://aistudio.google.com/)

Either:
- Enter it directly in the app sidebar, OR
- Create a `.env` file:
```
GEMINI_API_KEY=your_key_here
```

### 3. Run the App
```bash
streamlit run app.py
```

The app opens at **http://localhost:8501**

---

## 📁 Project Structure

```
ai-dataanalyst/
├── app.py                      # Main Streamlit entry point
├── requirements.txt            # Dependencies
├── config/
│   └── settings.py             # App-wide configuration
├── core/
│   ├── data_loader.py          # Secure file loading
│   ├── data_profiler.py        # EDA & statistics
│   ├── kpi_engine.py           # KPI detection
│   └── session_manager.py      # Streamlit session state
├── ai/
│   ├── gemini_agent.py         # LangChain + Gemini
│   ├── prompt_templates.py     # Prompt engineering
│   └── insight_engine.py       # Business insight generation
├── visualizations/
│   ├── chart_factory.py        # Plotly chart types
│   └── auto_viz.py             # Auto chart selection
├── reports/
│   ├── pdf_generator.py        # FPDF2 PDF export
│   └── excel_generator.py      # openpyxl Excel export
└── ui/
    ├── sidebar.py              # Sidebar components
    ├── chat_interface.py       # AI chat UI
    ├── dashboard.py            # Main dashboard
    └── styles.css              # Dark-mode CSS
```

---

## 🎨 Tech Stack

- **Frontend**: Streamlit with custom dark-mode glassmorphism CSS
- **AI**: Google Gemini 1.5 Pro via LangChain
- **Data**: Pandas, NumPy, SciPy
- **Charts**: Plotly (Graph Objects + Express)
- **PDF**: FPDF2
- **Excel**: openpyxl
- **Encoding**: chardet

---

## 💡 Usage

1. **Upload** your CSV or Excel file via the sidebar
2. **Enter** your Gemini API key
3. Click **Run AI Analysis** to generate insights
4. Explore the **Dashboard** for KPIs and auto-charts
5. **Chat** with your data: *"What are the top revenue drivers?"*
6. View **Deep Analysis** for correlations and outliers
7. **Download** your PDF or Excel report

---

## 📸 Dashboard Tabs

| Tab | Contents |
|---|---|
| 📊 Dashboard | KPI cards, quality score, 6 auto-generated charts, AI insights |
| 💬 AI Chat | Multi-turn conversation with Gemini, charts generated from queries |
| 🔍 Deep Analysis | Correlation heatmap, box plots, outlier table, raw data explorer |
| 📄 Reports | PDF & Excel report generation and download |
