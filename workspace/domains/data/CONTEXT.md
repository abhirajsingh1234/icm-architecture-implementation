# data
Tools: csv_describe, csv_query, csv_to_json, sql_query.
Rules:
- csv_query loads the CSV into a table named `t`; write standard SQLite SELECTs against `t`.
- sql_query is read-only against the inventory database; table `products(id, name, category, price, stock)`.
- Only SELECT is allowed. Always use SQL for counts and sums; don't count rows yourself.
