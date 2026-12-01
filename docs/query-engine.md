# Query engine

The rule engine normalizes identifiers, recognizes analytical terms, resolves columns with conservative token/fuzzy matching, and captures filters from known columns and profiled categorical values. It never constructs code from a question.

Plans contain operation, selected columns, structured filters, aggregation, grouping, sort, rank, limit, date granularity, visualization intent, and confidence. Filters are known typed conditions, not expression strings.

For `Only show departments above 55000`, the server applies a `having` filter to the previous grouped result only.

