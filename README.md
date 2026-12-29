# GlowTrend --- Beauty Analytics Agent

An LLM-powered beauty analytics agent built with **LangGraph**,
**PostgreSQL**, and **Python**.

GlowTrend lets users ask questions about beauty brands, products, and
customer reviews in natural language. The agent selects from predefined
database tools, retrieves data from PostgreSQL, and returns
Chinese-language analytical responses.

> **Project status:** The core agent workflow, SQL tools, automated
> tests, and an initial evaluation suite are implemented. The metrics
> below describe the current local test and evaluation runs.

## 1. Project Overview

GlowTrend explores how an LLM agent can interpret natural-language
analytical questions, select structured database tools, retrieve real
records, and explain results with clear scope and limitations.

The project focuses on: - Tool selection and argument extraction. -
PostgreSQL-backed data retrieval through predefined tools. - Multi-turn
conversation handling with LangGraph state and checkpointing. -
Analytical guardrails that discourage unsupported conclusions.

## 2. Tech Stack

  Area                  Technology
  --------------------- --------------
  Language              Python
  Agent orchestration   LangGraph
  Database              PostgreSQL
  Testing               pytest
  Version control       Git / GitHub

## 3. Dataset

The current PostgreSQL database contains:

  Table            Records
  ------------ -----------
  `brands`             304
  `products`         8,494
  `reviews`      1,094,411

The review dataset covers **2008-08-28 to 2023-03-21**. It is historical
review data, not a real-time representation of current market
performance.

Interpretation constraints: - Review count is not equivalent to sales
volume or market share. - Review volume alone does not establish that a
sample is representative. - Correlation must not be described as
causation. - Rating extremes must be interpreted together with the
review-count threshold and query scope.

Raw dataset files are not included in this repository. Prepare the data
and PostgreSQL database separately before running database-backed
workflows.

## 4. Agent Capabilities

The agent currently exposes predefined tools for:

  -----------------------------------------------------------------------
  Tool                                Purpose
  ----------------------------------- -----------------------------------
  `get_table_counts`                  Retrieve row counts for core
                                      database tables.

  `get_top_brands_by_reviews`         Rank brands by review count.

  `get_top_products_by_reviews`       Rank products by review count.

  `get_brand_rating_extremes`         Find highest- and lowest-rated
                                      brands under a minimum-review
                                      threshold, optionally restricted to
                                      the top N brands by review count.
  -----------------------------------------------------------------------

The agent is instructed to: - Select the appropriate tool for supported
analytical requests. - Extract and validate user-specified parameters. -
Distinguish review-count rankings from rating rankings. - State query
scope and minimum-review thresholds. - Report tool errors or empty
results rather than inventing data. - Reuse sufficient information from
the current conversation instead of unnecessarily repeating queries.

## 5. Agent Workflow

The LangGraph workflow uses an agent node and a tool node:

``` text
User question
     |
     v
 Agent node
     |
     v
Tool call required?
   /       \
 Yes        No
  |          |
  v          v
Tool node   End
  |
  v
Agent node
  |
  v
Final answer
```

Conditional routing determines whether a tool should execute or the
current turn should finish. A checkpointer is configured for
conversation state.

## 6. Repository Structure

``` text
GlowTrend/
├── app/
│   ├── agent.py
│   ├── db.py
│   ├── graph_agent.py
│   ├── llm.py
│   └── tools/
│       └── sql_tools.py
├── docs/
│   ├── data_quality_report.md
│   ├── data_validation_report.md
│   ├── duplicate_review_report.md
│   ├── relation_validation_report.md
│   └── schema_profile.md
├── evals/
│   ├── eval_cases.json
│   ├── eval_report.json
│   └── run_eval.py
├── scripts/
├── sql/
│   └── schema.sql
├── tests/
│   ├── test_graph_agent.py
│   └── test_sql_tools.py
├── .gitignore
└── README.md
```

## 7. Tests and Evaluation

### Automated tests

The current local test run completed successfully:

``` text
19 passed
```

Run the test suite from the project root on Windows:

``` cmd
.\.venv\Scripts\python.exe -m pytest -v
```

### Agent evaluation

The initial evaluation suite contains six cases:

  Metric                         Result
  ------------------------ ------------
  Total evaluation cases              6
  Tool selection             6/6 (100%)
  Parameter extraction       5/5 (100%)
  No-tool decision           1/1 (100%)

Run the evaluation from the project root:

``` cmd
.\.venv\Scripts\python.exe evals\run_eval.py
```

These figures describe the current six-case evaluation set; they are not
a guarantee of performance on all possible user questions.

## 8. Data Quality and Validation

The repository includes scripts and reports for: - Database schema
profiling. - Data quality checks. - Data validation. - Relationship
validation. - Candidate duplicate inspection and review.

See the `docs/` and `scripts/` directories for the corresponding reports
and checks.

## 9. Configuration and Running

GlowTrend requires a separately configured PostgreSQL database and an
LLM provider configuration.

Before running the interactive agent: 1. Install the Python dependencies
used by the project. 2. Configure database connection settings and LLM
credentials locally. 3. Ensure the PostgreSQL schema and required data
are available. 4. Run the application using the entry point and
configuration expected by the current source code.

Do not commit secrets, API keys, database passwords, `.env` files,
virtual environments, or raw datasets. The repository's `.gitignore`
excludes local environment and data files.

## 10. Current Scope and Next Steps

The current implementation establishes the database-tool layer,
LangGraph control flow, automated tests, and a first evaluation
baseline.

Potential next improvements: - Expand evaluation coverage with more
complex and ambiguous questions. - Evaluate answer quality beyond tool
selection and parameter extraction. - Add analytical visualizations for
query results. - Improve error handling, observability, and deployment
documentation. - Add reproducible setup instructions after runtime
configuration is finalized.

------------------------------------------------------------------------

**GlowTrend** is a portfolio project focused on LLM agents, database
tools, data quality, and analytical workflows.
