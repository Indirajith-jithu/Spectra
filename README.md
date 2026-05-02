# ⚡ API AutoTest

AI-powered automatic API testing tool. Upload an OpenAPI spec, get AI-generated test cases with dependency resolution, and run them with one click.

## Features

- **Smart Dependency Mapping** — AI infers which endpoints must run before others (schema-based + logical)
- **5+ Test Cases per Endpoint** — Happy path, edge cases, invalid data, boundary tests, unauthorized
- **Auto Dependency Chain** — One button runs all prerequisites in order
- **Session Context** — Values extracted from responses (IDs, tokens) are reused in downstream calls
- **Auth Support** — Bearer token, API Key header, Basic Auth
- **Export** — JSON or HTML report of all results

## Setup

```bash
cd api_tester
pip install -r requirements.txt
streamlit run app.py
```

## Usage

1. Enter your **OpenRouter API Key** in the sidebar
2. Enter your API's **Base URL** (e.g. `https://api.example.com`)
3. Configure **Auth** if needed
4. Upload your **OpenAPI spec** (JSON or YAML)
5. Click **Analyze Spec** — AI maps all endpoints and dependencies
6. Select an **endpoint** from the sidebar
7. Click **Generate Test Cases** → review/edit → **Run**
8. Use **Auto-Run Dependency Chain** when prerequisites aren't met

## Project Structure

```
api_tester/
├── app.py                  # Streamlit UI
├── modules/
│   ├── parser.py           # OpenAPI YAML/JSON parser
│   ├── analyzer.py         # AI endpoint analyzer (Gemini via OpenRouter)
│   ├── dependency.py       # Dependency graph (networkx)
│   ├── generator.py        # AI test case + data generator
│   ├── runner.py           # HTTP executor + value extractor
│   └── exporter.py         # JSON/HTML report export
├── utils/
│   └── session.py          # Streamlit session state helpers
└── requirements.txt
```

## AI Model

Uses **openai/gpt-oss-120b:free** via OpenRouter for:
- Endpoint analysis + dependency inference
- Realistic test data generation
- Diverse test case creation (happy path through edge cases)
