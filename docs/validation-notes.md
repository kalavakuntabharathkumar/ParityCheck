# Validation notes

## Recommended checks before sign-off
- Use the same extraction window and business filters for both datasets.
- Confirm the schema file describes the target contract, not merely the observed CSV.
- Configure stable unique keys before relying on row-level comparison.
- Use numeric tolerances that reflect documented rounding rules.
- Investigate every failed check; a passing row count alone does not prove parity.

## Scale test
The engine delegates CSV scanning and aggregation to DuckDB. For a repeatable 100,000-row test, create source and target extracts with the same schema and run the CLI command from the README. Record machine details, file sizes, and elapsed time when reporting performance.

## Known limitations
- CSV input is supported in this starter version; database connectors are intentionally out of scope.
- Row-level comparisons use configured unique keys and exact value equality.
- Type declarations are validated in the rules file; automatic coercion of every source type is not attempted.
- Large mismatch samples are not materialized into the dashboard to keep the review page responsive.
