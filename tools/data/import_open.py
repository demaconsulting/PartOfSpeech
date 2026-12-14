"""Import the CC0 open English POS corpus (authored by DEMA Consulting) as UPOS-only training and evaluation files.

The open corpus already carries UPOS. The import is a lossless projection of the columns
`id form lemma upos collapsed feats consensus` to `form upos status` (status = the consensus column, kept as written, so a `+mentioned` or `+foreign` flag survives), written in
the shared corpus block format of tools/data/common.py. `sources.tsv` and `LICENSE` are copied (the row of the
simplified-technical-English probe sentences of `sources.tsv` is rewritten to this repository's naming, see rewrite_sources).

Inputs are the DEMA Consulting source files pinned in tools/data/pins/source-inputs.tsv (source commit 6530de19...). They are
kept outside this repository: give the directory that holds them with --source-dir.

  python tools/data/import_open.py --source-dir PATH_TO_PINNED_INPUT_FILES

Output (deterministic, bit-identical on a re-run): data/open/{train,dev,test}.tsv, data/open/sources.tsv, data/open/LICENSE
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

SPLITS = {"train": (11990, 209224), "dev": (1489, 26232), "test": (1501, 26185)}
STATUSES = ("unanimous", "disputed", "unchecked")

# The simplified-technical-English probe sentences are named for this repository: the id, the title and the author of
# the sources.tsv row that carries this text hash are rewritten on import (and the ids of its sentences, see import_eval.py).
STE_SOURCE_ID = "dema-ste-probe"
STE_TEXT_SHA256 = "50656f7016b005958b25b28d47d797aee1f3343adf38a28c4169e6a679e48c03"
STE_TITLE = "DEMA Consulting simplified-technical-English probe sentences"
STE_AUTHOR = "DEMA Consulting (written by the project, annotated by LLM annotators)"


def rewrite_sources(text):
    """Text of sources.tsv with the id, title and author of the probe-sentence row set to this repository's naming."""
    lines = text.split("\n")
    found = 0
    for index, line in enumerate(lines):
        cells = line.split("\t")
        if len(cells) == 12 and cells[10] == STE_TEXT_SHA256:
            cells[0], cells[2], cells[4] = STE_SOURCE_ID, STE_TITLE, STE_AUTHOR
            lines[index] = "\t".join(cells)
            found += 1
    if found != 1:
        raise ValueError("sources.tsv: expected one row of the simplified-technical-English probe sentences, got " + str(found))
    return "\n".join(lines)


def read_projected(path):
    """Sentences of an open-corpus file projected to form, upos, status (extra comment lines kept in `extra`)."""
    header, sentences = common.read_corpus(path, strict=False)  # the source has seven columns; they are validated below
    out = []
    for sentence in sentences:
        rows = []
        for cells in sentence["rows"]:
            if len(cells) != 7:
                raise ValueError(sentence["sent_id"] + ": expected 7 columns, got " + str(len(cells)))
            _, form, _, upos, _, _, status = cells
            if upos not in common.UPOS_SET:
                raise ValueError(sentence["sent_id"] + ": unknown UPOS " + upos)
            try:
                base, _ = common.parse_status(status)  # `unanimous+mentioned` is valid; the flags are kept as written
            except ValueError as error:
                raise ValueError(sentence["sent_id"] + ": " + str(error)) from error
            if base not in STATUSES:
                raise ValueError(sentence["sent_id"] + ": unknown status " + status)
            rows.append([common.nfc(form), upos, status])
        text = common.nfc(sentence["text"])
        if "".join(r[0] for r in rows) != text.replace(" ", ""):
            raise ValueError(sentence["sent_id"] + ": tokens do not rejoin to the text")
        extra = ["# %s = %s" % (k, v) for k, v in sentence["comments"].items() if k not in ("sent_id", "source_id", "text")]
        out.append({"sent_id": sentence["sent_id"], "source_id": sentence["source_id"], "text": text, "rows": rows,
                    "extra": extra})
    return out


def project(path, split, sha):
    out = read_projected(path)
    sentences_expected, tokens_expected = SPLITS[split]
    tokens = sum(len(s["rows"]) for s in out)
    if (len(out), tokens) != (sentences_expected, tokens_expected):
        raise ValueError("%s: expected %d sentences and %d tokens, got %d and %d"
                         % (split, sentences_expected, tokens_expected, len(out), tokens))
    head = [
        "# corpus = DemaConsulting.PartOfSpeech open corpus, %s split (UPOS projection of the open English POS corpus authored by DEMA Consulting)" % split,
        "# license = CC0-1.0 for annotations and selection; sentences are public domain or CC0 per source, see sources.tsv",
        "# columns = form, upos, status",
        "# status = unanimous | disputed | unchecked (consensus of the two annotators; unchecked = no second annotator)",
        "# origin = DEMA Consulting source commit %s, corpus/open/representative/data/%s.tsv, sha256 %s" % (common.SOURCE_COMMIT, split, sha),
    ]
    common.write_corpus(os.path.join(common.DATA, "open", split + ".tsv"), common.with_flag_documentation(head, out), out)
    return len(out), tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source-dir", required=True, help="directory that holds the pinned input files (DEMA Consulting source commit)")
    args = parser.parse_args()
    pins = common.read_pins("source-inputs.tsv")
    for split in SPLITS:
        relpath = "corpus/open/representative/data/%s.tsv" % split
        sha = pins[relpath][0]
        path = common.source_file(relpath, args.source_dir, sha)
        sentences, tokens = project(path, split, sha)
        print("%s: %d sentences, %d tokens" % (split, sentences, tokens))
    relpath = "corpus/open/sources.tsv"
    path = common.source_file(relpath, args.source_dir, pins[relpath][0])
    with open(path, "rb") as handle:
        text = handle.read().decode("utf-8")
    with open(os.path.join(common.DATA, "open", "sources.tsv"), "wb") as handle:
        handle.write(rewrite_sources(text).encode("utf-8"))
    print("copied sources.tsv")
    relpath = "corpus/open/LICENSE"
    path = common.source_file(relpath, args.source_dir, pins[relpath][0])
    shutil.copyfile(path, os.path.join(common.DATA, "open", "LICENSE"))
    print("copied LICENSE")


if __name__ == "__main__":
    main()
