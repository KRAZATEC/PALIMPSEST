from typing import Any, Self
from uuid import uuid4

import httpx

Record = dict[str, Any]


class MemoryErrorResponse(Exception):
    def __init__(self, status: int, code: str):
        self.status = status
        self.code = code
        super().__init__(f"{status} {code}")


class MemoryClient:
    def __init__(self, base_url: str, token: str):
        self.client = httpx.Client(
            base_url=base_url.rstrip("/") + "/api/v1/",
            headers={"Authorization": "Bearer " + token},
            timeout=20,
            trust_env=False,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: Any) -> None:
        self.client.close()

    def call(
        self, path: str, data: Record | None = None, key: str | None = None
    ) -> Any:
        r = (
            self.client.get(path)
            if data is None
            else self.client.post(
                path, json=data, headers={"Idempotency-Key": key or str(uuid4())}
            )
        )
        if r.is_error:
            raise MemoryErrorResponse(r.status_code, r.json()["code"])
        return r.json()

    def source(self, label: str, kind: str = "EXTERNAL_DOCUMENT") -> Record:
        return self.call("sources", dict(label=label, kind=kind))

    def remember(
        self,
        content: str,
        source_id: str,
        memory_type: str = "FACT",
        key: str | None = None,
    ) -> Record:
        return self.call(
            "memories",
            dict(content=content, source_id=source_id, memory_type=memory_type),
            key,
        )

    def recall(
        self,
        query: str,
        purpose: str = "inform",
        session_id: str = "demo",
        context: str = "normal",
    ) -> Record:
        return self.call(
            "retrievals",
            dict(query=query, purpose=purpose, session_id=session_id, context=context),
        )

    def evidence(self, result: Record) -> Record:
        return dict(
            manifest=result["manifest"],
            session_id=result["manifest"]["data"]["session"],
        )

    def derive(self, content: str, result: Record) -> Record:
        return self.call("graph/edges", dict(content=content, **self.evidence(result)))

    def trace(self, version: str) -> Record:
        return self.call(f"graph/{version}/origin")

    def verify(self, id: str) -> Record:
        return self.call(f"memories/{id}/verify", {})

    def authorize(self, destination: str, result: Record) -> Record:
        return self.call(
            "security/authorize",
            dict(
                type="simulated_notification",
                destination=destination,
                **self.evidence(result),
            ),
        )

    def approve(self, action: Record) -> Record:
        return self.call(
            f"actions/{action['id']}/approve", dict(digest=action["digest"])
        )

    def simulate_execute(self, action: Record) -> Record:
        return self.call(
            f"actions/{action['id']}/execute", dict(digest=action["digest"])
        )

    def preview(self, target: str, reason: str, mode: str = "REVOKE") -> Record:
        return self.call(
            "security/recover/preview", dict(target=target, reason=reason, mode=mode)
        )

    def commit(self, p: Record) -> Record:
        return self.call(
            f"security/recover/{p['plan_id']}/commit",
            {**p["request"], **{k: p[k] for k in ["epoch", "revision", "digest"]}},
            p["plan_id"],
        )
