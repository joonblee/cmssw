"""Select one complete PDF+alpha_s family and the six off-central scale points."""
import json
import re
import xml.etree.ElementTree as ET

SET = "NNPDF31_nnlo_as_0118_mc_hessian_pdfas"
POINTS = {(0.5,0.5), (0.5,1.), (1.,0.5), (1.,2.), (2.,1.), (2.,2.)}

def number(text, keys):
    m = re.search(r'(?<!\w)(?:' + keys + r')\s*=\s*([0-9.eE+-]+)', text, re.I)
    return float(m.group(1)) if m else None

def select_weights(path):
    with open(path) as stream:
        data = json.load(stream)
    headers = [h["text"] for h in data["lhe_headers"] if h["tag"].lower() == "initrwgt"]
    if len(headers) != 1:
        raise ValueError("Expected one initrwgt header in " + path)
    root = ET.fromstring("<root>" + headers[0] + "</root>")
    scales, members = {}, {}
    def record(table, key, wid):
        if key in table and table[key] != wid:
            raise ValueError("Ambiguous LHE definition for " + str(key))
        table[key] = wid

    def visit(node, group=""):
        if node.tag == "weightgroup":
            group = node.get("name", node.get("type", "")).strip()
        if node.tag == "weight":
            wid = node.attrib["id"]
            text = " ".join(node.itertext()) + " " + " ".join(k+"="+v for k,v in node.attrib.items())
            r = number(text, "muR|renscfact")
            f = number(text, "muF|facscfact")
            pdf = number(text, "lhapdf|pdf|pdfset")
            point = (r,f)
            if group.lower() in ("central scale variation", "scale variation", "scale_variation", "scale_variations"):
                if point in POINTS and pdf in (None,325300):
                    record(scales, point, wid)
            elif group == SET and r in (None,1.) and f in (None,1.):
                if pdf is not None and pdf.is_integer() and 325300 <= pdf <= 325402:
                    record(members, int(pdf), wid)
        for child in node:
            visit(child, group)
    visit(root)
    missing = sorted(set(range(325301,325403)) - members.keys())
    if missing or scales.keys() != POINTS:
        raise ValueError("Incomplete selection: scale points %s, missing PDF/alpha_s IDs %s. Inspect initrwgt." %
                         (sorted(scales), missing[:12]))
    ids = [scales[k] for k in sorted(scales)] + [members[k] for k in sorted(members)]
    if len(set(ids)) != len(ids) or not set(ids).issubset(w["id"] for w in data["lhe_weights"]):
        raise ValueError("Selected IDs are duplicated or absent from the event weights")
    print("Selected LHE weights:", len(ids), "scale:", ids[:6], "PDF:", SET, "alpha_s:", ids[-2:])
    return ids, headers[0]


def read_reference(filename):
    """Read the first event and run independently of Rivet, in a CMSSW shell."""
    from DataFormats.FWLite import Events, Runs, Handle
    events = Events([filename])
    event = next(iter(events))
    for label in ("externalLHEProducer", "source"):
        handle = Handle("LHEEventProduct")
        try:
            event.getByLabel(label, handle)
        except RuntimeError:
            continue
        if handle.isValid() and len(handle.product().weights()):
            break
    else:
        raise ValueError("No nonempty LHEEventProduct in " + filename)
    weights = [{"id": str(w.id)} for w in handle.product().weights()]
    runs = Runs([filename])
    run = next(iter(runs))
    info = Handle("LHERunInfoProduct")
    run.getByLabel(label, info)
    if not info.isValid():
        raise ValueError("Missing LHERunInfoProduct for " + label)
    product = info.product()
    headers = []
    it = product.headers_begin()
    for _ in range(product.headers_size()):
        item = it.__deref__()
        if str(item.tag()).lower() == "initrwgt":
            headers.append({"tag": str(item.tag()), "text": "".join(str(x)+"\n" for x in item.lines())})
        it.__preinc__()
    return {"lhe_weights": weights, "lhe_headers": headers}


if __name__ == "__main__":
    import sys
    from pathlib import Path
    if len(sys.argv) == 2:
        select_weights(sys.argv[1])
    elif len(sys.argv) == 3:
        data = read_reference(sys.argv[1])
        with Path(sys.argv[2]).open("x") as output:
            json.dump(data, output)
        select_weights(sys.argv[2])
    else:
        raise SystemExit("Usage: selectDYWeights.py [input.root] reference.weights.json")
