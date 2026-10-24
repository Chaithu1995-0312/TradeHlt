"""FRB-098: dormant API case -- a non-exit conflict must remain visible."""
import pytest

from research.episode_agreement import _verdict_agr_v0, build_agreement


@pytest.mark.xfail(strict=True, reason="FRB-098")
def test_non_exit_conflict_is_preserved_in_agreement():
    props = [dict(proposition_id="O11", claim_kind="DIRECTION_ALIGNMENT", relation="SAME_EVENT"),
             dict(proposition_id="O12", claim_kind="CHAPTER_VS_STRUCTURE_SCORE", relation="ORTHOGONAL"),
             dict(proposition_id="quality", claim_kind="QUALITY_VS_DIRECTION", relation="CONFLICT")]
    verdict, unresolved, present, _ = _verdict_agr_v0(props)
    agreement = build_agreement({"episode_id": "synthetic"}, propositions=props)
    assert present and agreement.exit_claims_present
    actual = (verdict, unresolved, agreement.verdict, agreement.unresolved_conflicts)
    assert verdict != "COHERENT" and unresolved == [props[-1]] and (
        agreement.verdict != "COHERENT" and agreement.unresolved_conflicts == [props[-1]]
    ), f"non-exit CONFLICT was erased: {actual}"
