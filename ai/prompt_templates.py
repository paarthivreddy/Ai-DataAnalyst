"""
Prompt templates for the Gemini AI agent.
"""

DATA_ANALYSIS_PROMPT = """You are an expert data analyst AI assistant. You have been given a dataset with the following details:

**Dataset Overview:**
{schema_info}

**Sample Data (first {sample_rows} rows):**
{sample_data}

**Statistical Summary:**
{stats_summary}

Based on this dataset, please answer the user's question thoroughly, accurately, and helpfully.
When relevant:
- Reference specific column names and values from the data
- Provide quantitative insights with numbers
- Suggest relevant follow-up analyses
- Point out any anomalies or interesting patterns you notice
- Keep your response professional but easy to understand

User Question: {user_query}

Please provide a comprehensive, data-driven response:"""


INSIGHT_GENERATION_PROMPT = """You are a senior business intelligence analyst. Analyze the following dataset profile and generate actionable business insights.

**Dataset:** {filename}
**Shape:** {num_rows} rows × {num_cols} columns
**Columns:** {columns}

**Statistical Profile:**
{stats_summary}

**Correlation Highlights:**
{correlation_highlights}

**Outlier Information:**
{outlier_info}

Please generate a comprehensive business intelligence report with the following sections:

1. **🔑 Key Findings** (5-7 bullet points of the most important discoveries)
2. **📊 Data Patterns & Trends** (notable patterns in the data)
3. **⚠️ Anomalies & Risk Indicators** (outliers, missing data issues, unusual patterns)
4. **💰 Revenue & Growth Opportunities** (business opportunities based on the data)
5. **✅ Actionable Recommendations** (5 specific, data-driven recommendations)

Be specific, reference actual column names and values where possible. Format with clear markdown."""


CHART_SUGGESTION_PROMPT = """You are a data visualization expert. Given the following user query and dataset information, determine the best chart type and configuration.

**Dataset Columns:**
{columns_info}

**User Query:** {user_query}

Respond ONLY with a JSON object in this exact format (no other text):
{{
  "chart_type": "bar|line|scatter|histogram|pie|heatmap|box|area",
  "x_column": "column_name_or_null",
  "y_column": "column_name_or_null",
  "color_column": "column_name_or_null",
  "title": "Chart title",
  "reasoning": "brief explanation"
}}"""


KPI_ANALYSIS_PROMPT = """You are a KPI analyst. Analyze the following KPI metrics from the dataset and provide interpretation.

**KPI Metrics:**
{kpi_data}

**Dataset Context:** {context}

Provide a brief (3-4 sentence) executive summary of these KPIs, highlighting:
- Overall performance assessment
- Most significant metric and why
- Key concern if any
- One specific action to improve the weakest KPI"""


REPORT_SUMMARY_PROMPT = """You are writing an executive summary for a business intelligence report.

**Dataset:** {filename}
**Analysis Date:** {date}
**Key Metrics:** {kpi_summary}
**Top Insights:** {insights_summary}

Write a concise, professional executive summary (3-4 paragraphs) suitable for a C-suite audience.
Include: purpose, key findings, top recommendations, and expected business impact.
Be specific and data-driven."""
