# Kastack - OrbitDesk Support Assistant

A knowledge-grounded support assistant that classifies OrbitDesk support requests, retrieves relevant documentation, generates evidence-based responses, detects sensitive information, and routes high-risk cases for human escalation.

## Overview

This project simulates a production-style customer support workflow for OrbitDesk. The assistant analyzes incoming support questions and determines the appropriate action before generating a response.

Supported classifications:

- `answerable`
- `requires_clarification`
- `requires_escalation`
- `out_of_scope`
- `safe_failure`



## Features

### Intelligent Routing

Questions are automatically classified into the appropriate support workflow.

Examples:

| User Question | Classification |
|--------------|---------------|
| How can an Analyst create an API credential? | answerable |
| Sync is not working. | requires_clarification |
| My API secret was exposed. | requires_escalation |
| What is the weather today? | safe_failure |
| Issue a refund for my subscription. | out_of_scope |

### Knowledge-Based Answering

Responses are generated using information retrieved from the OrbitDesk knowledge base rather than unsupported assumptions.

### Source Attribution

Answerable responses include supporting sources and evidence passages.

### Sensitive Information Detection

The system identifies and masks sensitive content such as:

- OTPs
- API secrets
- Tokens
- Credentials
- Email addresses

### Escalation Handling

Security incidents and repeated system failures are automatically flagged for human review.



## Project Structure

```text
Kastack/
│
├── app.py
├── README.md
│
├── data/
│   └── messages.csv
│
├── src/
│   ├── answerer.py
│   ├── router.py
│   ├── retriever.py
│   ├── classifier.py
│   ├── extractor.py
│   ├── sensitive_detector.py
│   └── utils.py
│
├── test_classifier.py
├── test_dataset_sensitive.py
├── test_extractor.py
├── test_orbitdesk.py
├── test_personal_patterns.py
├── test_sensitive.py
│
└── requirements.txt
```



## Architecture

```text
User Question
      │
      ▼
Support Router
      │
      ├── Answerable
      ├── Requires Clarification
      ├── Requires Escalation
      ├── Out of Scope
      └── Safe Failure
               │
               ▼
        Knowledge Retriever
               │
               ▼
         Answer Generator
               │
               ▼
            Response
```



## Installation

### Clone Repository

```bash
git clone <repository-url>
cd Kastack
```

### Create Virtual Environment

```bash
python -m venv .venv
```

### Activate Environment

Windows:

```powershell
.venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```



## Running the Application

```bash
python app.py
```

Example:

```text
You: How can an Analyst create an API credential?

Classification: answerable
Confidence: 0.80
Answer: ...
```



## Running Tests

Execute all tests:

```bash
pytest -v
```

Current Result:

```text
14 passed
```



## Validation

Check Python syntax:

```bash
python -m py_compile src\router.py
python -m py_compile src\answerer.py
python -m py_compile src\retriever.py
```



## Test Coverage

The project includes tests for:

- Request classification
- Sensitive data detection
- Information extraction
- Dataset analysis
- Personal-context detection
- OrbitDesk routing
- Answer generation
- Escalation workflows
- Safe-failure handling
- Response schema validation
- Source validation



## Example Scenarios

### Answerable

```text
How can an Analyst create an API credential?
```

### Requires Clarification

```text
Sync is not working.
```

### Requires Escalation

```text
My API secret was exposed.
```

### Safe Failure

```text
What is the weather today?
```

### Out of Scope

```text
Issue a refund for my subscription.
```



## Design Principles

- Knowledge-grounded responses
- Safe failure instead of hallucination
- Human escalation for security incidents
- Sensitive information protection
- Consistent response schema
- Test-driven validation



## Technologies Used

- Python 3.13
- Pytest
- Regular Expressions
- Retrieval-Based QA
- Local Knowledge Base



## Results

-  14/14 tests passing
-  Router validation completed
-  Answer generation validated
-  Sensitive-data detection implemented
-  Escalation workflow implemented



## Author

**Raghav Kumar**
