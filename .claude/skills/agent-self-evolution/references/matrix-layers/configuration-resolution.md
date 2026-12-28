# Configuration resolution (layer)

Open when one host, process, or control plane can launch more than one
engine/model/lane, or when a shared configuration carries defaults owned by
another lane.

## MUST

- Resolve served identity, downstream model defaults, probe targets, parser
  provenance, warm/cache gates, and capability claims from the lane actually
  launched.
- Treat shared configuration as a fallback only for the lane or engine family
  that explicitly owns it. An unresolved lane identity is a fail-closed or
  omit-the-integration condition, never a borrow-from-a-neighbor condition.
- Pair every cross-engine launch path with a test proving the downstream
  control plane receives the exact launched identity and endpoint shape.
- Before acceptance, independently read back the launched process
  environment/argv and the probe target; successful inference alone does not
  prove control-plane wiring.
- Normalize bind addresses before using them as client probe targets.

## NEVER

- Let one lane's configured model identity satisfy or override a different
  lane merely because the configuration is shared.
- Assume health, models, parser, or capability endpoint shapes are identical
  across engines.
- Treat a correct user-visible answer as evidence that warmers, cache gates,
  capability advertisements, or downstream defaults targeted the same lane.
- Publish a capability from configuration provenance without the lane's
  behavioral smoke gate when such a gate exists.

## Detector

A unit test that resolves the same shared configuration through two different
engine/lane kinds and proves each downstream consumer receives its own lane's
identity, plus a live read-back of the launched environment and probe target
before acceptance. If either is absent, the launch is unverified.

## Seed lessons

- `lessons/2026-12-21-shared-config-lane-bleed.md`
