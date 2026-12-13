"""Fixed-order controls for the smaller candidate-set experiment."""
import math

from .ranking import rank_candidates
from .utils import digest

MODELS = ("markov", "popularity", "ppr", "position", "click_popularity", "click_position", "click_shuffled_position")

def model_scores(source, features, model, tau=1.):
    targets = list(features)
    counts = {t:features[t]["train"] for t in targets}
    if model=="markov":
        # The locked backoff (mu=10, eta=0) ranks by count, ties by project hash.
        mass = sum(counts.values())+10
        return {t:(n+10/len(targets))/mass for t,n in counts.items()}
    if model=="ppr":
        return {t:features[t]["ppr"] for t in targets}
    if model=="popularity":
        return {t:features[t]["popularity"] for t in targets}
    if model=="position":
        return {t:1/features[t]["position"] for t in targets}
    if model=="click_popularity":
        prior = {t:features[t]["popularity"]+1 for t in targets}
    elif model=="click_position":
        prior = {t:1/features[t]["position"] for t in targets}
    elif model=="click_shuffled_position":
        shuffled = sorted(targets,key=lambda t:(digest(["position-control",2026,source,t]),t))
        prior = {t:1/i for i,t in enumerate(shuffled,1)}
    else:
        raise ValueError(f"Unknown model {model}")
    total = math.fsum(prior.values())
    return {t:counts[t] + tau*prior[t]/total for t in targets}


def ranks(source, features, model, tau):
    scores = model_scores(source,features,model,tau)
    core = {t:v for t,v in scores.items() if features[t]["core"]}
    return {scope:rank_candidates(source,list(row),row,k=20,seed=2026)
            for scope,row in (("core",core),("expanded",scores))}
