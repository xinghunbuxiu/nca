# IMPLEMENTATION-21 — Enforce action-declared provider boundaries

## Changes

- The provider request's required permission must be declared in the selected
  LearningActionOption as well as granted to the executor.
- Extracted artifact types must be a subset of the selected action's declared
  produces_artifact_types.
- Added regression tests for both boundary violations.

## Rationale

The action catalog is the learning controller's manifest-like declaration.
Provider request construction and response extraction are injected adapters,
but they must not silently expand the permission or artifact contract declared
by the selected action.

## Limits

This validates the declared permission and artifact-type boundary. It does not
authenticate the provider, prove artifact truth, establish source independence,
or replace independent evidence review. A real provider and end-to-end
controller execution remain outstanding.
