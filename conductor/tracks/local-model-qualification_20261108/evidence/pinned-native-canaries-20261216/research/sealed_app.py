"""Sealed canary archive. No model or GPU inference path remains in this app."""

import json
from pathlib import Path

import gradio as gr

ARCHIVE = json.loads((Path(__file__).parent / "sealed-evidence.json").read_text())


def get_evidence(section: str = "status"):
    """Read saved synthetic canary evidence after trial closure."""
    if section not in ARCHIVE:
        raise ValueError("Choose status, receipts, assets, environment or closure.")
    return ARCHIVE[section]


def trial_closed():
    """Return the closure receipt. This endpoint cannot run inference."""
    return ARCHIVE["closure"]


with gr.Blocks(title="Native canary: trial closed") as demo:
    gr.Markdown("# Trial closed\nThis Space serves saved evidence only. Native inference is disabled.")
    section = gr.Dropdown(["status", "receipts", "assets", "environment", "closure"], value="closure", label="Saved section")
    output = gr.JSON(label="Archived evidence")
    gr.Button("Read saved evidence").click(get_evidence, inputs=[section], outputs=[output], api_name="get_evidence")
    gr.Button("Trial closed").click(trial_closed, outputs=[output], api_name="trial_closed")

demo.queue().launch(mcp_server=True, show_error=True)
