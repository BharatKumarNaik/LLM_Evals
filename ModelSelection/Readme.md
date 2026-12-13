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