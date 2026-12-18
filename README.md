# JSONL Shape

See which fields and value types actually appear in newline-delimited JSON. Compare two exports to spot added fields, removed fields, type changes, or previously required fields that now go missing.

```sh
printf '%s\n' '{"item":{"id":1},"tag":null}' '{"item":{"id":"2"}}' | python3 jsonlshape.py
python3 jsonlshape.py previous.jsonl --compare current.jsonl
python3 -m unittest -v
```

The first command reports two records. `/item/id` has one `integer` and one `string`; `/tag` has one explicit `null` and is missing from one record. Comparison reports structural changes, not shifts in type frequencies. The tool shows observed data, not a guarantee about future records.

- One JSON object per nonblank line. Invalid JSON and duplicate keys are errors with physical line numbers.
- Paths use JSON Pointer escaping (`~0` for `~`, `~1` for `/`). Nested objects are traversed; arrays are reported as arrays without profiling their elements.
- It streams records and stores counters per observed field path and type. It does not retain field values. Field names are included in output, so review the summary before sharing it.
- Python 3.10+, standard library only. Everything runs locally.
