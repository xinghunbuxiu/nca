# NCA In-Process Dispatcher v0.1

## Purpose

The dispatcher connects an exact, registered Capability version to a Python
handler explicitly supplied by trusted application code. It is the first
execution adapter for the layered NCA architecture; it is not a Brain,
scheduler service, sandbox, or distributed Coordinator.

## Execution rules

- Routing key is exactly `(capability_id, version)`; there is no implicit
  latest-version selection or fallback.
- The registry entry must be `ACTIVE` at invocation time.
- A handler must be registered explicitly with `register_handler`. The
  manifest's `runtime.entrypoint` is descriptive metadata and is never
  imported or evaluated. Untrusted manifests therefore cannot cause imports
  or arbitrary code execution through this dispatcher.
- Input and output are JSON objects. Serialization is deterministic Python
  JSON (sorted keys, compact separators, UTF-8, no NaN/Infinity); it is not
  claimed to be RFC 8785/JCS.
- Input/output bytes are stored through an ObjectStore adapter and only
  content-addressed references enter the Execution Envelope. The default
  `InMemoryContentStore` is ephemeral and suitable for tests/single-process
  demonstrations. It is not durable storage.
- The envelope is validated before return. Handler errors produce a FAILED
  envelope with a bounded error message; the original Python exception is
  represented in `ExecutionResult.error`, not silently discarded.
- Per-capability-version semaphores honor `resources.max_parallelism`.
- `timeout_ms` is advisory. Synchronous Python code cannot safely be
  pre-empted in-process; hard termination requires a future process Worker.
- Parent execution, trace, and workflow identifiers can be propagated.

## Deliberate limitations

No dynamic import, sandboxing, authorization, schema_ref resolution, event
ledger append, persistent trace index, retry engine, cancellation, hard
timeout, process isolation, remote Worker, distributed locking, or production
object store is implemented here. The dispatcher does not automatically map
DAG dependency outputs into downstream inputs; workflow scheduling and data
mapping remain a separate layer.

## Example

```python
dispatcher.register_handler("text.normalize", "1.0.0", normalize)
result = dispatcher.invoke("text.normalize", "1.0.0", {"text": " Hello "})
assert result.envelope["status"] == "SUCCEEDED"
```

This is an in-process reference adapter. No performance improvement is claimed
until the B0 direct-call and B1 registry-plus-dispatcher benchmark is run.
