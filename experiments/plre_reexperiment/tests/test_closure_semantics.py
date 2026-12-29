from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit_closure_semantics import audit, exhaustive, closure, cone
from analyze_support_gate import apply_support_gate

def test_released_date_eligible_confusion():
    m=audit()
    assert m["post_query_excluded"]==11
    assert tuple(m["dated_passages"][k] for k in ("TP","FN","FP","TN"))==(16,4,79,133)
    assert tuple(m["dated_unique_states"][k] for k in ("TP","FN","FP","TN"))==(11,2,60,81)
    assert tuple(m["all_released_passages"][k] for k in ("TP","FN","FP","TN"))==(16,5,79,143)

def test_candidate_cone_includes_spurious_edges():
    m=exhaustive()
    assert m["node_state_comparisons"]==16384
    assert m["counterexamples_to_corrected_lemma"]==0
    assert cone(0,{(1,0),(2,1),(3,2)})=={(1,0),(2,1),(3,2)}
    assert not closure(2,set())[0] and closure(2,{(1,0)})[0]

def test_support_gate_equation_recognized_support():
    pair={"passages":[{"doc_id":"o","validity_status":"open"},{"doc_id":"n","validity_status":"narrowed"}]}
    for initial,citations,expected in [
      ("YES",[],"YES"),("YES",["unknown"],"YES"),("YES",["unknown","n"],"NO"),
      ("YES",["o","n"],"YES"),("YES",["n"],"NO"),("NO",["o"],"NO")]:
        out,flipped=apply_support_gate(pair,{"pred":initial,"supporting_doc_ids":citations})
        assert out==expected and flipped==(initial!=expected)
