# Reproduce the professor request

Start in the authorized project root with the locked 64-bit CPython 3.12 environment, prior releases and manifest-checked local data intact. Run one command in PowerShell.

~~~powershell
.\run_professor_request.ps1
~~~

This is a downstream extension of the existing pipeline. The runner reads the frozen events and P1 outputs. Replacing upstream releases would invalidate their hashes. Keep existing data, sample evidence, test inputs and predecessor ZIPs in place. The archived source directory mirrors relative paths for use in a separate authorized copy. The wrapper uses the project interpreter and a hash-pinned Windows PyArrow 18.1.0 wheel installed only into output/professor/deps. It uses the local wheel first. No change to the base installation is needed.

The runner validates the predecessor, replays stored predictions, executes the complete tests, reconstructs all panels and folds, estimates the models and uncertainty, regenerates exhibits and performs independent checks. Exact floating-point precision can vary by platform. The local design file locks the comparison rules. The historical outcomes were previously inspected. This is not a prospective registration.

The private dataset folder contains 7,460 keyed observations and issuer histories. Keep it local. Final_Analysis_Dataset.csv and the Parquet counterpart contain retrospective scores. Use the recomputed per-fold scores for validation. Held-out training-scaled values, individual predictions and the test log are in output/professor/private. All instructions presume authorized source access.

The two public ZIPs exclude private rows. For an independent verification, extract the verifier from 09_Reproducibility/source/professor/verify.py and run it with Python and the ZIP path as its only argument. It requires only the standard library. It checks CRC, path safety, hashes, identical cohort signatures, binned prediction proofs and paired differences. It cannot authenticate the original data or reconstruct issuer draws without authorized rows.

## Interpretation and references

Tables 1–5 describe the sample and measurements. Tables 6–16 distinguish model inputs and performance. Tables 17–18 give associations. The full precision numeric sources are in 10_Audit/aggregate. A and B mean composite and separate inputs. Baseline indicators and derived controls are in models.py. Standard scaling of predictors is separate from the two MinMax operations. The outcomes are conditional date scenarios.

- [SEC Exchange Act Rules, questions 135.03 and 135.04](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/exchange-act-rules)
- [SEC historical acceleration schedule](https://www.sec.gov/files/rules/final/33-8128.htm)
- [SEC accelerated filer revisions](https://www.sec.gov/rules-regulations/2005/12/revisions-accelerated-filer-definition-accelerated-deadlines-filing-periodic-reports)
- [SEC 2020 relief announcement](https://www.sec.gov/newsroom/press-releases/2020-53)

Do not infer legal deadlines from these links without applicable period-specific review.
