"""Select one complete PDF+alpha_s family and the six off-central scale points."""
import json
import re
import xml.etree.ElementTree as ET

SET = "NNPDF31_nnlo_as_0118_mc_hessian_pdfas"
POINTS = {(0.5,0.5), (0.5,1.), (1.,0.5), (1.,2.), (2.,1.), (2.,2.)}

def number(text, keys):
    m = re.search(r'(?<!\w)(?:' + keys + r')\s*=\s*([0-9.eEdD+-]+)', text, re.I)
    return float(m.group(1).lower().replace("d", "e")) if m else None

def select_weights(path):
    with open(path) as stream:
        data = json.load(stream)
    ids, header = select_metadata(data, str(path))
    print("Selected LHE weights:", len(ids), "scale:", ids[:6], "PDF central:", ids[6], "alpha_s:", ids[-2:])
    return ids, header


def select_metadata(data, path="metadata"):
    headers = [h["text"] for h in data["lhe_headers"] if h["tag"].lower() == "initrwgt"]
    if len(headers) != 1:
        raise ValueError("Expected one initrwgt header in " + path)
    root = ET.fromstring("<root>" + headers[0] + "</root>")
    powheg = any(g.get("name", "").strip() == "PDF_variation1" for g in root.iter("weightgroup"))
    family = "PDF_variation1" if powheg else SET
    base = 306000 if powheg else 325300
    scales, members = {}, {}
    def record(table, key, wid):
        if key in table and table[key] != wid:
            raise ValueError("Ambiguous LHE definition for " + str(key))
        table[key] = wid

    # MG5 may give the scale grid and the PDF ensemble the same group
    # name. Classify direct children separately, even for nested groups.
    for group in root.iter("weightgroup"):
        name = group.get("name", group.get("type", "")).strip()
        scale_group = name.lower() in ("central scale variation", "scale variation",
                                      "scale_variation", "scale_variations")
        if not scale_group and name != family:
            continue
        rows = []
        for node in group.findall("weight"):
            attrs = {k.lower(): v for k, v in node.attrib.items()}
            text = " ".join(node.itertext())
            if "dyn_scale" in attrs or "alpsfact" in attrs or re.search(
                    r"\b(?:dyn_scale(?:_choice)?|alpsfact)\s*=", text, re.I):
                continue

            def field(keys):
                # PDF=325300 in the description denotes the base set even
                # when the XML PDF attribute identifies an individual member.
                for key in keys.split("|"):
                    if key.lower() in attrs:
                        return float(attrs[key.lower()].lower().replace("d", "e"))
                return number(text, keys)

            rows.append((node.attrib["id"], (field("muR|renscfact"), field("muF|facscfact")),
                         field("lhapdf|pdf|pdfset")))
        has_members = any(pdf is not None and base < pdf <= base + 102 for _, _, pdf in rows)
        for wid, point, pdf in rows:
            if (point in POINTS and (pdf == base or (not powheg and pdf is None))
                    and (not powheg or name == "scale_variation")):
                record(scales, point, wid)
            elif name == family and has_members and all(x in (None, 1.) for x in point):
                if pdf is not None and pdf.is_integer() and base <= pdf <= base + 102:
                    record(members, int(pdf), wid)
    missing = sorted(set(range(base, base + 103)) - members.keys())
    if missing or scales.keys() != POINTS:
        raise ValueError("Incomplete selection: scale points %s, missing PDF/alpha_s IDs %s. Inspect initrwgt." %
                         (sorted(scales), missing[:12]))
    ids = [scales[k] for k in sorted(scales)] + [members[k] for k in sorted(members)]
    if len(set(ids)) != len(ids) or not set(ids).issubset(w["id"] for w in data["lhe_weights"]):
        raise ValueError("Selected IDs are duplicated or absent from the event weights")

    return ids, headers[0]


def dy_groups(data, sherpa_candidate=False):
    """Build independent components from the actual Rivet metadata, without LHAPDF."""
    if sherpa_candidate:
        gen = data["generator_weights"]
        if (data.get("lhe_weights") or len(gen) != 107 or gen[0]["name"] != ""
                or any(not w["name"].startswith("GEN_%d_" % i) or w.get("description")
                       for i, w in enumerate(gen[1:], 1))):
            raise ValueError("Expected the unnamed 107-entry Sherpa GEN layout")
        names = [w["name"] for w in gen[4:]]
        groups = {}
        method = "replicas"
    else:
        ids, _ = select_metadata(data)
        lookup = {w["id"]: w["name"] for w in data["lhe_weights"]}
        if len(lookup) != len(data["lhe_weights"]):
            raise ValueError("Duplicate LHE IDs")
        names = [lookup[i] for i in ids]
        groups = {"scale": {"method": "envelope", "weights": names[:6]}}
        names = names[6:]
        method = "symmhessian"
    groups["pdf"] = {"method": method, "central": names[0], "weights": names[1:101]}
    groups["alphas"] = {"method": "half_difference", "weights": names[101:]}
    return groups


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
