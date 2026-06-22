"""Stubs gated — Capa 3+."""

class AgentOrchestrator:
    """Interface stub; implementación solo tras gate Capa 3."""

    async def propagate(self, primary_effects: dict) -> dict:
        raise NotImplementedError("AgentOrchestrator gated — ver PLAN_3 §5 Capa 3")
