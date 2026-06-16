"""
LangChain + Gemini AI agent for data analysis conversations.
"""

import json
import pandas as pd
from typing import Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from config.settings import GEMINI_MODEL, GEMINI_TEMPERATURE, GEMINI_MAX_TOKENS, CONTEXT_SAMPLE_ROWS
from ai.prompt_templates import (
    CHART_SUGGESTION_PROMPT,
    KPI_ANALYSIS_PROMPT,
    REPORT_SUMMARY_PROMPT,
)


class GeminiDataAgent:
    """
    LangChain-powered Gemini agent with conversation memory
    for data analysis queries.
    """

    def __init__(self, api_key: str, df: pd.DataFrame, filename: str = "dataset"):
        self.api_key = api_key
        self.df = df
        self.filename = filename
        self.chat_history = []   # list of (HumanMessage, AIMessage) tuples

        self.llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=api_key,
            temperature=GEMINI_TEMPERATURE,
            max_output_tokens=GEMINI_MAX_TOKENS,
        )

        self._schema_info = self._build_schema_info()
        self._stats_summary = self._build_stats_summary()
        self._system_context = self._build_system_context()

    def _build_schema_info(self) -> str:
        lines = [
            f"Filename: {self.filename}",
            f"Shape: {self.df.shape[0]} rows × {self.df.shape[1]} columns",
            "",
            "Columns:",
        ]
        for col in self.df.columns:
            dtype = str(self.df[col].dtype)
            null_count = int(self.df[col].isnull().sum())
            lines.append(f"  - {col} ({dtype}) — {null_count} nulls")
        return "\n".join(lines)

    def _build_stats_summary(self) -> str:
        try:
            return self.df.describe(include="all").round(2).to_string()
        except Exception:
            return "Statistical summary unavailable."

    def _build_system_context(self) -> str:
        sample = self.df.head(CONTEXT_SAMPLE_ROWS).to_string(index=False)
        return (
            f"You are an expert data analyst AI assistant analyzing the dataset '{self.filename}'.\n\n"
            f"SCHEMA:\n{self._schema_info}\n\n"
            f"SAMPLE DATA:\n{sample}\n\n"
            f"STATS:\n{self._stats_summary}\n\n"
            "Answer questions accurately, referencing specific data when possible. "
            "Format responses with markdown for readability."
        )

    def analyze_query(self, user_query: str) -> str:
        """Process a natural language query. Returns AI response string."""
        try:
            messages = [SystemMessage(content=self._system_context)]

            # Add last 8 messages of history
            for human_msg, ai_msg in self.chat_history[-4:]:
                messages.append(human_msg)
                messages.append(ai_msg)

            messages.append(HumanMessage(content=user_query))

            response = self.llm.invoke(messages)
            answer = response.content

            # Store in history
            self.chat_history.append((
                HumanMessage(content=user_query),
                AIMessage(content=answer),
            ))

            return answer

        except Exception as e:
            return f"⚠️ Analysis failed: {str(e)}\n\nPlease check your API key and try again."

    def suggest_chart(self, user_query: str) -> Optional[dict]:
        """Ask Gemini to suggest best chart type for a query."""
        columns_info = "\n".join([
            f"- {col} ({dtype}) — {'numeric' if pd.api.types.is_numeric_dtype(self.df[col]) else 'categorical'}"
            for col, dtype in zip(self.df.columns, self.df.dtypes)
        ])

        prompt = CHART_SUGGESTION_PROMPT.format(
            columns_info=columns_info,
            user_query=user_query,
        )

        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            content = response.content.strip()

            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            return json.loads(content)
        except Exception:
            return None

    def analyze_kpis(self, kpi_data: str, context: str = "") -> str:
        prompt = KPI_ANALYSIS_PROMPT.format(kpi_data=kpi_data, context=context)
        try:
            response = self.llm.invoke([
                SystemMessage(content=self._system_context),
                HumanMessage(content=prompt),
            ])
            return response.content
        except Exception as e:
            return f"KPI analysis unavailable: {str(e)}"

    def generate_report_summary(self, kpi_summary: str, insights_summary: str, date: str) -> str:
        prompt = REPORT_SUMMARY_PROMPT.format(
            filename=self.filename,
            date=date,
            kpi_summary=kpi_summary,
            insights_summary=insights_summary,
        )
        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            return f"Summary unavailable: {str(e)}"

    def clear_memory(self):
        self.chat_history = []
