# Release notes

## v1.2.0
- Added request monitoring analysis, drift check, alerts, recovery checks, tests and CI.
- Added model config 1.2.0, a deliberately faulty version for the drill. It must not be released.
- Live model remains **1.1.0**.

## v1.1.0
- Added alias matching (model 1.1.0): accuracy 0.706 to 0.941, skill F1 0.711 to 0.979.
- Added release gate, promote and rollback commands, MLflow tracking.
- Known issues: negation and paraphrased skills.

## v1.0.0
- First release: health check, match endpoint, request logging, baseline model 1.0.0.
