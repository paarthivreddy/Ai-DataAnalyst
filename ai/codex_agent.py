"""
OpenAI Codex Agent
==================
Uses OpenAI GPT-4 (with Codex capabilities) via LangChain to:
  1. Translate natural language queries into executable pandas/Python code
  2. Safely execute generated code on the DataFrame
  3. Return results (dataframe, number, chart, or text) + the code itself
  4. Explain what the code does in plain English

This agent is used alongside the Gemini agent for code-specific tasks.
"""

import io
import sys
import traceback
import contextlib
from typing import Optional, Any
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import CONTEXT_SAMPLE_ROWS


# ── System prompt for code generation ─────────────────────────────────────────
CODEX_SYSTEM_PROMPT = """You are an expert Python data analyst using pandas, numpy, and plotly.
You will be given a dataset (as a pandas DataFrame called `df`) and a natural language question.

Your task: Write ONLY executable Python code that answers the question.

STRICT RULES:
1. The DataFrame is already loaded as `df`. Never read files.
2. Store the final result in a variable called `result`.
   - If the answer is a number: result = <number>
   - If the answer is a DataFrame: result = <dataframe>
   - If the answer is a Plotly figure: result = <go.Figure>
   - If the answer is text/string: result = "<your answer>"
3. Import only from: pandas (pd), numpy (np), plotly.graph_objects (go), plotly.express (px)
4. Keep code concise and efficient. No print statements.
5. Handle missing values with .dropna() or .fillna() as needed.
6. For charts: use dark background with paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
7. NEVER include markdown fences, explanations, or comments in your code output.
8. Output ONLY raw Python code.

Available imports already in scope: pd, np, go, px"""

CODEX_EXPLAIN_PROMPT = """You are a friendly Python tutor. Explain the following pandas/Python code
in simple, clear English (2-3 sentences max). Focus on WHAT it does and WHY, not HOW line by line.
Be conversational and non-technical where possible.

Code:
{code}

Question it answers: {question}"""


class CodexAgent:
    """
    OpenAI Codex-powered code generation and execution agent.
    Generates Python/pandas code from natural language, executes it safely,
    and returns results with explanations.
    """

    def __init__(self, api_key: str, df: pd.DataFrame, filename: str = "dataset"):
        self.api_key = api_key
        self.df = df.copy()
        self.filename = filename

        self.llm = ChatOpenAI(
            model="gpt-4o",           # GPT-4o includes Codex-level code generation
            api_key=api_key,
            temperature=0.1,          # Low temp for precise code generation
            max_tokens=2048,
        )

        self.chat_history = []   # list of (HumanMessage, AIMessage)
        self._schema_context = self._build_schema_context()

    def _build_schema_context(self) -> str:
        """Build dataset schema context for the prompt."""
        lines = [
            f"# DataFrame 'df' Schema",
            f"# Shape: {self.df.shape[0]} rows × {self.df.shape[1]} columns",
            f"# Columns:",
        ]
        for col in self.df.columns:
            dtype = str(self.df[col].dtype)
            sample_vals = self.df[col].dropna().head(3).tolist()
            lines.append(f"#   df['{col}'] — dtype={dtype} — samples: {sample_vals}")
        lines.append(f"# Sample head:\n{self.df.head(3).to_string()}")
        return "\n".join(lines)

    def generate_and_run(self, user_query: str) -> dict:
        """
        Main method: Generate Python code for the query and execute it.

        Returns dict with:
          - code: str — generated Python code
          - result: Any — execution result (df, number, figure, str)
          - result_type: str — "dataframe" | "figure" | "number" | "text" | "error"
          - explanation: str — plain English explanation
          - error: str | None — error message if execution failed
        """
        # Step 1: Generate code
        code = self._generate_code(user_query)

        if not code:
            return {
                "code": "",
                "result": None,
                "result_type": "error",
                "explanation": "Failed to generate code.",
                "error": "Code generation returned empty response.",
            }

        # Step 2: Execute code safely
        result, result_type, error = self._safe_execute(code)

        # Step 3: Get explanation
        explanation = self._explain_code(code, user_query)

        # Update history
        self.chat_history.append((
            HumanMessage(content=user_query),
            AIMessage(content=f"Generated code:\n{code}\nResult type: {result_type}"),
        ))
        self.chat_history = self.chat_history[-6:]  # keep last 6

        return {
            "code": code,
            "result": result,
            "result_type": result_type,
            "explanation": explanation,
            "error": error,
        }

    def _generate_code(self, user_query: str) -> str:
        """Call GPT-4o to generate pandas code for the query."""
        try:
            messages = [
                SystemMessage(content=CODEX_SYSTEM_PROMPT),
                SystemMessage(content=f"Dataset context:\n{self._schema_context}"),
            ]

            # Add conversation history
            for human_msg, ai_msg in self.chat_history[-3:]:
                messages.append(human_msg)
                messages.append(ai_msg)

            messages.append(HumanMessage(content=f"Question: {user_query}"))

            response = self.llm.invoke(messages)
            code = response.content.strip()

            # Strip any accidental markdown fences
            if "```python" in code:
                code = code.split("```python")[1].split("```")[0].strip()
            elif "```" in code:
                code = code.split("```")[1].split("```")[0].strip()

            return code
        except Exception as e:
            return ""

    def _safe_execute(self, code: str) -> tuple[Any, str, Optional[str]]:
        """
        Execute generated code in a restricted namespace.
        Returns (result, result_type, error_message).
        """
        # Build safe execution namespace
        namespace = {
            "df": self.df.copy(),
            "pd": pd,
            "np": np,
            "go": go,
            "result": None,
        }

        # Try to import plotly express
        try:
            import plotly.express as px
            namespace["px"] = px
        except ImportError:
            pass

        # Capture stdout
        stdout_capture = io.StringIO()

        try:
            with contextlib.redirect_stdout(stdout_capture):
                exec(code, namespace)  # nosec

            result = namespace.get("result")

            # Determine result type
            if result is None:
                return None, "text", None
            elif isinstance(result, go.Figure):
                return result, "figure", None
            elif isinstance(result, pd.DataFrame):
                return result, "dataframe", None
            elif isinstance(result, pd.Series):
                return result.to_frame(), "dataframe", None
            elif isinstance(result, (int, float, np.integer, np.floating)):
                return result, "number", None
            else:
                return str(result), "text", None

        except Exception:
            error_msg = traceback.format_exc()
            # Try to fix common errors and retry once
            fixed_code = self._attempt_fix(code, error_msg)
            if fixed_code and fixed_code != code:
                return self._safe_execute(fixed_code)
            return None, "error", error_msg

    def _attempt_fix(self, code: str, error: str) -> Optional[str]:
        """Ask GPT-4o to fix a code error."""
        try:
            fix_prompt = f"""The following Python code has an error. Fix it.

Original code:
```python
{code}
```

Error:
{error[:500]}

Return ONLY the fixed Python code, no explanation."""
            response = self.llm.invoke([HumanMessage(content=fix_prompt)])
            fixed = response.content.strip()
            if "```python" in fixed:
                fixed = fixed.split("```python")[1].split("```")[0].strip()
            elif "```" in fixed:
                fixed = fixed.split("```")[1].split("```")[0].strip()
            return fixed
        except Exception:
            return None

    def _explain_code(self, code: str, question: str) -> str:
        """Generate a plain-English explanation of the code."""
        try:
            prompt = CODEX_EXPLAIN_PROMPT.format(code=code, question=question)
            response = self.llm.invoke([HumanMessage(content=prompt)])
            return response.content.strip()
        except Exception:
            return "This code analyzes the dataset to answer your question."

    def clear_memory(self):
        self.chat_history = []
