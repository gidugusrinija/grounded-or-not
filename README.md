# Grounded or Not

A dependency-free, deterministic checker that splits an AI answer into sentence-level claims and compares them with policy sentences.

## Setup

Requires Python 3.8 or newer. No packages to install.

## Usage

`python -m unittest`

`python cli.py --reference policy.txt --answer answer.txt`

The CLI prints JSON with each claim, verdict, matched evidence, and explanation. The library function is `check_answer(reference_text, answer_text)` in `checker.py`.

## Verdicts

- `supported`: policy evidence contains the claim's key details.
- `partially_supported`: evidence supports part, but details are missing or broader.
- `contradicted`: relevant evidence conflicts with a number, negation, or restriction.
- `unsupported`: no relevant policy evidence was found.

## Limitations

This simple lexical method may miss synonyms (such as “reimburse” for “refund”), indirect contradictions, and complex conditions. It evaluates one sentence at a time, so compound claims can receive a single overly broad verdict. Its rules cover common negations, numbers, and restrictive words but do not fully understand natural language.
