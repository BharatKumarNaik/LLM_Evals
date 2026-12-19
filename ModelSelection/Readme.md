# Cricket Analytics AI Agent
Cricket data is stored across structured databases containing information about matches, teams, players, venues, deliveries, scores and player performances.

Retrieving meaningful insights from this data often requires SQL knowledge and an understanding of database schemas and table relationships.

The objective is to build an AI-powered Cricket Analytics Agent that allows users to interact with cricket data using natural language instead of writing SQL queries manually.

## Steps for right model selection:
1. Task
2. Cost
3. Latency
4. Context
5. Deployment
6. Correctness


# Sample Prompt - Text-to-SQL Generation
## System Prompt

You are a text-to-SQL generator. Given a database schema and a question, return a single SQL query that answers it. Use SQLite syntax. Return only the SQL query.

## Database Schema

```sql
CREATE TABLE "matches" (
  "id" INTEGER,
  "season" TEXT,
  "city" TEXT,
  "date" TIMESTAMP,
  "match_type" TEXT,
  "player_of_match" TEXT,
  "venue" TEXT,
  "team1" TEXT,
  "team2" TEXT,
  "toss_winner" TEXT,
  "toss_decision" TEXT,
  "winner" TEXT,
  "result" TEXT,
  "result_margin" REAL,
  "target_runs" REAL,
  "target_overs" REAL,
  "super_over" TEXT,
  "method" TEXT,
  "umpire1" TEXT,
  "umpire2" TEXT
);

CREATE TABLE "deliveries" (
  "match_id" INTEGER,
  "inning" INTEGER,
  "batting_team" TEXT,
  "bowling_team" TEXT,
  "over" INTEGER,
  "ball" INTEGER,
  "batter" TEXT,
  "bowler" TEXT,
  "non_striker" TEXT,
  "batsman_runs" INTEGER,
  "extra_runs" INTEGER,
  "total_runs" INTEGER,
  "extras_type" TEXT,
  "is_wicket" INTEGER,
  "player_dismissed" TEXT,
  "dismissal_kind" TEXT,
  "fielder" TEXT
);
```

## User Question

Which bowler has the best economy rate among bowlers who bowled at least 500 legal balls?

Economy is runs conceded per over (six legal balls). Exclude wides and no-balls from the ball count.

Give the bowler and the economy.

## Generated SQL Query

```sql
SELECT
    bowler,
    6.0 * SUM(total_runs) /
    SUM(
        CASE
            WHEN extras_type IS NULL
                 OR extras_type NOT IN ('wides', 'noballs')
            THEN 1
            ELSE 0
        END
    ) AS economy
FROM deliveries
GROUP BY bowler
HAVING
    SUM(
        CASE
            WHEN extras_type IS NULL
                 OR extras_type NOT IN ('wides', 'noballs')
            THEN 1
            ELSE 0
        END
    ) >= 500
ORDER BY economy ASC
LIMIT 1;
```


#### This makes around 400 input tokens and 100 output tokens.
#### If we assume around 50K questions per day.
![alt text](images/image.png)
## LLM Model Cost Estimation

**Assumptions:**
- Input cost: $10 / 1M tokens
- Output cost: $50 / 1M tokens
- Average input tokens: 400 / question
- Average output tokens: 100 / question
- Daily questions: 50,000
- Monthly duration: 30 days

### Cost Calculation

| Metric | Daily | Monthly |
|---|---:|---:|
| Questions | 50,000 | 15,00,000 |
| Input tokens | 20M | 600M |
| Output tokens | 5M | 150M |
| Input cost | $200 | $6,000 |
| Output cost | $250 | $7,500 |
| **Total cost** | **$450** | **$13,500** |


## LLM Prompt Caching – Cost Summary

Prompt caching allows an LLM to reuse previously processed input (e.g., system prompts and database schemas) instead of processing the same context repeatedly.

### Cache Pricing

| Operation | Cost per 1M tokens |
|---|---:|
| 5-minute cache write | $12.50 |
| 1-hour cache write | $20 |
| Cache hits / reads | $1 |

### Example – Text-to-SQL Application

Assume:
- System prompt + database schema = 10,000 tokens.
- 100 questions use the same context.

**First request:**
- 10,000 tokens are written to cache.
- Cache write cost applies.

**Next 99 requests:**
- Reuse the cached 10,000-token context.
- Total cached tokens read = 990,000.
- Cache-hit cost applies.

**Benefit:** Reduces input-token costs when the same system prompt and database schema are reused across multiple questions.

*Note: Cache hits depend on matching prompt prefixes, provider-specific minimum token requirements and cache retention rules.*

Based on this calculation we have to decide 4-5 models which fits our cost, latency, task, context, deployment etc..

After shortlisting 4-5 models we head to leaderboards.
In our case we are specifically looking for the models which can write better SQL. 
So we will be looking at coding leaderboards.
like [lm-stats](https://llm-stats.com/leaderboards/best-ai-for-coding)
![alt text](images/Leaderboard.png)

## Model Evaluation and Selection

Now, we need to analyse the leaderboard to identify which model best fits our requirements.

For this, we first standardise all the relevant parameters from the leaderboard, such as ratings, latency, coding performance, etc., to a common scale of **0 to 1**. This makes it easier to compare different models across multiple evaluation metrics.

Once standardised, we can calculate a **custom model score** based on the importance (weightage) assigned to each parameter according to our requirements.

### Example: Weightage Assignment

For our Text-to-SQL use case:

- **Coding Accuracy – 0.9:** Higher importance, as generating accurate and logically correct SQL queries is our primary requirement.
- **Latency – 0.1:** Lower importance, since generating a single SQL query is generally not expected to take long. We can compromise on response time if the model delivers more accurate results.



The final model score will be calculated using the weighted scores of the selected evaluation parameters.

This approach helps us identify the model that offers the best balance of accuracy and performance for our Cricket Analytics AI Agent.
```
0.9 * Coding Rating Score + 0.1 * Latency score
```
5L Budget was considered and Score was computed based above given logic

![alt text](images/ShortlistedModels.png)

Now we need to implement custom model evals.

## Custom Evals
1. The dataset
2. Filter and load the Database
3. Extract the schema
4. Build the golden dataset
5. Validate the golden dataset
6. Store the golden dataset in csv format
7. Check the flow
8. Pick candidate models
9. Build the evaluator
10. Build the orchestrator
11. Run all the models
12. Make the decision


When validating the model instead of writing seperate APIs for every single model
we have use **"openrouter"** it provides unified interface for LLMs.

## How the evaluator compares results

[evaluator.py](evaluator.py) compares the **result data** produced by the model with the result data from the golden SQL query. It does not compare SQL text, column names, or generated SQL syntax.

1. `evaluate_one(gold_df, generated_df, order_sensitive)` is the main entry point used by [main.py](main.py). It returns `sql_error` when SQL could not be executed, `match` when the result data matches, or `mismatch` when it does not.
2. `_canon_cell()` normalizes each value before comparison. Numbers such as `24395` and `24395.0` are treated as the same numeric value, floating-point values are rounded to reduce float noise, strings are trimmed, booleans are identified separately, and missing values are represented as `∅`.
3. When the gold and generated results have the same number of columns, `compare_dataframes()` compares every row and value. `_rows_as_tuples()` preserves column position, but ignores column names.
4. When the column counts differ by exactly one, the evaluator allows a limited flexible-column comparison. For example, a result containing only the batter name can match one containing the batter name and the run count. The evaluator converts each row into a set of values and requires every smaller-result row to be contained within the corresponding larger-result row.
5. By default, row order is ignored. This is appropriate for queries that do not guarantee an ordering. If `order_sensitive=True`, as configured in the golden dataset, row order must match exactly.
6. The total row count must match in every comparison. A result with the right values but extra or missing rows is therefore marked as a mismatch.

This is intentionally an **execution-accuracy** check: if different SQL produces the same correct result data, it is considered correct.

## Project file structure

```text
ModelSelection/
├── [db.py](db.py)
├── [schema_extractor.py](schema_extractor.py)
├── [golden_dataset_generator.py](golden_dataset_generator.py)
├── [make_golden_dataset.py](make_golden_dataset.py)
├── [evaluator.py](evaluator.py)
├── [main.py](main.py)
├── [model_openrouter_slug.py](model_openrouter_slug.py)
├── [first_test.py](first_test.py)
├── [ipl_2021_2024.db](ipl_2021_2024.db)
├── [schema.sql](schema.sql)
├── [golden_hard.csv](golden_hard.csv)
├── dataset/
│   ├── [matches.csv](dataset/matches.csv)
│   └── [deliveries.csv](dataset/deliveries.csv)
└── images/
    ├── [Leaderboard.png](images/Leaderboard.png)
    ├── [ShortlistedModels.png](images/ShortlistedModels.png)
    └── [image.png](images/image.png)
```

### File purposes

- [db.py](db.py) builds the SQLite database from the IPL match and delivery CSV files and limits the data to seasons 2021–2024.
- [schema_extractor.py](schema_extractor.py) extracts the database schema and sample data, then writes the table definitions to [schema.sql](schema.sql) for model prompts.
- [golden_dataset_generator.py](golden_dataset_generator.py) defines the hard text-to-SQL questions and their reference SQL queries.
- [make_golden_dataset.py](make_golden_dataset.py) executes the reference queries and stores the questions, SQL, expected results, difficulty, and row-order settings in [golden_hard.csv](golden_hard.csv).
- [evaluator.py](evaluator.py) normalizes and compares generated result DataFrames against the golden result DataFrames.
- [main.py](main.py) is the evaluation orchestrator. It loads the schema and golden dataset, generates SQL through OpenRouter, executes it in SQLite, runs the evaluator, and writes detailed scores to `eval_results.csv`.
- [model_openrouter_slug.py](model_openrouter_slug.py) lists the candidate model display names and OpenRouter model slugs used by the evaluation.
- [first_test.py](first_test.py) is a minimal smoke test that sends one question to one model and prints the raw SQL response.
- [ipl_2021_2024.db](ipl_2021_2024.db) is the filtered SQLite database containing the `matches` and `deliveries` tables.
- [schema.sql](schema.sql) contains the SQLite table definitions supplied to text-to-SQL models.
- [golden_hard.csv](golden_hard.csv) is the generated benchmark dataset containing hard and brutal evaluation questions and expected result data.
- [matches.csv](dataset/matches.csv) contains match-level cricket data, and [deliveries.csv](dataset/deliveries.csv) contains ball-by-ball delivery data.
- [Leaderboard.png](images/Leaderboard.png), [ShortlistedModels.png](images/ShortlistedModels.png), and [image.png](images/image.png) are supporting images used in this README.
