# RAG Application Evals Example

3 Levels of evaluation will be performed in this example:

- Component Level
- Pipeline
- Application / System

![image.png](ReadmeImages/RAG%20Application%20Evals%20Example/image.png)

![image.png](ReadmeImages/RAG%20Application%20Evals%20Example/image%201.png)

### Component Level:

Retriever Matrics:

- Recall - shows how many correct document I was able to retrieve out off all correct docs.
- Precision- shows how many correct docs I was able to retrieve out off all retrieved docs.

> 
> 
> - Hybrid Search → Focuses on finding more relevant documents (Recall).
> - Reranking → Focuses on selecting the most relevant documents (Precision).

Generator Metrics:

- Faithfulness - Whether the generated answer is based on retrieved docs or not.
- Answer Relevancy - whether answer is relevant or not with respect to given question.
- Citation, reference - free

Note: in this example generator will be tested independently without retriever (by feeding relevant documents manually, that make the component level evals)

### Pipeline Level:

Once component level evals are done, we perform Pipeline Level evals using “RAG Triads”.

 Triads are:

- Context Relevance: to understand the relevance between retrieved context and the question.
- Faithfulness: Whether the generated answer is in relevance with retrieved context or not.
- Answer Relevancy: Whether the generated answer is relevant to the question or not.

```mermaid

flowchart TB
    Q["Question"]
    C["Retrieved Context"]
    A["Generated Answer"]

    Q -->|"Context Relevance"| C
    C -->|"Faithfulness"| A
    A -->|"Answer Relevancy"| Q

    linkStyle 0 stroke:#2563eb,stroke-width:2px
    linkStyle 1 stroke:#16a34a,stroke-width:2px
    linkStyle 2 stroke:#d97706,stroke-width:2px

```

### Application Level:

- Correctness: generated answer v/s golden dataset answer (actual truth)
- Completeness: Covers everything needed or not. ( no partial output)
- Style: Tone rubric ( like generator (summarisers) must have a teaching tone)
- Safety: Toxic, Personal Identifiable Information or not, Jailbreak (can our app be used for other out of score purpose, like making our model write programming codes instead of answering questions on top of the docs)
- Operations: Latency, Cost, Tokens.

### Regression Testing:

At first we set a threshold on all of these application metrics before it goes live. 
Once it goes live, we test the latest/new versions with the existing version’s metrics and check whether if it’s improved version or not. and Only deploy if it’s improved.

(Here we just compare V1 against V2)

using DeepEval we can also run multiple experiments, (setting different temp, context, etc.) just like ML Flow. 

#### Online - Monitor in Production:

(LangSmith can be used of this)

reference free (no golden dataset), Sampled Traffic (realtime data)

- Captured: Latency, Cost, Reaction to answer, Escalations etc,
- Computed LLM - judge: Faithfulness, Relevance on a sample.
- Drift: Overtime if the software’s score/performance is dropping or not.

### Precision and Recall Evaluation:

These metrics are reference based evaluations, which require correct answer to be available to check if retrieved contexts are right or not. ( Golden Dataset)

At first for these metrics Golden Dataset was generated as

| Question | Chunk ID |
| --- | --- |
| What is Retriever? | 72, 120,110,100 |
| What is Generator? | 100,121,99 |

Note: Golden Dataset shows all the relevant chunks in our docs.

Traditionally, golden datasets are created manually by checking individual document chunks and identifying which chunks are relevant to a particular question.

This process is very resource-intensive. Also, changing the chunk size or other chunking parameters in the vector database will change the chunk IDs. As a result, the golden dataset needs to be updated whenever the chunking strategy changes.

To avoid this manual rework, we create a golden dataset using **Ideal Answers instead of Chunk IDs**.

| Question | Idle Answer |
| --- | --- |
| What is Retriever? | The component that searches the vector database or knowledge base and retrieves relevant document chunks based on the user's query. |
| What is Generator? | The LLM component that takes the user's query and retrieved context to generate a contextually relevant answer. |

**Note:** Instead of storing chunk IDs, we store the ideal answers that represent the expected information available in the documents/vector database.

We then use an **LLM as a Judge** to evaluate the retrieved chunks against these ideal answers and calculate Recall and Precision.

### **2. Recall Calculation**

Recall measures how many of the expected relevant contexts were successfully retrieved.

**Steps:**

1. First, the LLM is given the Ideal Answer and asked to break it down into multiple individual pointers/contexts.
2. Next, the LLM compares each retrieved chunk against these pointers.
3. If a retrieved chunk contains information matching any of the expected pointers, that pointer is considered retrieved.
4. The same classification is performed across all retrieved chunks.
5. Finally, Recall is calculated by dividing the number of retrieved pointers by the total number of expected pointers.

**Formula:**

$$
 Recall = \frac{\text{Retrieved Relevant Pointers}}{\text{Total Expected Pointers}}
$$

### **3. Precision Calculation**

Precision measures how much of the retrieved information is actually relevant to the user's question.

**Steps:**

1. First, the LLM is given the Ideal Answer and asked to break it down into multiple individual pointers/contexts (the same pointers generated during Recall evaluation can be reused).
2. Next, the LLM evaluates each retrieved chunk against the expected pointers.
3. If a retrieved chunk contains information matching at least one expected pointer, it is classified as **Relevant**.
4. If a retrieved chunk does not contain any relevant information from the expected pointers, it is classified as **Noise (Irrelevant)**.
5. The same classification is performed across all retrieved chunks.
6. Finally, Precision is calculated by dividing the number of relevant retrieved chunks by the total number of retrieved chunks.

**Formula:**

$$
Precision = \frac{\text{Relevant Retrieved Chunks}}{\text{Total Retrieved Chunks}}
$$

Problem with this method

| Retrieved Chunk ID | Relevant or Not |
| --- | --- |
| 78 | Yes |
| 110 | Yes |
| 111 | No |
| 114 | No |
| 120 | No |

| Retrieved Chunk ID | Relevant or Not |
| --- | --- |
| 111 | No |
| 114 | No |
| 120 | No |
| 78 | Yes |
| 110 | Yes |

Between these two first retriever is better then the second one, as in the first retriever ranking is more accurate. But precision will not be able to identify this as it will compute both as 2/5.

DeepEval computes this precision is slightly different way, which gives it the ability to be aware of ranks.

it’s calculated as 

| Retrieved Chunk ID | Relevant or Not |  |
| --- | --- | --- |
| 78 | Yes | 1/1 = 1 |
| 110 | Yes | 2/2 = 1 |
| 111 | No | 2/3 = 0.666 |
| 114 | No | 2/4 = 0.5 |
| 120 | No | 2/5 = 0.4 |
| Result = | Average =  | 0.7132 |

| Retrieved Chunk ID | Relevant or Not |  |
| --- | --- | --- |
| 111 | No | 0/1 = 0 |
| 114 | No | 0/2 = 0 |
| 120 | No | 0/3 = 0 |
| 78 | Yes | 1/ 4 = 0.25 |
| 110 | Yes | 2/5 = 0.4 |
| Result =  | Average =  | 0.13 |

This precision calculation helps is identifying the better retriever.

Compute this for every retrieved chunk.

$$
P@k = \frac{\text{Relevant chunks up to position }k}{k}
$$

then take the average of it to get the final precision.

### Golden Dataset Creation Methods for Retriever Eval

- Hand Authored (Complete Manual)
- LLM assisted drafting and human review
</br> Ref: [retriever_goldens.json](goldens/retriever_goldens.json) and vector db chunks are exported using [chunk export](export_chroma_chunks.py) which are feeded to claude for dataset generation (later confrimed manually)
- DeepEval synthesiser and human review
</br> **Ref:** [goldens_generator.py](goldens/goldens_generator.py)
and [DeepEval Golden Dataset](goldens/retriever_deepeval_goldens.json)
- Production log mining

#### References:
[Re-Ranker](src/reranker.py) and [Retriever](src/retriever.py)

[Eval-Retriever](evals/eval_retriever.py)


### Generator Metrics:
### **Faithfulness Calculation**

For generators / RAG pipelines, we use the **Faithfulness metric** to measure how well the generated answer is supported by the retrieved context.

To evaluate this, we need a golden dataset containing:

- Query
- Ideal answer

**Evaluation process:**

1. The generator receives the user's query and the retrieved context.
2. Based on these inputs, the generator generates an answer.
3. **LLM as a Judge:** The LLM breaks the generated answer into multiple individual claims (statements).
4. It then checks whether each claim is supported by the retrieved context.

**Example:**

Suppose the generated answer contains 5 claims.

- 3 claims are supported by the retrieved context.
- 2 claims are not supported by the retrieved context.

Therefore:

$$
\text{Faithfulness} = \frac{\text{Supported Claims}}{\text{Total Claims}} 
$$

$= \frac{3}{5} = 0.6$

**Faithfulness Score = 60%**

**Important correction:** Faithfulness does not compare the generated answer against the ideal answer in the golden dataset. Instead, it checks whether the claims in the generated answer are supported by the retrieved context.

The golden dataset's ideal answer is useful for other metrics, such as Answer Relevancy and correctness evaluation.

**Ref**: [Faithfulness Golden Dataset](goldens/faithfulness_dataset.json
)
### **Answer Relevancy**

It is a **context-free evaluation**, meaning it evaluates the generated answer against the user's original question without considering the retrieved context.

**Evaluation process:**

1. The generator produces an answer based on the user's question and retrieved context.
2. **LLM as a Judge:** The LLM generates multiple possible questions based on the generated answer.
3. These generated questions are compared with the original user question to determine how relevant the answer is.
4. If the generated questions closely align with the original question, the answer is considered relevant.

**Example:**

Suppose the LLM generates 5 possible questions from the answer.

- 4 questions are relevant to the original user question.
- 1 question is irrelevant.

$$
\text{Answer Relevancy} = \frac{\text{Relevant Questions}}{\text{Total Generated Questions}}
$$

$= \frac{4}{5} = 0.8$

**Answer Relevancy Score = 80%**

**Important:** DeepEval's Answer Relevancy metric uses generated questions to assess relevance. It does not simply break the answer into claims and match each claim against the original question.

#### **1. Why generate questions from the answer?**

Suppose the user asks:

> What is RAG, and how does it improve LLM responses?
> 

The generator responds:

> RAG stands for Retrieval-Augmented Generation. It retrieves relevant information from external knowledge sources and provides that information to an LLM as context.
> 

This answer contains relevant information, but let's say it doesn't explain how RAG improves LLM responses.

If we simply break the answer into claims:

- RAG stands for Retrieval-Augmented Generation.
- RAG retrieves information from external sources.
- RAG provides retrieved information to an LLM.

All three claims are factually relevant to RAG. But that doesn't necessarily mean the answer addresses the complete question.

#### **2. How question generation helps**

DeepEval generates possible questions that the answer could address.

For the above answer, it might generate:

- What does RAG stand for?
- How does RAG retrieve external information?
- How does RAG provide context to an LLM?

It then compares these questions with the original user question.

The original question asks two things:

1. What is RAG?
2. How does it improve LLM responses?

The generated questions cover the first part well, but don't adequately address the second part.

This helps identify incomplete answers.

#### **3. Why not just generate claims?**

Because claims and questions serve different purposes.

| Claims | Generated questions |
| --- | --- |
| Identify statements made in the answer. | Identify questions the answer actually addresses. |
| Useful for factual correctness and faithfulness. | Useful for measuring answer relevance. |
| Can contain related information without answering the question. | Help identify whether the answer addresses the original query. |



### Contextual Relevancy

Contextual Relevancy measures how relevant the retrieved context is to the user's original question. It is used to evaluate the retrieval component of a RAG pipeline.

**Steps to calculate:**

1. The LLM as a Judge breaks down all the retrieved contexts into individual statements (claims).
2. It evaluates each claim to determine whether it is relevant to the user's original question.
3. Calculate the score by dividing the number of relevant claims by the total number of claims extracted from all retrieved contexts.

$$
\text{Contextual Relevancy} = \frac{\text{Number of Relevant Claims}} {\text{Total Number of Claims}}
$$

#### **Important points**

- It is a **reference-free evaluation**. It does not require an ideal answer or reference chunks.
- It only needs the user's question and the retrieved context.
- It does not evaluate whether the retrieved information is factually correct.
- It measures how much of the retrieved information is relevant to the question.

**Example:**

Suppose the LLM extracts 10 claims from all retrieved chunks.

- 7 claims are relevant to the user's question.
- 3 claims are irrelevant.

 $\text{Score} = \frac{7}{10} = 0.7$

**Contextual Relevancy Score = 70%**

**Ref** [RAG Pipeline](src/rag_pipeline.py) and [RAG Pipeline Eval](evals/eval_rag_pipeline.py)

### **Example Scenario:**

Recall = 99%

Precision = 89%

*(Tested at the component level)*

However, when tested at the pipeline level, we noticed that Contextual Relevancy was only 49%.

(Contextual Relevancy is also related to the retriever.)

### **Why is there such a difference?**

Precision tells us whether a retrieved chunk is relevant or not and how many relevant chunks we have out of all the retrieved chunks (Top-K).

Whereas Contextual Relevancy breaks down each retrieved chunk into multiple claims and checks whether each claim is relevant to the original question.

If we are getting a lower score here, it could mean that there is some irrelevant information (noise) inside the retrieved chunks.

A chunk can be relevant overall, but some of the claims or statements inside that chunk might be irrelevant to the question.

### **How do we improve Contextual Relevancy?**

To improve this, we can experiment with different chunking parameters:

- **Chunk size:** Adjust the chunk size to avoid including too much unrelated information within a single chunk.
- **Chunk overlap:** Tune the overlap to avoid unnecessary repetition while preserving context.
- **Chunking strategy:** Experiment with different splitting strategies to create more focused chunks.

**Key takeaway:** A chunk can be relevant to a question without every statement inside it being relevant. Contextual Relevancy helps identify this noise within retrieved contexts.

*Note: Contextual Precision and Contextual Relevancy use different evaluation approaches. Contextual Precision is rank-aware and reference-based, whereas Contextual Relevancy evaluates the relevance of retrieved content directly against the question. Therefore, their scores are not directly comparable.*

**Note** You can test it with
[Retriever Eval](evals/eval_retriever.py) and [Pipeline Eval](evals/eval_rag_pipeline.py)