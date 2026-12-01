# Security

The query path has no `eval`, `exec`, dynamic imports, shell commands, or user-selected filesystem paths. Workbook extension and size are checked before parsing. Pandas reads worksheet values only; macros and formulas are not executed.

Every plan is typed, validated, and dispatched through fixed branches. For deployment, add authentication, expiring sessions, virus scanning at ingress, rate limits, and encrypted object storage if persistence is required.

