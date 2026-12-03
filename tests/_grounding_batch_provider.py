"""Provider-boundary fake that returns exactly the requested grounding roster."""

import json
import threading
from copy import deepcopy

from src.contracts.openai import OpenAIResponseResult


class BatchScopedGroundingProvider:
    def __init__(
        self, checks, *, malformed_id="", conflict_id="", invalid_violation_id=""
    ):
        self.checks = {check["item_id"]: deepcopy(check) for check in checks}
        self.malformed_id = malformed_id
        self.conflict_id = conflict_id
        self.invalid_violation_id = invalid_violation_id
        self.batches = {}
        self.requests = []
        self.schemas = []
        self.lock = threading.Lock()

    def openai_chat_json(self, req, ctx):
        task_id = str(ctx.task_id)
        primary = str(req.stage).endswith("_primary")
        with self.lock:
            if primary:
                decoder = json.JSONDecoder()
                batch = None
                for index, character in enumerate(req.user_prompt):
                    if character != "{":
                        continue
                    try:
                        candidate, _ = decoder.raw_decode(req.user_prompt[index:])
                    except json.JSONDecodeError:
                        continue
                    if (
                        isinstance(candidate, dict)
                        and {"retained_claims_to_ground", "public_factual_items"}
                        <= candidate.keys()
                    ):
                        batch = candidate
                        break
                assert batch is not None
                self.batches[task_id] = [
                    item["item_id"]
                    for item in (
                        batch["retained_claims_to_ground"]
                        + batch["public_factual_items"]
                    )
                ]
            item_ids = self.batches[task_id]
            checks = [deepcopy(self.checks[item_id]) for item_id in item_ids]
            for check in checks:
                check.pop("section", None)
                check.pop("text", None)
                if primary and check["item_id"] == self.malformed_id:
                    check.pop("item_id")
                elif primary and check["item_id"] == self.conflict_id:
                    check["protected_facts"]["geography"] = {
                        "claim_value": "publisher's own products",
                        "evidence_value": "United States",
                        "status": "unknown",
                    }
                elif check["item_id"] == self.invalid_violation_id:
                    check["violation_type"] = (
                        "unsupported_unknown_type" if primary else "no_violation"
                    )
            self.requests.append((task_id, req.stage))
            self.schemas.append(req.structured_output_schema)
        payload = {"checks": checks}
        return OpenAIResponseResult(
            schema_version="1.0",
            text=json.dumps(payload),
            parsed_json=payload,
            model=req.model,
        )
