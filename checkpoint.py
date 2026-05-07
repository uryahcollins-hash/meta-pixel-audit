import json
import os

CHECKPOINT_FILE = "checkpoint.json"

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r") as f:
            return json.load(f)
    return {}

def save_checkpoint(data):
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump(data, f, indent=2)

def is_done(checkpoint, step, key):
    return checkpoint.get(step, {}).get(str(key)) == "done"

def mark_done(checkpoint, step, key):
    if step not in checkpoint:
        checkpoint[step] = {}
    checkpoint[step][str(key)] = "done"
    save_checkpoint(checkpoint)

def reset_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        print("Checkpoint cleared.")
