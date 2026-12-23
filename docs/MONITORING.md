# Monitoring, drift and rollback report

Every request is logged as JSON: time, request ID, app and model version, path, status, latency, and for successful matches the label and advert length. Advert text and skills are not logged. Sample logs: `reports/log-*.jsonl`.

## Alert rules
| Signal | Alert when | Meaning |
|---|---|---|
| Error rate (4xx and 5xx) | > 5% | Bad clients or failing service |
| P95 latency (nearest rank) | > 300 ms | Slow responses |
| Match rate | > 80% | Model is too lenient |
| PSI of advert word count | > 0.2 | Input drift against the golden set |

Alerts are printed, saved in `reports/`, and signalled by exit code 2. No pager or email is connected.

## Recorded results
| Phase | Requests | Error rate | P95 ms | Match rate | PSI | Alert |
|---|---|---|---|---|---|---|
| Mixed (injected faults) | 60 | 11.67% | 601.81 | 0.623 | 0.050 | error rate, latency |
| Normal | 40 | 0% | 1.23 | 0.625 | 0.004 | none |
| Drifted (long DevOps adverts) | 40 | 0% | 1.47 | 0.000 | 17.83 | drift |
| Incident (1.2.0 live) | 40 | 0% | 1.16 | 0.900 | 0.004 | match rate |
| After rollback | 40 | 0% | 1.08 | 0.625 | 0.004 | none |

Errors and slowness are simulated. The drift sample repeats one advert, which makes PSI very large; real drift would be more gradual. PSI here watches length only, so a change of topic at the same length would be missed.

## Incident and recovery
1. The gate blocked 1.2.0 (`docs/evidence/04_gate_blocked.txt`).
2. For a drill, 1.2.0 was forced live with `--drill`, bypassing the gate.
3. Health and error rate stayed normal, but the match-rate alert fired at 0.90.
4. `python -m mlops.release rollback` restored 1.1.0, the last gated release.
5. Recovery checks passed: health, live version, accuracy 32/34, and 422 for invalid input. The next traffic window raised no alert.

Action: keep `--drill` out of production and require the gate in the deployment pipeline.
