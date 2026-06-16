# 🤖 AI Data Analyst Agent

A production-ready, AI-powered Data Analyst Agent built with **Python**, **Streamlit**, **LangChain**, **Google Gemini API**, **Pandas**, and **Plotly**.

Upload any CSV or Excel file and instantly get:
- 📊 Auto-generated KPI Dashboard
- 💬 Natural Language Q&A Chat (powered by Gemini)
- 📈 Interactive Plotly Visualizations
- 💡 AI Business Insights & Recommendations
- 📄 Downloadable PDF & Excel Reports

---

## 🏗️ Project Structure

```
AI_Data_Analyst/
├── app.py                    # Main Streamlit entry point
├── requirements.txt          # Python dependencies
├── .env                      # API keys (do not commit)
├── README.md                 # This file
│
├── agents/
│   └── data_agent.py         # LangChain + Gemini AI agent
│
├── utils/
│   ├── loader.py             # File validation & loading
│   ├── profiling.py          # Dataset profiling & EDA
│   ├── charts.py             # Plotly chart factory
│   └── insights.py           # AI business insights
│
├── reports/
│   ├── pdf_report.py         # ReportLab PDF generation
│   └── excel_report.py       # openpyxl Excel report
│
└── data/
    └── sample.csv            # Sample dataset for testing
```

---

## 🚀 Quick Start

### 1. Clone / Download the project

```bash
cd AI_Data_Analyst
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your Gemini API Key

Get a free key at https://aistudio.google.com/

Edit `.env`:
```
GEMINI_API_KEY=your_actual_key_here
```

### 5. Run the app

```bash
streamlit run app.py
```

Open your browser at **http://localhost:8501**

---

## 🔑 Getting a Gemini API Key

1. Go to [Google AI Studio](https://aistudio.google.com/)
2. Sign in with your Google account
3. Click **"Get API Key"** → **"Create API key"**
4. Copy the key into your `.env` file or paste it in the sidebar

---

## 🧪 Sample Prompts to Try

### General Analysis
- "Give me a summary of this dataset"
- "What are the key trends in this data?"
- "How many unique values are in each column?"

### Statistical Queries
- "What is the average value of [column]?"
- "Show me the top 10 rows by [column]"
- "What is the correlation between [col1] and [col2]?"
- "Which column has the most missing values?"

### Business Insights
- "What are the best performing categories?"
- "Are there any anomalies or outliers in the data?"
- "What revenue opportunities can you identify?"
- "What are the main risk indicators?"

### Visualization Requests
- "Show me a bar chart of the top categories"
- "Plot the distribution of [column]"
- "Create a correlation heatmap"
- "Show me a trend line over time"

### Filtering & Exploration
- "Filter rows where [column] > 100"
- "Group by [column] and show the sum of [metric]"
- "What percentage of records have missing values?"

---

## ⚙️ Configuration

| Variable | Description | Default |
|---|---|---|
| `GEMINI_API_KEY` | Google Gemini API key | Required |
| Max file size | Upload limit | 50 MB |
| Supported formats | CSV, XLSX | — |

---

## 🔒 Security

- File type whitelist (CSV/XLSX only)
- 50 MB file size limit
- Sandboxed code execution (restricted namespace)
- No arbitrary imports allowed in AI-generated code
- Graceful error handling throughout

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `pandas` | Data manipulation |
| `numpy` | Numerical computing |
| `plotly` | Interactive charts |
| `google-generativeai` | Gemini API |
| `langchain` | LLM orchestration |
| `langchain-google-genai` | LangChain Gemini adapter |
| `openpyxl` | Excel file I/O |
| `reportlab` | PDF generation |
| `scipy` | Statistical analysis |
| `chardet` | Encoding detection |
| `seaborn` | Color palettes |
| `matplotlib` | Chart rendering |

---

## 🤝 Contributing

PRs welcome! Please open an issue first to discuss what you'd like to change.

---

## 📄 License

MIT License — free to use, modify, and distribute.
