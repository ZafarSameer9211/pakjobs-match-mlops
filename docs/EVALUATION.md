# Evaluation report

## Golden dataset
`data/golden.jsonl` holds 34 synthetic, hand-labelled cases: exact matches, aliases (JS, K8s, PowerBI), non-matches, partial matches, look-alikes (Java and JavaScript), negation and paraphrase. Each has an expected label and expected matched skills.

## Metrics and gate
- **Correctness:** accuracy of the match / no_match label.
- **Quality:** micro-averaged F1 of the matched skills.
- **Gate:** accuracy >= 0.90 and skill F1 >= 0.90, and neither may be lower than the live model.

| Model | Accuracy | Skill F1 | Gate |
|---|---|---|---|
| 1.0.0 baseline | 0.706 | 0.711 | Below thresholds (starting point only) |
| 1.1.0 candidate | 0.941 | 0.979 | Pass |
| 1.2.0 faulty | 0.735 | 0.979 | Blocked |

1.2.0 shows why two metrics are needed: skill extraction is unchanged, but a threshold of 0 labels any overlap, or even none, as a match.

## Known failures of 1.1.0
- **G33:** "No Java or SQL needed" is read as requiring both, because negation is not understood.
- **G34:** "hypertext markup and style sheets" is not recognised as HTML and CSS.

## Limitations
The data is small, synthetic and written together with the alias list, so these scores are optimistic. A fair estimate needs real, independently labelled adverts that were not used to build the vocabulary. See `reports/mlflow_comparison.md` for parameters and version hashes.
