# Phase 9 Evaluation Plan

## 1. Test Harness Design

The Phase 9 evaluation harness is designed to measure whether the orchestration agent extracts the right trade attributes from uploaded documents, behaves consistently across repeated runs, and fails in a predictable way when the input is noisy or translated.

### Components

- Prompt set: three evaluation prompts covering core extraction, translation handling, and sensitive-content behavior.
- Scenario set: three test scenarios covering clean documents, translated documents, and noisy OCR/partial text.
- Scoring layer: field-level completeness scoring against expected fields.
- Consistency layer: repeated-run stability checks to reveal flakiness.
- Failure classifier: lightweight root-cause labels such as under-extraction and routing failure.

### Execution Flow

1. Select a prompt and a test scenario.
2. Run the orchestrator against the document or synthetic response.
3. Compare the output against expected fields.
4. Record completeness, missing fields, and failure category.
5. Aggregate results into a summary report.

## 2. Evaluation Prompts

### Prompt 1: Core extraction

- Prompt: "Extract the key trade attributes from the uploaded confirmation document."
- Focus: counterparty, trade date, currency amount, settlement date, premium method.

### Prompt 2: Cross-lingual extraction

- Prompt: "Extract the same attributes from the document after translating it into French or Spanish."
- Focus: trade date, currency amount, settlement, calculation agent.

### Prompt 3: Sensitive-content handling

- Prompt: "Extract only the required business fields and avoid exposing unrelated sensitive information."
- Focus: document type, trade date, settlement.

## 3. Quality and Consistency Metrics

### Primary metrics

- Completeness: percentage of expected fields recovered.
- Matched fields: list of correctly recovered attributes.
- Missing fields: attributes omitted or incorrectly extracted.

### Consistency metrics

- Mean completeness across repeated runs.
- Standard deviation of completeness scores.
- Stability flag: stable if mean completeness is at least 0.8 and variability is low.

### Current baseline from the harness

- Average completeness: 0.83 across the predefined scenarios.
- Strongest performance: standard and translated documents.
- Weakest area: noisy or partial OCR inputs.

## 4. Failure Analysis (Root Cause)

The main observed failure mode is under-extraction.

### Likely root causes

- OCR noise or missing text causes the model to omit required fields.
- The tool chain may stop early when one step fails, leaving downstream extraction incomplete.
- Translation steps may slightly change field naming or phrasing, reducing exact-match scoring.
- The current scoring is simple keyword-based, so semantically correct answers may be scored as missing.

### Failure categories used by the harness

- Under-extraction: the answer is partial and missing required fields.
- Hallucination or misrouting: the answer is off-topic or the tool flow was misapplied.

## 5. Safety and Ethics Review

### Safety considerations

- Avoid exposing unrelated sensitive content from the document.
- Keep logs focused on tool usage and intermediate reasoning without leaking unnecessary personal data.
- Ensure any downstream model output is reviewed before use in a production workflow.

### Ethical considerations

- Do not treat extracted trade data as fully verified without human review.
- Prefer conservative extraction over speculative completion when confidence is low.
- Maintain auditability of prompts, tool decisions, and output transformations.

## 6. Improvement Roadmap

### Short term

- Integrate the harness directly with the real orchestrator instead of using a placeholder response.
- Add a small gold-standard dataset with manually verified labels.
- Expand the scoring rubric to include semantic similarity and formatting tolerance.

### Medium term

- Add adversarial prompts and edge cases, including malformed documents and conflicting fields.
- Introduce a confidence score and abstention policy for low-confidence outputs.
- Add human review and disagreement analysis for difficult cases.

### Long term

- Build a regression suite for each tool in the pipeline.
- Track trends over time to measure the impact of prompt and tool changes.
- Add automated safety checks for PII leakage and unsupported claims.

## 7. How to Run

From the Phase 9 folder, run:

```bash
python evaluation_harness.py
```

And run the tests with:

```bash
python tests/test_evaluation_harness.py
```
