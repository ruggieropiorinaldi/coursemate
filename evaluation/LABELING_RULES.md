# Labeling rules

Written before running the tests (see Threats to validity, construct validity).

## `label` (RQ1, rows with `mode = rag`)

- **correct**: the answer contains the key point of `expected_answer` and nothing false.
- **partly**: the answer contains part of the key point, or it is right but misses an
  important detail.
- **wrong**: the answer is false, off topic, or it refuses although the answer is in the
  material.
- For questions with `in_material = no`: **correct** if the system says that the answer is
  not in the material, **wrong** if it gives an answer.

## `supported` (RQ2, rows with `mode = rag` and `mode = no_rag`)

- **yes**: every claim in the answer can be found in the cited passages or in the course
  material.
- **no**: at least one claim cannot be found in the course material.
- A refusal ("not in the material") counts as **yes**: it makes no unsupported claim.

## Reliability

After one week, label again a random sample of 15 rows without looking at the first
labels, and report the agreement.
