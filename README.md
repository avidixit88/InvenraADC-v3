# Invenra ADC Capital Map — Layer 1

A Streamlit intelligence scaffold for mapping ADC target momentum using ClinicalTrials.gov API v2.

## What Layer 1 does

- Maintains an ADC target registry with aliases and known asset names.
- Queries ClinicalTrials.gov by target, gene symbol, and asset aliases.
- Normalizes trial records into clean business-intelligence fields:
  - NCT ID
  - sponsor and collaborators
  - phase
  - status
  - start / completion / update dates
  - enrollment
  - conditions
  - interventions
  - locations and country spread
  - primary and secondary outcomes
- Computes early money-flow proxies:
  - active trial count
  - recruiting trial count
  - cumulative enrollment
  - sponsor density
  - late-phase density
  - geography spread
  - target heat score

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deployment notes

This build intentionally separates the API client, normalization layer, registry, and metric logic so the backend can later move to Postgres, Supabase, or a separate worker queue without rewriting the UI.

## Future layers

Layer 2 should add target enrichment: payload, linker, modality, internalization, expression specificity, toxicity, and known assets.

Layer 3 should add market and sponsor intelligence: press releases, financing, publications, patents, conferences, and BD partner mapping.

Layer 4 should add Invenra trispecific suitability scoring.
