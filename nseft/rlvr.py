"""Verifiable one-step policy refinement for D3. Not token-level GRPO or online RL."""
import argparse
import json
import math
import random
from pathlib import Path

from .data import canonical, digest, load_split, payload, write_json, write_rows


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def string_set(values):
    if not isinstance(values, list) or any(not isinstance(x,str) or not x for x in values):
        raise ValueError("Findings must be a list of nonempty normalized fact IDs")
    return set(values)


def reward(context, action, cost_weight=.05):
    """Only reference-verified, previously unknown facts count as success."""
    remaining = string_set(context["expected_findings"]) - string_set(context["state"].get("known_findings",[]))
    found = string_set(action["observed_findings"]) & remaining
    budget = context["remaining_time_ms"]
    duration = action["duration_ms"]
    if (type(budget) not in (int,float) or not math.isfinite(budget) or budget <= 0
            or type(duration) not in (int,float) or not math.isfinite(duration) or not 0 <= duration <= budget
            or not math.isfinite(cost_weight) or cost_weight < 0):
        raise ValueError("Finite nonnegative cost/duration and positive sufficient budget required")
    gain = len(found)/len(remaining) if remaining else 0.
    return gain - cost_weight*duration/budget


def prepare(reference_path, episodes_path, sft_data, output):
    """Verify normalized receipts and preserve the original SFT partition."""
    output = Path(output)
    if output.exists():
        raise ValueError("Use a new RLVR data directory")
    reference = read_json(reference_path)
    if reference.get("version") != 1 or not isinstance(reference.get("contexts"),dict):
        raise ValueError("Reference needs version=1 and contexts")
    assignments, scenarios = {}, {}
    for split in ("train","validation","test"):
        for row in load_split(sft_data,split):
            family = row["deployment_family"]
            if family in assignments and assignments[family] != split:
                raise ValueError("Original SFT splits overlap")
            assignments[family] = split
            scenarios[row["scenario_id"]] = split
    episodes = [json.loads(line) for line in Path(episodes_path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    base = Path(episodes_path).resolve().parent
    grouped = {"train":[],"validation":[],"test":[]}
    used, model_inputs = set(), {}
    for episode in episodes:
        key = episode["context_id"]
        if key in used:
            raise ValueError("Duplicate context receipt set")
        used.add(key)
        ref = reference["contexts"][key]
        split = assignments.get(ref["deployment_family"])
        if split is None or scenarios.get(ref["scenario_id"]) != split:
            raise ValueError("Unknown/mismatched SFT scenario partition")
        string_set(ref["expected_findings"])
        string_set(ref["state"].get("known_findings",[]))
        allowed = ref["allowed_actions"]
        receipts = episode["receipts"]
        action_ids = [item["action_id"] for item in receipts]
        if not allowed or len(set(action_ids)) != len(action_ids) or set(action_ids) != set(allowed):
            raise ValueError("Need exactly one observed outcome for every allowed action")
        context = {k:ref[k] for k in ("scenario_id","deployment_family","state_id","state","expected_findings","remaining_time_ms")}
        context.update(context_id=key,actions=[])
        for receipt in receipts:
            evidence = (base/receipt["path"]).resolve()
            if not evidence.is_relative_to(base):
                raise ValueError("Evidence must stay within episodes directory")
            if digest(evidence) != receipt["sha256"]:
                raise ValueError("Evidence hash mismatch")
            observed = read_json(evidence)
            candidate = allowed[receipt["action_id"]]
            if (observed.get("status") != "completed" or observed.get("context_id") != key
                    or observed.get("action_id") != receipt["action_id"]
                    or observed.get("script_sha256") != candidate["script_sha256"]):
                raise ValueError("Unverified/incomplete action outcome; unknown is not failure")
            for field in ("script_id","description","script_sha256"):
                if not isinstance(candidate.get(field),str) or not candidate[field]:
                    raise ValueError(f"Missing candidate.{field}")
            action = {"action_id":receipt["action_id"],"candidate":candidate,
                "observed_findings":sorted(string_set(observed["observed_findings"])),
                "duration_ms":observed["duration_ms"],"evidence_sha256":receipt["sha256"]}
            reward(context,action)
            content = canonical(payload({"state":context["state"],"candidate":candidate}))
            if content in model_inputs and model_inputs[content] != split:
                raise ValueError("Identical policy inputs leak across partitions")
            model_inputs[content] = split
            context["actions"].append(action)
        grouped[split].append(context)
    if any(not contexts for contexts in grouped.values()):
        raise ValueError("Need verified contexts in train, validation and test")
    manifest = {"kind":"fully-observed-one-step-policy-v1", "reference_sha256":digest(reference_path),
        "episodes_sha256":digest(episodes_path), "sft_manifest_sha256":digest(Path(sft_data)/"manifest.json"),"splits":{}}
    for split, contexts in grouped.items():
        path = output/(split+".jsonl")
        write_rows(path,contexts)
        manifest["splits"][split] = {"sha256":digest(path),"contexts":len(contexts)}
    write_json(output/"manifest.json",manifest)
    return manifest


def contexts_from(directory, split):
    path = Path(directory)/(split+".jsonl")
    manifest = read_json(Path(directory)/"manifest.json")
    if manifest["kind"] != "fully-observed-one-step-policy-v1" or digest(path) != manifest["splits"][split]["sha256"]:
        raise ValueError("Modified or unsupported RLVR dataset")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def action_scores(logits):
    import torch
    # Explicit action-policy head derived from the three native decision logits.
    useful_log_odds = torch.logsumexp(logits[:,1:],dim=-1)-logits[:,0]
    return torch.cat([useful_log_odds,useful_log_odds.new_zeros(1)])  # STOP last


def objective(scores, rewards, reference_probs, kl_weight):
    import torch
    logp = scores.log_softmax(-1)
    p = logp.exp()
    advantage = rewards-rewards.mean()
    kl = (p*(logp-reference_probs.clamp_min(1e-12).log())).sum()
    return -(p*advantage).sum()+kl_weight*kl


def context_rows(context):
    return [{"state":context["state"],"candidate":a["candidate"]} for a in context["actions"]]


def policy_metrics(model, contexts, cost_weight, temperature):
    import torch
    records = []
    model.eval()
    with torch.no_grad():
        for context in contexts:
            scores = action_scores(model(model.tokenize(context_rows(context))))/temperature
            probs = scores.softmax(-1)
            values = [reward(context,a,cost_weight) for a in context["actions"]]+[0.]
            selected = int(scores.argmax())
            records.append({"expected_reward":float((probs*probs.new_tensor(values)).sum()),
                "greedy_reward":values[selected],"stop":selected == len(values)-1})
    return {"contexts":len(records), **{key:sum(r[key] for r in records)/len(records)
        for key in ("expected_reward","greedy_reward","stop")},
        "scope":"one-step verified outcomes; not sequential scan coverage"}


def train(config):
    import torch
    from .model import load_artifact, seed_all
    for key in ("epochs","max_steps","max_candidates"):
        if type(config[key]) is not int or config[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    for key in ("learning_rate","policy_temperature"):
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(f"{key} must be finite and positive")
    if not math.isfinite(config["kl_weight"]) or config["kl_weight"] < 0:
        raise ValueError("kl_weight must be finite and nonnegative")
    path = Path(config["output"])
    path.mkdir(parents=True,exist_ok=False)
    initial = Path(config["initial_artifact"])
    if (initial/"rlvr_policy.json").exists():
        raise ValueError("Start from a supervised artifact; continuing RLVR needs a fresh reference policy")
    provenance = read_json(initial/"provenance.json")
    manifest = read_json(Path(config["data"])/"manifest.json")
    if provenance["metadata"].get("data_manifest_sha256") != manifest["sft_manifest_sha256"]:
        raise ValueError("RLVR partition must match the artifact's SFT dataset")
    train_contexts = contexts_from(config["data"],"train")
    validation = contexts_from(config["data"],"validation")
    if any(len(c["actions"]) > config["max_candidates"] for c in train_contexts+validation):
        raise ValueError("Too many candidates for configured memory budget; never truncate the action set")
    model = load_artifact(initial,config["device"])
    seed_all(config["seed"])
    for name, parameter in model.backbone.named_parameters():
        parameter.requires_grad_("lora_" in name)
    for module in model.modules():
        if isinstance(module,torch.nn.Dropout):
            module.p = 0.  # Identical deterministic policy during optimization/reference evaluation.
    reference_probs = []
    model.eval()
    temperature, cost_weight = config["policy_temperature"], config["cost_weight"]
    with torch.no_grad():
        for context in train_contexts:
            scores = action_scores(model(model.tokenize(context_rows(context))))/temperature
            reference_probs.append(scores.softmax(-1).detach())
    baseline = policy_metrics(model,validation,cost_weight,temperature)
    write_json(path/"baseline_validation.json",baseline)
    policy = {"kind":"nseft-rlvr-one-step-v1","score":"logsumexp(useful_logits)-none_logit",
        "stop_logit":0.,"policy_temperature":temperature,"cost_weight":cost_weight,
        "objective":"exact centered expected verified reward + KL to fixed initial policy"}
    metadata = {"stage":"one-step-RLVR", "initial_artifact":str(initial),
        "initial_provenance_sha256":digest(initial/"provenance.json"),
        "rlvr_manifest_sha256":digest(Path(config["data"])/"manifest.json"),
        "sft_data_manifest_sha256":manifest["sft_manifest_sha256"]}
    model.save(path/"best",metadata)
    write_json(path/"best"/"rlvr_policy.json",policy)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=config["learning_rate"])
    best, step, history, max_gradient = baseline["expected_reward"], 0, [], 0.
    for epoch in range(config["epochs"]):
        indices = list(range(len(train_contexts)))
        random.shuffle(indices)
        for index in indices:
            context = train_contexts[index]
            model.eval()  # eval disables stochastic layers, not autograd.
            optimizer.zero_grad(set_to_none=True)
            scores = action_scores(model(model.tokenize(context_rows(context))))/temperature
            rewards = scores.new_tensor([reward(context,a,cost_weight) for a in context["actions"]]+[0.])
            loss = objective(scores,rewards,reference_probs[index],config["kl_weight"])
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite RLVR loss")
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            if not torch.isfinite(norm):
                raise ValueError("Nonfinite RLVR gradients")
            max_gradient = max(max_gradient,float(norm))
            optimizer.step()
            step += 1
            if step >= config["max_steps"]:
                break
        result = policy_metrics(model,validation,cost_weight,temperature)
        history.append({"epoch":epoch+1,"steps":step,"loss":float(loss.detach()),"validation":result})
        print(json.dumps(history[-1]),flush=True)
        if result["expected_reward"] > best:
            best = result["expected_reward"]
            model.save(path/"best",metadata)
            write_json(path/"best"/"rlvr_policy.json",policy)
        write_json(path/"history.json",history)
        if step >= config["max_steps"]:
            break
    result = {"baseline_validation":baseline,"best_validation_expected_reward":best,
        "optimizer_steps":step,"max_gradient_norm":max_gradient,"config":config,
        "selection":"validation only, including unchanged initial policy as fallback",
        "scope":"RLVR contextual bandit with exhaustive recorded outcomes; not GRPO or live scanning"}
    write_json(path/"summary.json",result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    p = commands.add_parser("prepare")
    for name in ("reference","episodes","sft-data","output"):
        p.add_argument("--"+name,required=True)
    p = commands.add_parser("train")
    p.add_argument("--config",default="configs/rlvr.json")
    for command in ("evaluate","recommend"):
        p = commands.add_parser(command)
        p.add_argument("--artifact",required=True)
        p.add_argument("--output",required=True)
        p.add_argument("--device",default=None)
        if command == "evaluate":
            p.add_argument("--data",required=True)
            p.add_argument("--split",choices=("validation","test"),default="test")
        else:
            p.add_argument("--input",required=True,help="One state with candidate list; no outcomes")
    args = parser.parse_args()
    if args.command == "prepare":
        result = prepare(args.reference,args.episodes,args.sft_data,args.output)
    elif args.command == "train":
        result = train(read_json(args.config))
    else:
        import torch
        from .model import load_artifact
        policy = read_json(Path(args.artifact)/"rlvr_policy.json")
        if policy["kind"] != "nseft-rlvr-one-step-v1":
            raise ValueError("Unsupported policy contract")
        model = load_artifact(args.artifact,args.device)
        if args.command == "evaluate":
            meta = read_json(Path(args.artifact)/"provenance.json")["metadata"]
            if meta["rlvr_manifest_sha256"] != digest(Path(args.data)/"manifest.json"):
                raise ValueError("Wrong RLVR evaluation data")
            result = policy_metrics(model,contexts_from(args.data,args.split),policy["cost_weight"],policy["policy_temperature"])
        else:
            request = read_json(args.input)
            if not request["candidates"]:
                raise ValueError("At least one admissible candidate required")
            rows = [{"state":request["state"],"candidate":c} for c in request["candidates"]]
            model.eval()
            with torch.no_grad():
                probs = (action_scores(model(model.tokenize(rows)))/policy["policy_temperature"]).softmax(-1).cpu().tolist()
            selected = max(range(len(probs)),key=probs.__getitem__)
            result = {"action":"STOP" if selected == len(rows) else request["candidates"][selected]["script_id"],
                "candidate_index":None if selected == len(rows) else selected,
                "probabilities":probs,"stop_index":len(rows),"execution":"none; execution policy remains external"}
        write_json(args.output,result)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError,FileNotFoundError,KeyError) as exc:
        raise SystemExit(f"ERROR: {exc}") from exc
