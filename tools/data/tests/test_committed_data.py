"""Sanity tests of the committed data files (formats, tag sets, gates). Run after the import scripts."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_lexicon
import check_licenses
import check_lexicon
import common
import leakage
import make_manifest

CORPORA = (("open", "train.tsv"), ("open", "dev.tsv"), ("open", "test.tsv"), ("masc", "masc.tsv"),
           ("silver", "silver.tsv"), ("eval", "ste-challenge", "test.tsv"), ("eval", "shapes-dev", "dev.tsv"),
           ("eval", "shapes-dev", "hard.tsv"), ("eval", "shapes-dev", "compound-head.tsv"), ("eval", "shapes-dev", "headings.tsv"),
           ("eval", "shapes-dev", "named-state.tsv"))


class CommittedDataTests(unittest.TestCase):
    def test_corpora_use_only_the_seventeen_tags_and_rejoin_to_text(self):
        for parts in CORPORA:
            path = os.path.join(common.DATA, *parts)
            for sentence in common.read_corpus(path)[1]:
                for row in sentence["rows"]:
                    self.assertTrue(row[1] in common.UPOS_SET or (row[1] == "_" and common.base_status(row[2]) == "masked"), (parts, sentence["sent_id"]))
                    common.parse_status(row[2])  # a known status, known flags in canonical order
                self.assertEqual("".join(r[0] for r in sentence["rows"]), sentence["text"].replace(" ", ""), sentence["sent_id"])

    def test_manifest_matches_the_files(self):
        manifest = os.path.join(common.DATA, "MANIFEST.tsv")
        recorded = [tuple(line.split("\t")) for line in common.read_lines(manifest) if line and not line.startswith("# ")]
        self.assertEqual(recorded, make_manifest.entries())

    def test_lexicon_gate_holds_on_train_and_dev(self):
        lexicon = common.read_lexicon(os.path.join(common.DATA, "lexicon", "lexicon.tsv"))
        for name in ("train.tsv", "dev.tsv"):
            stats, _ = check_lexicon.measure(lexicon, os.path.join(common.DATA, "open", name))
            self.assertGreaterEqual(check_lexicon.pct(stats["n_covered"], stats["n_tokens"]), check_lexicon.GATE, name)

    def test_training_data_shares_no_sentence_or_document_with_committed_evaluation_data(self):
        keys, documents = leakage.evaluation_keys(include_ud=False)
        for parts in (("open", "train.tsv"), ("masc", "masc.tsv"), ("silver", "silver.tsv")):
            for sentence in common.read_corpus(os.path.join(common.DATA, *parts))[1]:
                self.assertIsNone(leakage.match(sentence["text"], keys), (parts, sentence["sent_id"]))
                self.assertNotIn(sentence["source_id"], documents, (parts, sentence["sent_id"]))

    def test_data_files_end_with_exactly_one_newline(self):
        for folder, folders, files in os.walk(common.DATA):
            for name in files:
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    payload = handle.read()
                self.assertTrue(payload.endswith(b"\n"), common.rel(path))
                self.assertFalse(payload.endswith(b"\n\n"), common.rel(path) + " ends with a blank line")

    def test_masc_sources_list_every_document_with_its_counts(self):
        counts = {}
        for sentence in common.read_corpus(os.path.join(common.DATA, "masc", "masc.tsv"))[1]:
            entry = counts.setdefault(sentence["source_id"], [0, 0])
            entry[0] += 1
            entry[1] += len(sentence["rows"])
        listed = {}
        for line in common.read_lines(os.path.join(common.DATA, "masc", "sources.tsv")):
            if line and not line.startswith("#"):
                document, genre, license_basis, sentences, tokens = line.split("\t")
                self.assertNotIn(document, listed)
                self.assertEqual("CC BY 3.0 US", license_basis, document)
                listed[document] = [int(sentences), int(tokens)]
        self.assertEqual(counts, listed)

    def test_lexicon_rows_are_sorted_and_valid(self):
        previous = None
        for line in common.read_lines(os.path.join(common.DATA, "lexicon", "lexicon.tsv")):
            if line.startswith("# "):
                continue
            spelling, tags = line.split("\t")
            self.assertTrue(set(tags.split(" ")) <= common.UPOS_SET)
            self.assertEqual(tags, " ".join(sorted(tags.split(" "))))
            if previous is not None:
                self.assertLess(previous.encode("utf-8"), spelling.encode("utf-8"))
            previous = spelling


class CommittedAnalysesTests(unittest.TestCase):
    """The committed data/lexicon/analyses.tsv: header, order, subset of lexicon.tsv, vocabulary, examples."""

    @classmethod
    def setUpClass(cls):
        cls.lexicon = common.read_lexicon(os.path.join(common.DATA, "lexicon", "lexicon.tsv"))
        cls.analyses, cls.declared = build_lexicon.read_analyses(os.path.join(common.DATA, "lexicon", "analyses.tsv"))

    def test_header_counts_and_pinned_commit_match_the_table(self):
        self.assertEqual((len(self.analyses), sum(len(items) for items in self.analyses.values())), self.declared)
        header = [line for line in common.read_lines(os.path.join(common.DATA, "lexicon", "analyses.tsv")) if line.startswith("# ")]
        self.assertTrue(any("pinned source commit " + common.SOURCE_COMMIT in line for line in header))

    def test_rows_ascend_by_utf8_bytes(self):
        spellings = [s.encode("utf-8") for s in self.analyses]
        self.assertEqual(spellings, sorted(spellings))
        self.assertEqual(len(spellings), len(set(spellings)))

    def test_spellings_and_tags_are_a_subset_of_the_lexicon(self):
        for spelling, items in self.analyses.items():
            self.assertIn(spelling, self.lexicon)
            for tag, _, _ in items:
                self.assertIn(tag, self.lexicon[spelling], spelling)

    def test_each_list_is_distinct_ordered_and_follows_the_vocabulary(self):
        for spelling, items in self.analyses.items():
            keys = [(tag, lemma.encode("utf-8"), features.encode("utf-8")) for tag, lemma, features in items]
            self.assertEqual(keys, sorted(set(keys)), spelling)
            for _, lemma, features in items:
                self.assertTrue(lemma and not any(ch.isspace() for ch in lemma) and common.nfc(lemma) == lemma, spelling)
                self.assertEqual(features, build_lexicon.analysis_features(features.replace("|", "+")), spelling)

    def test_examples_of_the_documentation(self):
        self.assertEqual(self.analyses["tests"], [("NOUN", "test", "Number=Plur"), ("VERB", "test", "Person=3|Tense=Pres")])
        self.assertEqual(self.analyses["the"], [("DET", "the", "")])
        self.assertIn(("AUX", "be", "Person=3|Tense=Pres"), self.analyses["is"])
        self.assertEqual(self.analyses["went"], [("VERB", "go", "Tense=Past")])
        self.assertEqual(self.analyses["'hood"], [("NOUN", "'hood", "Number=Sing")])

    def test_rebuild_from_the_form_tables_equals_the_committed_table_when_the_source_directory_is_given(self):
        # Arrange: the form tables are pinned by hash and kept outside the repository; without the directory this test is skipped
        source_dir = os.environ.get("PARTOFSPEECH_SOURCE_DIR")
        if not source_dir:
            self.skipTest("set PARTOFSPEECH_SOURCE_DIR to the directory that holds the pinned input files to run this rebuild")
        # Act
        analyses = build_lexicon.build_analyses(build_lexicon.form_files(source_dir), self.lexicon, build_lexicon.read_closed_class())
        # Assert
        differences = build_lexicon.analyses_differences(build_lexicon.analyses_lines(analyses),
                                                         common.read_lines(os.path.join(common.DATA, "lexicon", "analyses.tsv")))
        self.assertEqual([], differences)

    def test_tools_that_read_the_pinned_inputs_refuse_to_run_without_the_source_directory(self):
        # Arrange: every mode of build_lexicon.py (the pin writer included) and the sweep of check_lexicon.py read or pin
        # the form tables of the source directory, so each must stop at the argument parser with a usage message
        tools = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        commands = (["build_lexicon.py", "--write-pins"], ["build_lexicon.py", "--analyses-only"],
                    ["build_lexicon.py", "--check-analyses"], ["build_lexicon.py"], ["check_lexicon.py", "--sweep"])
        for command in commands:
            # Act
            result = subprocess.run([sys.executable, os.path.join(tools, command[0])] + command[1:],
                                    capture_output=True, text=True, timeout=120)
            # Assert: exit code 2 of the argument parser, a message that names the option, and no traceback
            self.assertEqual(2, result.returncode, command)
            self.assertIn("--source-dir", result.stderr, command)
            self.assertNotIn("Traceback", result.stderr, command)

    def test_license_check_accepts_the_committed_corrections(self):
        # Arrange and Act: run the license check of the staged corrections on the committed folder
        with contextlib.redirect_stdout(io.StringIO()):
            findings = check_licenses.corrections_findings()
        # Assert
        self.assertEqual([], findings)

    def test_corrections_readme_links_the_masc_attribution_that_exists(self):
        # Arrange
        with open(os.path.join(common.DATA, "corrections", "README.md"), encoding="utf-8") as handle:
            readme = handle.read()
        # Act and Assert: the link resolves from the folder of the README
        self.assertIn(check_licenses.MASC_ATTRIBUTION_LINK, readme)
        self.assertTrue(os.path.exists(os.path.join(common.DATA, "corrections", "..", "masc", "ATTRIBUTION.md")))


class CorrectionsLicenseCheckTests(unittest.TestCase):
    """The license check of data/corrections on a miniature data folder: what it accepts and what it refuses."""

    LICENSE = "# license = CC0-1.0 for the labels; MASC text is CC BY 3.0 US, see data/masc/ATTRIBUTION.md"
    COLUMNS = "# columns = source, split, source_id, sent_id, token_index, token, rule, reason, provenance"

    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.write("masc/ATTRIBUTION.md", "# MASC Attribution\n")
        self.write("masc/sources.tsv", "# masc\nmasc:written/a\tblog\tCC BY 3.0 US\t1\t2\nmasc:written/b\tblog\tCC BY-SA 4.0\t1\t2\n")
        self.write("open/sources.tsv", "source_id\tfamily\ngutenberg-1\tgutenberg\n")
        self.write("silver/sources.tsv", "# silver\ngutenberg-2\tgutenberg\n")
        self.write("corrections/README.md", "License: CC0-1.0\n\n[MASC](../masc/ATTRIBUTION.md)\n")

    def write(self, relative, text):
        path = os.path.join(self.base, *relative.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def table(self, rows, license_line=None):
        self.write("corrections/exceptions.tsv", "\n".join([license_line or self.LICENSE, self.COLUMNS] + rows) + "\n")

    def findings(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return check_licenses.corrections_findings(self.base)

    def test_listed_documents_of_every_source_pass(self):
        # Arrange
        self.table(["masc\t-\tmasc:written/a\ts1\t1\tx\tr\tok\tp", "open\ttrain\tgutenberg-1\ts2\t1\tx\tr\tok\tp",
                    "silver\t-\tgutenberg-2\ts3\t1\tx\tr\tok\tp"])
        # Act and Assert
        self.assertEqual([], self.findings())

    def test_masc_document_with_another_license_is_refused(self):
        # Arrange
        self.table(["masc\t-\tmasc:written/b\ts1\t1\tx\tr\tok\tp"])
        # Act
        findings = self.findings()
        # Assert
        self.assertEqual(1, len(findings))
        self.assertIn("masc:written/b", findings[0])

    def test_unlisted_document_and_wrong_source_are_refused(self):
        # Arrange: a document that no table lists, and an open document named as a silver row
        self.table(["masc\t-\tmasc:written/zzz\ts1\t1\tx\tr\tok\tp", "silver\t-\tgutenberg-1\ts2\t1\tx\tr\tok\tp"])
        # Act and Assert
        self.assertEqual(2, len(self.findings()))

    def test_restricted_license_text_in_a_label_cell_is_refused_but_not_in_a_text_cell(self):
        # Arrange: a reason that names a share-alike license, and a token that is the word `Wikipedia`
        self.table(["open\ttrain\tgutenberg-1\ts1\t1\tWikipedia\tr\tCC BY-SA text\tp"])
        # Act
        findings = self.findings()
        # Assert
        self.assertEqual(1, len(findings))
        self.assertIn("column reason", findings[0])

    def test_missing_license_declaration_or_attribution_is_refused(self):
        # Arrange: no CC0 declaration, and a README that does not link the attribution
        self.table([], license_line="# license = CC0-1.0")
        self.write("corrections/README.md", "License: CC0-1.0\n\nsee masc/ATTRIBUTION.md\n")
        # Act
        findings = self.findings()
        # Assert
        self.assertEqual(2, len(findings))
        self.assertTrue(any("does not link" in finding for finding in findings))
        self.assertTrue(any("needs one '# license' line" in finding for finding in findings))

    def test_malformed_row_is_refused(self):
        # Arrange
        self.table(["open\ttrain\tgutenberg-1"])
        # Act and Assert
        self.assertTrue(any("cells" in finding for finding in self.findings()))


if __name__ == "__main__":
    unittest.main()
