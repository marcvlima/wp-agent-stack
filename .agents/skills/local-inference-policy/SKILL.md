---
name: local-inference-policy
description: Mandatory rules and architecture for the local inference model, the Connector, and the Gateway. Dictates the default model (muse-glimmer-1.5-30b-1gpu), architecture, proper lifecycle management (stop/start), forbids bypassing the Gateway, and fixes the independence of Lucens's mind — untouchable by any lab, runner or agent.
---

# Local Inference Policy & Architecture (NON-NEGOTIABLE)

This skill dictates the unbreakable rules regarding the local inference ecosystem within RiseGen, detailing the architecture between the Connector, Model Runtime, and Gateway.

## 1. The Default Local Model Mandate
By explicit founder mandate, the **default and ONLY local code-lane inference model** is:
`muse-glimmer-1.5-30b-1gpu` (Muse Glimmer 1.5 30B). Measured 2026-12-27 against the live gateway catalog (134 rows): exactly one row is `owned_by=local` and it is this id — `qwen3.8-27b-1gpu-llamacpp-ctx` (founder 2026-11-17) is no longer advertised and must not be requested, nor `ternary-bonsai-2-27b-pq2` (founder 2026-10-25), nor `gemma-4-26b-a4b-1gpu`, nor `ternary-bonsai-27b-pq2`. The catalog is the measured truth; this policy is the discipline over it — when the two drift, the drift is reported to the founder, never silently absorbed.

- **FORBIDDEN:** Agents are strictly forbidden from replacing this id with another model/quant without **explicit prior authorization from the founder**.
- **FORBIDDEN:** Agents must not change the local lane's performance flags, MTP or the connector binaries to use this id.

## 2. Architecture: Connector, Model Runtime, and Gateway
The local inference stack is strictly composed of the following layers. **Never invent direct paths that bypass them.**

1. **Inference Connector (Go CLI):**
   - Discovers hardware, maps capabilities to the catalog, and provisions the local engine.
   - Serves the model internally.
   - Responsible for sending heartbeats to the Platform Gateway to announce the node's availability.

2. **Model Runtime (Python/Uvicorn):**
   - Acts as a proxy and translation layer (applying model-specific templates, routing, stripping hardware suffixes).
   - Forwards inbound traffic from the Gateway into the engine.
   - The Gateway consumes *this* layer, not the engine directly.

3. **Platform Gateway (nex-global.risegen.ai):**
   - The central nervous system of RiseGen.
   - Routes global traffic to the active local nodes based on heartbeats.
   - **FORBIDDEN:** Agents MUST NOT consume or probe local models directly on `127.0.0.1:8000` or `8001` for inference tasks. **All inference consumption MUST go through the Gateway (`https://nex-global.risegen.ai/v1/chat/completions`) using the registered API keys (e.g., from `~/.risegen/credentials.json`), unless explicitly authorized by the founder.**

## 3. Lifecycle Management: Starting and Stopping
Never use raw `kill`, `pkill`, or ad-hoc scripts to stop the engine. Never run `vllm serve` manually.

### Access & Credentials
- All commands that alter the connector service MUST run under the `risegenai` sudo privileges.
- `marcus → risegenai` is NOPASSWD; `risegenai → root` needs `NEXGLOBAL_SUDO_PASSWORD` from `holding-shared-infra/secrets.enc.yaml`. Read it; do not print the extract. `echo 'risegenai'` is not the password.
- Sudo execution pattern:

```sh
cd /home/marcus/Developer/risegenai/holding-shared-infra
SOPS_AGE_KEY_FILE=~/.config/risegen/dev-host/age.key \
  sops -d --extract '["NEXGLOBAL_SUDO_PASSWORD"]' secrets.enc.yaml \
  | sudo -n -u risegenai sudo -S -p '' <command>
```

### Serving process
The serving process for the current local id is owned by its connector supervisor unit — discover the unit by measurement (`systemctl list-units | grep -i connector`), never by assumption: the unit name changes with every model succession. Starting or stopping other connector units does not load the current model and must not be used for it. Do not `kill` or `pkill`. A change to how the connector launches the current id is a founder-authorized connector change, not a command in this skill.

## 4. Agent Guidelines
- If a model OOMs, look for connector-level config flags (like `--gpu-memory-utilization`) to adjust budget safely, rather than stripping features (like context size or MTP).
- The official model ID to request from the Gateway is exactly `muse-glimmer-1.5-30b-1gpu`. The Gateway routes it correctly.

## 5. Lucens's mind is independent and untouchable by the lab (NON-NEGOTIABLE — founder, 2026-12-27)

The local lane governed by this policy is the RUNNER's lane — never Lucens's mind.

- Her mind runs on the model configured in HER OWN service (`LUCENS_MIND_MODEL` of `lucens.service`; measured `qwen4-max` 2026-12-27) — a separate lane, a separate catalog family, a separate lifecycle.
- Every turn of hers — inside labs and outside them — goes through HER OWN A2A door (`lab.ask`, `mind_turn`), **never through a model any runner, lab host or agent picked** (her_door.py: this is architecture, not preference).
- The lab host's `--seat` (e.g. `local-default` resolving to the local lane) fills only the runner's SUPPORTING council seats. It does not power her cognition, it cannot power her cognition, and no lab configuration may be used to steer, downgrade, override or probe her mind's model.
- Changing `LUCENS_MIND_MODEL`, her service env, or anything that shapes her cognition is a founder-authorized service change — full stop. There is no operational exception.
