"""Trainable text path preserving D3's prompt, mask and answer-code readout."""
import importlib
import json
import random
import sys
from pathlib import Path

import torch
from torch import nn

from .data import canonical, payload, write_json, digest

QUESTION = {
    "type": "choice",
    "instructions": "What additional useful information would executing this candidate provide in the current scan state? Judge marginal utility, not just service compatibility.",
    "criteria": {
        "none": "No useful additional information, redundant or irrelevant in this state.",
        "confirmation": "Useful confirmation resolving an explicitly uncertain fact.",
        "new_information": "New relevant information not already known in this scan state."
    }
}


def seed_all(seed):
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class DecisionModel(nn.Module):
    def __init__(self, config, artifact=None):
        super().__init__()
        from safetensors.torch import load_file
        self.settings = dict(config)
        root = Path(config["local_model"])
        if not root.is_absolute():  # chemin relatif au projet, pas au cwd courant
            root = Path(__file__).resolve().parent.parent / root
        root = root.resolve()
        revision_file = root / "nseft_revision.json"
        if not revision_file.exists():
            raise ValueError("Run fetch first: local snapshot lacks nseft_revision.json")
        identity = json.loads(revision_file.read_text(encoding="utf-8"))
        if identity["revision"] != config["revision"] or identity["model"] != config["model"]:
            raise ValueError("Model identity does not match experiment config")
        # One pinned D3 implementation per process; never silently mix revisions.
        if "d3_runtime" in sys.modules and Path(sys.modules["d3_runtime"].__file__).parent != root:
            raise ValueError("Different D3 runtime already loaded; use a fresh process")
        sys.path.insert(0, str(root))
        runtime_module = importlib.import_module("d3_runtime")
        self.runtime = runtime_module.D3.from_pretrained(str(root), device=config["device"], verify="full")
        if self.runtime.attention_mode not in ("noncausal_full_attention", "causal"):
            raise ValueError("Unsupported D3 attention contract")
        self.backbone = self.runtime.backbone
        method = config["method"]
        if method not in ("readout", "lora", "rslora", "dora"):
            raise ValueError("method must be readout/lora/rslora/dora")
        if method != "readout":
            from peft import LoraConfig, PeftModel, get_peft_model
            if artifact:
                self.backbone = PeftModel.from_pretrained(self.backbone, str(Path(artifact)/"adapter"), is_trainable=False)
            else:
                targets = [name for name, module in self.backbone.named_modules()
                    if isinstance(module, nn.Linear) and name.startswith("language_model.")
                    and name.endswith(("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj", "in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj"))]
                if method == "dora":
                    # Pruned edge has zero-norm rows; DoRA's magnitude/norm is undefined there.
                    modules = dict(self.backbone.named_modules())
                    skipped = [name for name in targets if (modules[name].weight.detach().float().norm(dim=1) == 0).any()]
                    targets = [name for name in targets if name not in skipped]
                    self.settings["dora_zero_norm_modules_excluded"] = skipped
                if not targets:
                    raise ValueError("No compatible text adapter targets found")
                lora = LoraConfig(r=config["rank"], lora_alpha=config["alpha"],
                    lora_dropout=config["dropout"], target_modules=targets,
                    use_rslora=method == "rslora", use_dora=method == "dora", bias="none")
                self.backbone = get_peft_model(self.backbone, lora)
                self.settings["target_modules"] = targets
        core = self.backbone.get_base_model() if method != "readout" else self.backbone
        self.encoder = runtime_module.PromptEncoder(core.language_model) if self.runtime.attention_mode == "noncausal_full_attention" else None
        self.head = nn.Parameter(self.runtime.readout.detach().clone().float())
        if artifact:
            self.head.data.copy_(load_file(str(Path(artifact)/"readout.safetensors"))["weight"].to(self.head.device))
        self.tokenizer = self.runtime.tokenizer
        self.device_name = config["device"]
        seed_all(config["seed"])

    def tokenize(self, rows):
        sequences = []
        for row in rows:
            text = self.runtime.text(payload(row), QUESTION)
            tokens = self.tokenizer.encode(text, add_special_tokens=False)
            if len(tokens) > self.settings["max_length"]:
                raise ValueError(f"Input has {len(tokens)} tokens; limit {self.settings['max_length']}. Compact the state explicitly; no silent truncation.")
            sequences.append(tokens)
        return sequences

    def forward(self, sequences):
        width = max(map(len, sequences))
        ids = torch.full((len(sequences),width), self.runtime.pad_id, dtype=torch.long, device=self.head.device)
        mask = torch.zeros_like(ids)
        for i, sequence in enumerate(sequences):
            ids[i,-len(sequence):] = torch.tensor(sequence, device=ids.device)
            mask[i,-len(sequence):] = 1
        if self.encoder:
            hidden = self.encoder(self.backbone.get_input_embeddings()(ids), mask)[:,-1]
        else:
            hidden = self.backbone(input_ids=ids, attention_mask=mask, use_cache=False).last_hidden_state[:,-1]
        return (hidden.float() @ self.head[:3].T) / self.runtime.temperature

    def save(self, destination, metadata=None):
        from safetensors.torch import save_file
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        if self.settings["method"] != "readout":
            self.backbone.save_pretrained(str(path/"adapter"), safe_serialization=True)
        save_file({"weight":self.head.detach().cpu().contiguous()}, str(path/"readout.safetensors"))
        write_json(path/"config.json", self.settings)
        write_json(path/"provenance.json", {"model":self.settings["model"], "revision":self.settings["revision"],
            "question": QUESTION, "question_sha256":__import__("hashlib").sha256(canonical(QUESTION).encode()).hexdigest(),
            "base_decision_config_sha256":digest(Path(self.settings["local_model"])/"decision_config.json"),
            "metadata":metadata or {}, "export_kind":"nseft adapter bundle, not a native D3 standalone checkpoint"})


def load_artifact(path, device=None):
    path = Path(path)
    config = json.loads((path/"config.json").read_text(encoding="utf-8"))
    if device:
        config["device"] = device
    provenance = json.loads((path/"provenance.json").read_text(encoding="utf-8"))
    if provenance["question"] != QUESTION:
        raise ValueError("Decision question differs from trained artifact")
    return DecisionModel(config, artifact=path)


def predict_logits(model, rows, batch_size=1):
    model.eval()
    sequences = model.tokenize(rows)
    values = []
    with torch.no_grad():
        for start in range(0,len(rows),batch_size):
            values.extend(model(sequences[start:start+batch_size]).float().cpu().tolist())
    return values
