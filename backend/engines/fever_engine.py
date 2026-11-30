"""Engine D - FEVER evidence verification (integration point).

awslabs/fever contains the dataset-annotation platform only; it ships no trained model
and no evidence index. A real implementation needs: (1) document retrieval over a Wikipedia
dump, (2) sentence selection, (3) an NLI model with SUPPORTED / REFUTED / NOT ENOUGH INFO labels.
Implement `verify` below and return status "ok" when that exists. Until then it reports honestly.
"""
async def verify(claims: list[str]) -> dict:
    return {"status": "not_implemented",
            "detail": ("FEVER-style evidence verification is not enabled in this version. "
                       "The FEVER repository provides dataset tooling, not a live verifier."),
            "labels": ["SUPPORTED", "REFUTED", "NOT ENOUGH INFO"]}

async def run(claims: list[str]) -> dict:
    return await verify(claims)
