#!/usr/bin/env python3
"""Re-derive reference-relative closure errors and verify the corrected dependency-cone lemma.

No model calls or label writing. Dated reference is the committed author-created
authority/date state table, not independent legal gold.
"""
import csv
import itertools
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

def read_pairs(path):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    result = {row["pair_id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate pair ID")
    return result

def counts(states):
    c = Counter(states)
    tp, fn, fp, tn = (c[k] for k in ((True,True),(True,False),(False,True),(False,False)))
    n = tp + fn + fp + tn
    if not min(tp+fn, fp+tn):
        raise ValueError("both reference classes required")
    pi = Fraction(tp+fn, n)
    mu = Fraction(fn, tp+fn)
    phi = Fraction(fp, fp+tn)
    err = Fraction(fn+fp,n)
    if pi*mu + (1-pi)*phi != err:
        raise AssertionError("state error identity")
    return dict(TP=tp,FN=fn,FP=fp,TN=tn,n=n,FNR=float(mu),FPR=float(phi),error=float(err))

def audit(data=DATA):
    raw = read_pairs(data/"plre_test_100.confirmed.jsonl")
    ext = read_pairs(data/"plre_test_100.extracted_status.jsonl")
    if raw.keys() != ext.keys():
        raise ValueError("different pair IDs")
    states = {}
    with (data/"authority_query_states.csv").open() as stream:
        for r in csv.DictReader(stream):
            key = r["doc_id"], r["query_date"]
            if key in states or r["closed_at_tq"] not in ("true","false") or r["decided"] not in ("true","false"):
                raise ValueError("invalid dated-state record")
            states[key] = r["decided"] == "true", r["closed_at_tq"] == "true"
    dated, all_released, unique = [], [], {}
    for pid,row in raw.items():
        other = ext[pid]
        if row["query_date"] != other["query_date"] or row["gold"] != other["gold"]:
            raise ValueError(f"changed query date or label: {pid}")
        left = {p["doc_id"]:p for p in row["passages"]}
        right = {p["doc_id"]:p for p in other["passages"]}
        if len(left)!=len(row["passages"]) or len(right)!=len(other["passages"]) or left.keys()!=right.keys():
            raise ValueError(f"invalid passage join: {pid}")
        for k,p in left.items():
            q=right[k]
            if q["decision_date"]!=p["decision_date"] or q["validity_status_oracle"] != p["validity_status"]:
                raise ValueError(f"reference mismatch: {pid}, {k}")
            if p["validity_status"] not in ("open","narrowed","cautionary","closed") or q["validity_status"] not in ("open","narrowed","cautionary","closed"):
                raise ValueError("unknown status")
            pred=q["validity_status"]=="closed"
            all_released.append((p["validity_status"]=="closed",pred))
            key=(k,row["query_date"])
            decided, gold=states[key]
            if decided!=(p["decision_date"]<=row["query_date"]):
                raise ValueError(f"date eligibility mismatch: {key}")
            if not decided:
                continue
            val=(gold,pred)
            if key in unique and unique[key]!=val:
                raise ValueError(f"inconsistent duplicate query state: {key}")
            unique[key]=val
            dated.append(val)
    return {"dated_passages":counts(dated),"dated_unique_states":counts(unique.values()),
            "all_released_passages":counts(all_released),"post_query_excluded":len(all_released)-len(dated)}

def closure(nodes, edges):
    result={}
    for v in reversed(range(nodes)):
        result[v] = any(w==v and not result[u] for u,w in edges)
    return result

def cone(v, candidates):
    ancestors={v}
    relevant=set()
    for target in range(v,1+max((u for u,_ in candidates),default=v)):
        if target in ancestors:
            entering={edge for edge in candidates if edge[1]==target}
            relevant.update(entering)
            ancestors.update(u for u,_ in entering)
    return relevant

def exhaustive(nodes=4):
    # All possible strict later-to-earlier closing edges, including true nonedges.
    candidates={(u,v) for u in range(nodes) for v in range(u)}
    ordered=sorted(candidates)
    graphs=[{e for e,bit in zip(ordered,bits) if bit} for bits in itertools.product((0,1),repeat=len(ordered))]
    relevant=[cone(v,candidates) for v in range(nodes)]
    status=[closure(nodes,g) for g in graphs]
    checked=0
    for i,g in enumerate(graphs):
        for j,h in enumerate(graphs):
            for v in range(nodes):
                if status[i][v]!=status[j][v] and not ((g ^ h) & relevant[v]):
                    raise AssertionError("cone lemma violated")
                checked+=1
    # Old true-edge-only proof fails: the true graph has no edge, but a
    # spurious edge outside its empty derivation closes the earlier node.
    assert not closure(2,set())[0] and closure(2,{(1,0)})[0]
    # Non-monotone downstream F1 has no oracle maximality theorem; no F1
    # from this synthetic logic is interpreted as a legal judgment.
    return {"graphs":len(graphs),"node_state_comparisons":checked,"counterexamples_to_corrected_lemma":0,
            "old_empty_derivation_counterexample":True}

if __name__=="__main__":
    print(json.dumps({"reference_relative":audit(),"candidate_dag":exhaustive()},indent=2))
