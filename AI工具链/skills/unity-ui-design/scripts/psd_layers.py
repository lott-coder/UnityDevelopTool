# /// script
# requires-python = ">=3.11"
# dependencies = ["psd-tools[composite]==1.28.0"]
# ///
"""Inspect a PSD and export selected standalone layers without editing the source."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from psd_tools import PSDImage
from psd_tools.api.layers import AdjustmentLayer, TypeLayer


def walk_layers(container, parent_id=None):
    for index, layer in enumerate(container):
        layer_id = str(index) if parent_id is None else f"{parent_id}/{index}"
        yield layer_id, parent_id, layer
        if layer.is_group():
            yield from walk_layers(layer, layer_id)


def export_issue(layer):
    if layer.is_group() or isinstance(layer, (AdjustmentLayer, TypeLayer)):
        return f"{layer.kind} layer requires project UI or a composite supplied by the designer"
    if layer.clipping:
        return "clipped layer requires its base layer"
    if layer.width <= 0 or layer.height <= 0:
        return "layer bounds are empty"
    return None


def describe_layer(layer_id, parent_id, layer):
    result = {
        "id": layer_id,
        "parent_id": parent_id,
        "name": layer.name,
        "kind": layer.kind,
        "bbox": layer.bbox,
        "visible": layer.visible,
        "effective_visible": layer.is_visible(),
        "opacity": layer.opacity,
        "blend_mode": layer.blend_mode.name,
        "has_mask": layer.has_mask() or layer.has_vector_mask(),
        "has_effects": layer.has_effects(),
        "has_clipping_layers": bool(layer.clip_layers),
        "export_issue": export_issue(layer),
    }
    if isinstance(layer, TypeLayer):
        result["text"] = {
            "value": layer.text,
            "font_names": layer.font_names,
            "transform": layer.transform,
            "paragraphs": [
                {
                    "justification": paragraph.style.justification.name,
                    "runs": [
                        {
                            "text": run.text,
                            "font": run.style.font_name,
                            "font_size": run.style.font_size,
                            "fill_color_argb": run.style.fill_color,
                        }
                        for run in paragraph.runs
                    ],
                }
                for paragraph in layer.typesetting
            ],
        }
    return result


def inspect_document(document, output):
    payload = {
        "width": document.width,
        "height": document.height,
        "layers": [describe_layer(*entry) for entry in walk_layers(document)],
    }
    content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if output is None:
        sys.stdout.buffer.write(content.encode("utf-8"))
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write(content)


def export_layers(document, layer_ids, output):
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")

    layers = {layer_id: layer for layer_id, _, layer in walk_layers(document)}
    selected = {}
    for layer_id in layer_ids:
        if layer_id not in layers:
            raise ValueError(f"Unknown layer ID {layer_id!r}; inspect this PSD again")
        layer = layers[layer_id]
        issue = export_issue(layer)
        if issue:
            raise ValueError(f"Layer {layer_id} ({layer.name}): {issue}")
        selected[layer_id] = layer

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".psd-", dir=output.parent) as temporary:
        staging = Path(temporary) / "slices"
        staging.mkdir()
        for layer_id, layer in selected.items():
            image = layer.composite(viewport=layer.bbox, layer_filter=lambda item: item is layer)
            if image is None:
                raise ValueError(f"Layer {layer_id} ({layer.name}) did not render")
            name = f"layer-{layer_id.replace('/', '-')}.png"
            image.convert("RGBA").save(staging / name)
        staging.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Write document and layer metadata as JSON")
    inspect.add_argument("psd", type=Path)
    inspect.add_argument("-o", "--output", type=Path, help="New JSON file (default: stdout)")
    export = commands.add_parser("export", help="Render selected layers as PNGs")
    export.add_argument("psd", type=Path)
    export.add_argument("--layer", action="append", required=True, help="Layer ID from inspect (repeatable)")
    export.add_argument("-o", "--output", type=Path, required=True, help="New directory for the PNGs")
    args = parser.parse_args()

    try:
        document = PSDImage.open(args.psd)
        if args.command == "inspect":
            inspect_document(document, args.output)
        else:
            export_layers(document, args.layer, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
