## ModelTrainer

![Part Of Speech Structure](PartOfSpeechView.svg)

### Purpose

`ModelTrainer` is the build-time tool `tools/DemaConsulting.PartOfSpeech.Trainer` that trains the averaged-perceptron
weights that the package embeds (`src/DemaConsulting.PartOfSpeech/Resources/weights.bin`) from the committed corpora,
with the feature extractor, the lexicon restriction and the weights writer of the library itself. It also selects every
setting of the model on development data only, and it checks that the committed weights are exactly what the committed
corpora and the committed configuration produce. It also chooses the confidence thresholds on development data and runs
the one held-out evaluation of the frozen model (see *Confidence Thresholds* and *Held-Out Evaluation*). It is a unit
directly under the system, like `Upos`. It is not part of the NuGet package and not part of the runtime; the library
never calls it. The tool is a .NET 10 console program (`Program.cs`, `ConfigFile.cs`, `OperatingPointsFile.cs`,
`RunLog.cs`) with an engine in two folders (`Training/` and `Evaluation/`); the engine files use only the base class
library, so they are compiled into the test project and run by the unit tests on every target framework, including .NET
Framework.

### Data Model

- **`TrainingConfig`** and **`SourceConfig`** (`Training/TrainingConfig.cs`): the complete description of one run, a
  plain validated object. A source has a name, a repository-relative path, an integer `Weight` (how many times its
  sentences enter every epoch; 0 leaves it out), `MaskDisputed`, `MinSilverProbability`, `SamplePermille` and
  `MaxSentences`. The run has `Epochs`, `HashBits` (18 to 24), `MinCount`, `PruneThreshold`, `QuantScale` (a power of
  two; the file scale is its reciprocal, which is exact), `Seed`, `Restriction` (`None`, `History` or `Full`),
  `History` (`Predicted` or `Gold`), `Temperature` and `ImageSha256`, and the context feature groups: `Features` (a list
  of group names, empty by default; `positionCues` (F1), `clauseCues` (F2), `rightPreview` (F3), `inflection` (F4),
  `titleCaseLine` (F5);
  `ResolveGroups` maps them to the `FeatureGroups` flags and `Validate` refuses an unknown or repeated name) and
  `PreviewFolds` (2 to 10, default 5, used only with `rightPreview`). There is no floating-point training setting:
  the temperature is chosen once by the `calibrate` command and is only written into the file header.
- **`training.json`** (`ConfigFile.cs`, System.Text.Json, strict: an unknown member or an out-of-range value is an
  error): the committed selected configuration in canonical form, so that rewriting it makes no changes (`features` and
  `previewFolds` are written only while a group is selected, so the committed form of a configuration without groups
  does not change). The selected values are in *Selection of the Shipped Model* below.
- **`TrainingSentence`** (`Training/CorpusReader.cs`): the tokens of a sentence, the gold tag of every token or "no
  signal" (a masked token), the marks of every token and the id of the sentence. The marks (`TokenMarks`: `Foreign`,
  `Mentioned`) come from the status cell of a corpus row, `status[+flag...]` (`CorpusStatus`, same file); the reader
  masks by the status only and never lets a flag change a tag, a mask or a count, and the trainer does not use the
  flags yet.
- **`AveragedPerceptron`** (`Training/AveragedPerceptron.cs`): the dense tables of the weights `W` (`int`) and of the
  time-weighted update sums `U` (`long`), each `2^hashBits * 17` cells, the step counter `T` and the number of
  mistakes.
- **`DeterministicRandom`** (`Training/DeterministicRandom.cs`): SplitMix64 with a Fisher-Yates shuffle; the sequence
  for seed 0 is pinned by a test.
- **`QuantizedPredictor`** (`Training/QuantizedPredictor.cs`): the trainer's own greedy predictor over quantized rows
  for a set of feature groups (two decoding passes with the right preview group); a test proves that it gives the tags
  of `TagDecoder` for every group.
- **`Jackknife`** (`Training/Jackknife.cs`): the folds by groups of documents that share sentence keys, and the preview
  tags of the right preview group
  (see *Context-Feature Experiment*).
- **`ArmEvaluationData`**, **`ArmEvaluation`**, **`ArmConfigEcho`** and **`ArmInputs`** (`Evaluation/ArmEvaluation.cs`):
  the development data of the command `eval-arm`, the scoring of one weights file and the hand-written JSON writer of
  its result (see *Context-Feature Experiment*); `DevSets.ReadUdDev` reads the mapped development part of the external
  treebank from the local cache.
- **`DataGuard`** (`Evaluation/DevSets.cs`): the allow-list of the two development files, the deny-list for training
  sources, which works on the canonical path (absolute, with symbolic links and junctions resolved on .NET 6 and later)
  and requires a training source to lie below the `data` folder of the repository, and the held-out allow-list (the four
  repository sets and the cache of the external treebank), whose resolver and header check need a validated selection.
  `HeldOutReader` (same file) opens the held-out files and verifies their hashes against `data/MANIFEST.tsv` (the
  treebank against its pins) and their headers. The eleven files of the hard-shape development set (its standard and
  hard tranche, the three single-shape tranches `compound-head`, `headings` and `named-state`, the two follow-up
  tranches `compound-head-2` and `headings-2`, and the four technical tranches `deverbal-heads`, `defined-terms`,
  `step-lines` and `clause-verbs`) have a guard of their own (`ShapesDevelopmentFile`, `ShapesDevelopmentHardFile`,
  `ShapesDevelopmentCompoundHeadFile`, `ShapesDevelopmentHeadingsFile`, `ShapesDevelopmentNamedStateFile`,
  `ShapesDevelopmentCompoundHead2File`, `ShapesDevelopmentHeadings2File`, `ShapesDevelopmentDeverbalHeadsFile`,
  `ShapesDevelopmentDefinedTermsFile`, `ShapesDevelopmentStepLinesFile`, `ShapesDevelopmentClauseVerbsFile`,
  `ShapesDevelopmentFiles` in the order of `ShapesDevTranche`, `EnsureShapesDevelopmentFile`), next to and not inside
  the two-file allow-list; the sources and leakage files of a tranche are not in it, so the guard refuses them.
- **`ShapesDevTranche`**, **`ShapesDevItem`**, **`ShapesDevSets`**, **`ShapesDevShapeResult`**, **`ShapesDevResult`**,
  **`ShapesDevTrancheResults`**, **`ShapesDevEvaluator`** and **`ShapesDevReport`** (`Evaluation/ShapesDev.cs`): one
  judged word of the hard-shape development set (sentence id, document, tokens, target index, the class of its gold tag,
  shape, role, lemma, origin, and the tranche of the file it was read from), the parser, the per-shape results (target
  items and accuracy, noun-verb decisions, harmful errors, the target items and controls that are wrong at a confidence
  of at least 0.90 and 0.95, control items and accuracy, authored counts), the per-tranche
  results (standard, hard, combined), the evaluator and the deterministic Markdown writer. The tokens, tags and status
  cells are read by `CorpusReader.Parse` (one grammar for every corpus file); the extra comments `shape`, `role`,
  `target`, `lemma` and `origin` are read from the same lines.
- **`ShapesDevShapeSpec`**, **`ShapesDevTrancheEvaluator`**, **`ShapesDevReport.RenderTranche`**,
  **`ShapesDevReport.RenderCounts`** and **`ShapesDevCommand`** (`Evaluation/ShapesDevTranches.cs`,
  `ShapesDevSets.TrancheShapes` and `SpecOf`): the shape-spec table of the nine single-shape tranches (the shape id, the
  tags of a target and of a control, and the scoring: by class for `n-compound-head-ambiguous`, `n-named-state` and
  `n-deverbal-head`, by exact tag for `heading-titlecase`, `term-capitalized`, `step-line` and `v-clause-ambiguous`; the
  shapes of the headings and of the four technical tranches have items that carry a `kind` comment: the headings noun
  NOUN, imperative VERB, proper PROPN; the deverbal heads pred, num, ing and other NOUN as targets and verb VERB as
  control; the defined terms noun NOUN and adj ADJ as targets and proper PROPN as control; the step lines imperative
  VERB as target and noun NOUN as control; the clause verbs main and sub VERB as targets and noun NOUN and adj ADJ as
  controls; the other comments of the technical files, `term`, `frame` and `unit`, describe the selection and are not
  read; the follow-up tranches `compound-head-2` and `headings-2` (`ShapesDevTranche.CompoundHead2` and `Headings2`)
  have entries of their own with the shape, scoring and kinds of their first tranches, so `SpecOf(tranche)` tells them
  apart and `SpecOf(shape)` returns the first), the evaluator that judges them through `Metrics.Judge` with a label
  function, the measures `Metrics.ConfidentWrongConfidence` (0.95) and `Metrics.ConfidentWrong90` (0.90: the items that
  are answered wrongly at that confidence or higher), the section renderer, the counts table and the command logic of
  `eval-shapes --tranche` that `Program` calls. The standard, hard and combined output is independent of the technical
  files (`ShapesDevSets.Shapes` has the five original shapes).
- **`ShapesDevCalibration`**, **`CalibrationReport`**, **`CalibrationScope`** and **`CalibrationThresholdRow`**
  (`Evaluation/ShapesDevCalibration.cs`): the calibration measurement of the single-shape tranches, a function of the
  outcomes of `ShapesDevTrancheEvaluator.Judge` (see *Calibration of the Single-Shape Tranches*), with the Wilson score
  interval and the Markdown writer.
- **Metrics** (`Evaluation/Metrics.cs`): per-token outcomes, accuracy, accuracy on lexicon-ambiguous tokens, harmful
  errors (gold NOUN answered VERB or gold VERB answered NOUN with confidence at least 0.45, counted per 1,000
  noun-verb decisions), negative log-likelihood and expected calibration error (15 equal-width bins), and the paired
  bootstrap by document (1,000 resamples, fixed seed) with 95% intervals.
- **`EvalToken`** and **`EvalTally`** (`Evaluation/EvalTally.cs`): a judged token (set, document, sentence, form, gold,
  chosen label, the 17 probabilities and the `Outcome` made by `Metrics.Judge`, so that development and held-out use one
  definition of a decision and a harmful error) and the additive counts of a set of tokens (accuracy, ambiguous
  accuracy, noun-verb decisions, harmful errors, log-likelihood sum, 15 calibration bins, answered and harmful counts at
  every threshold of the grid, the reliability bins, the noun-verb confusion, per-label true and false positives and
  pairs). A bootstrap resample is the sum of the tallies of the drawn documents; a test asserts that the tally agrees
  with `Metrics.Compute`.
- **`ConfidenceCurve`**, **`CurveRow`**, **`ReliabilityRow`**, **`SelectedPoint`** and **`OperatingPointRule`**
  (`Evaluation/ConfidenceCurve.cs`): the threshold grid (0.45 to 0.95 in steps of 0.05, then 0.96 to 0.99, built from
  integer hundredths), the curve of a tally, the reliability table and the selection rule.
- **`ClusterBootstrap`** (`Evaluation/ClusterBootstrap.cs`): percentile intervals of any statistic of a tally over
  resampled clusters (documents, or single rows or sentences for a set without documents); a paired difference is the
  statistic `f - g` on the same draw.
- **`OperatingPointsData`**, **`OperatingPointsExpectation`** and **`SelectedOperatingPoints`**
  (`Evaluation/OperatingPoints.cs`): the content of the selection artifact and the validated proof of a development
  selection; **`OperatingPointsFile`** (`OperatingPointsFile.cs`, System.Text.Json) reads and writes
  `operating-points.json` and `test-results.json` in canonical form and builds the expectation from the embedded model,
  `training.json` and `data/MANIFEST.tsv`.
- **`DevSelection`**, **`SetRecord`**, **`PointResult`**, **`ResultsData`** and **`ReportFormat`**
  (`Evaluation/EvaluationData.cs`) and **`EvaluationReport`** (`Evaluation/EvaluationReport.cs`): the development
  selection, the summaries of the held-out sets, the stop conditions and the deterministic writers of the reports and of
  the per-token dump.
- **`HeldOutSets`**, **`HeldOutData`**, **`UdSentence`** (`Evaluation/HeldOutSets.cs`) and **`HeldOutEvaluator`**
  (`Evaluation/HeldOutEvaluator.cs`): the line parsers of the held-out formats, the data of one run with its documented
  counts, and the judging of every set and view with the embedded model.

### Key Methods

- **Training** (`PerceptronTrainer.Train`): the sentences of all sources are loaded (each repeated by its weight), the
  allowed tags of every token are computed once with `Lexicon.AllowedTags` (the same code that the decoder uses), and
  for every epoch the sentence order is shuffled with `DeterministicRandom` (continuing from the order of the previous
  epoch) and every sentence is decoded from left to right: `FeatureExtractor` gives the buckets of the token (the 22
  base templates, four of which use the two previous tags, and the features of the groups of the run, see
  *Context-Feature Experiment*), the integer scores of the 17 tags are summed, the guess is made, and on a mistake
  against a gold tag the weights of every feature are changed by +1 for the gold tag and -1 for the guessed tag, and the
  update is recorded as `t * delta` in `U`. A token without a training signal is only decoded: it is a step of the
  averaging (because it is decoded at run time) and it enters the history.
- **Predicted history**: the history is the tag that the current weights guessed, as at run time, so the model is
  trained for the conditions it is used under. The restriction mode decides how much of the lexicon the training sees:
  mode `None` guesses among all 17 tags, mode `History` (the shipped mode, "B") updates from the unrestricted guess and
  takes the history from the restricted guess (what the decoder would write), and mode `Full` guesses among the allowed
  tags only; the gold tag counts as allowed when the lexicon misses it, so the update stays defined.
- **Exact averaging and quantization** (`AveragedPerceptron.Quantize`): the averaged weight is `W - U / T`. The stored
  integer is `RoundHalfAwayFromZero(S * (W * T - U) / T)`, evaluated exactly in `long` arithmetic with `S` the
  quantization factor (a power of two), clamped to the 16-bit range without -32768; a weight whose magnitude is at or
  below the prune threshold is dropped, and a row whose weights are all zero is dropped. No floating-point value enters
  the weights. The updates, the sums and the quantization are `checked`, so a run too large for the 64-bit sums fails
  with a clear exception instead of wrapping around; the check costs one flag test per addition and does not change any
  weight of a run that fits (`train --check` still reproduces the committed image).
- **Minimum count**: when `MinCount` is above 1 a feature takes part in training only if it occurs often enough in the
  training signal.
- **Building the file** (`ModelBuilder`): the rows go to `PerceptronModelWriter.Compile` (which orders the buckets) with
  `hashBits`, the temperature, the scale, the feature set version of the groups of the configuration
  (`FeatureExtractor.FeatureSetVersionFor`: 1 without a group, 2 with at least one) and the group mask (the header word
  at offset 40); `Build(..., compress: false)` gives the uncompressed image that is compared and hashed,
  `compress: true` the committed file.
- **`train --check`**: retrains with `training.json`, builds the uncompressed image and compares it with
  `PerceptronModel.ToUncompressedImage` of the committed file and with `imageSha256`; the status is `Current`,
  `Missing`, `Stale` or `Invalid`, and the exit code is 1 with the regeneration command in the message unless the file
  is current. The same method is how `LexiconCompiler --check` works for the lexicon. `build.ps1` and the CI build run
  it (about 15 seconds, on all three operating systems; every job compares its own retraining with the same pinned
  `imageSha256`, so a difference between the operating systems fails the job of that system).
- **Evaluation** (`DevEvaluator`, `DevSets`, `Metrics`, `Calibration`): a weights file is scored on the two development
  sets through the real decoder (`Tagger.Load` on the in-memory file), so a difference between the training predictor
  and the runtime shows up as a measured difference. `Calibration.Fit` chooses the temperature with the minimum
  log-likelihood on the open development split. `compare` runs the paired bootstrap between two weights files.
- **Glossary experiment** (`GlossaryExperiment`, `GlossaryProbe`, `GlossaryFeatures`): see *Glossary Decision*.
- **Glossary evaluation** (`GlossaryEvaluation`, `GlossaryEvaluationReport`): see *Glossary Evaluation*.
- **Shapes development evaluation** (`ShapesDevSets`, `ShapesDevEvaluator`, `ShapesDevReport`): see *Shapes Development
  Evaluation*.
- **Context features** (`PerceptronTrainer`, `Jackknife`, `QuantizedPredictor`, `ArmEvaluation`): see *Context-Feature
  Experiment*.
- **Commands** (`Program.cs`): `train` (with experiment overrides, among them `--features` and `--preview-folds`,
  `--check`, `--update-config`, `--eval`, `--log`, `--calibrate`, `--checkpoints`), `eval`, `eval-shapes` (the
  hard-shape development set; `--weights`, `--label`, `--tranche`), `eval-arm` (`--weights`, `--label`, `--json`; the
  dev-only scoring of a trained arm), `shapes-tokenize` (`--in`, `--out`; the library tokenizer over a text file;
  `DataGuard.EnsureOutsideData` refuses a path inside the repository's data folder, so no repository data), `calibrate`,
  `compare`, `glossary-probe`, `glossary-experiment` and `glossary-eval` (`--seed`, `--resamples`; it takes no weights
  or data path and appends no run-log row), `thresholds` (development data only) and `evaluate` (the one held-out run;
  see *Held-Out Evaluation*); the exit code is 0 for success, 1 for stale weights (or a stop condition that fired in
  `evaluate`) and 2 for a usage or data error. Overrides are rejected together with `--check` and `--update-config`. An
  experiment (overrides or `--calibrate`) must name `--output`, so it can never overwrite the shipped weights
  (`OutputGuard`, which fails fast, before the corpora are loaded, with exit code 2). The README of the tool lists every
  option.

### Determinism Contract

The training is integer arithmetic (`int` weights, `long` sums), the shuffle uses `DeterministicRandom` and never
`System.Random`, the writer sorts the buckets, and the temperature is a configuration value instead of a fitted one, so
the uncompressed image is designed to be byte-identical on every operating system and framework for the same corpora,
configuration and library; the CI build verifies this on Windows, Linux and macOS against one pinned hash. The Deflate
bytes of the committed file depend on the zlib of the runtime, so the check compares uncompressed
images. A test trains a small subset (300 open sentences, three epochs, 18 bits) and compares the SHA-256 of the image
with a pinned value on every target framework, with and without lexicon restriction; if the extractor, the lexicon
or the open training corpus changes, those values must be pinned again (a failing test prints the new hash). The
environmental inputs are the Unicode normalization and the culture-invariant case mapping and character classification
of the few non-ASCII tokens of the corpora, which are stable by Unicode policy; any difference would surface as a
failing `train --check` or golden test in the CI job of that system.

With no feature group (no `features` in the configuration, no `--features` option or `--features none`) none of the
group code runs and the training is the base training: the
golden hashes of the small reference runs are fixed, and the BASE arm of the context-feature experiment reproduces
the weights file of the base feature set byte for byte (`RUN-LOG.md`). The embedded model, which enables the
clause cues, is the one that `train --check` reproduces from `training.json`, and the calibrated run with the
committed seed is byte-identical to the committed weights file. The jackknife is deterministic too: its folds depend
on the document ids and the sentence keys only, and the fold models are trained like any other run.

### Development-Only Selection

Every setting of the shipped model is chosen on development data only: open dev (`data/open/dev.tsv`), gold v2 dev
(`data/eval/gold-v2/dev.tsv`), shapes-dev (standard and hard tranches) and UD-EWT dev (the last two are read by
`eval-shapes` and `eval-arm`; see below and *Context-Feature Experiment*). The rule is code, not convention: evaluation
accepts exactly those two paths (compared as full paths, so a relative spelling or a dotted detour cannot slip past), a
file at a development path must announce a development split in its header, and training sources must lie below the
`data` folder of the repository and are checked against a deny-list that refuses held-out sets, evaluation folders and
also the development files (training on them would invalidate the selection). The training check works on the canonical
path: it is made absolute (a rooted source path or a `..` detour that leaves the data folder is refused) and symbolic
links and junctions are resolved with `FileSystemInfo.ResolveLinkTarget` (a safe-looking name that points at held-out
data is refused); on .NET Framework, which only compiles this file for the tests, links are not resolved. The held-out
names (the open and gold test splits, the shape probe, the challenge set and the external treebank) are spelled in
`DevSets.cs` only, and a test scans every other trainer source for them, so the development and training commands have
no code path that opens such a file; the one command that reads them is described in *Held-Out Evaluation*. The
selection protocol is in `RUN-LOG.md`: the primary criterion is the pooled harmful errors per 1,000 noun-verb decisions,
an option must stay within 0.30 accuracy points of the best, ties (paired bootstrap intervals containing zero) go to the
smaller model and then to fewer sources, and a noise floor is measured with two more seeds. The settings are chosen by
coordinate descent (no interactions), which is a stated limitation, as are the small size of the gold development set
(2,025 targets) and the fact that both development sets are labeled by language models.

The hard-shape development set has eleven files, the standard tranche (`data/eval/shapes-dev/dev.tsv`), the hard tranche
(`data/eval/shapes-dev/hard.tsv`), three single-shape tranches (`compound-head.tsv`, `headings.tsv`, `named-state.tsv`),
the two follow-up tranches `compound-head-2.tsv` and `headings-2.tsv` (more items of the shapes of `compound-head` and
`headings`, from documents that no other set uses), and the four technical tranches `deverbal-heads.tsv`,
`defined-terms.tsv`, `step-lines.tsv` and `clause-verbs.tsv` (one shape each, from documents that no other set uses),
and they are development files of their own kind. They are not added to the two-file allow-list:
`DataGuard.EnsureShapesDevelopmentFile` compares full paths against those eleven files (`ShapesDevelopmentFiles`) and
the reader requires a development-split header, so a command that reads "the two development files" cannot reach them,
the held-out list does not contain them (so `evaluate` cannot open them) and the training deny-list refuses them (folder
`eval`, and `dev.tsv` by name). `DevSets.ReadShapesDev(root, tranche, out sha)` reads one tranche, and the tranche of an
item is the file that it was read from (a comment in a file cannot set it); the corpus marker of the header
(`compound-head-2 tranche` is not `compound-head tranche`) and the longest matching sentence-id prefix
(`shapes-dev-compound-head-2-` against `shapes-dev-compound-head-`) keep a file of the second tranche of a shape from
being read as the first. The marker and the id prefix of a technical tranche (`deverbal-heads tranche`,
`shapes-dev-deverbal-heads-`, and so on) start no other marker or prefix, so no tranche needs an extra case. Both
guards, `EnsureDevelopmentFile` for the two standard files and `EnsureShapesDevelopmentFile` for these eleven,
canonicalize the requested path (symbolic links and junctions resolved) and require it to equal the canonical repository
root plus the allowed relative file, so a link at or below the data folder is refused. A possible follow-up is to verify
the manifest hash of a development file before each selection read. The shape probe, which shares the shapes, stays a
held-out file. The builder `tools/data/shapes_dev.py` never reads it: construction sees the held-out sets, the probe
included, only through `leakage.held_out_overlap_keys()`, an opaque set of hashed sentence keys and hashed probe word
5-grams built from the `sentence` column alone (no label, shape, lemma or target), and uses it only to exclude exact or
near-duplicate overlaps, never to choose, weight or frame a candidate. `build` also refuses a used document that the
committed exclusion record `data/eval/shapes-dev/excluded-sources.tsv` lists (by id or normalized URL), and a set that
misses a quota (120 targets per shape, 100 controls, lemma caps, 30% authored share) unless `--allow-short` is given.
The record is required for both profiles and read fail-closed: a missing file, a zero-byte file, a file without the
header and a malformed row are errors, and `exclusions`, `candidates` (every round, `--controls-only` included),
`decide`, `sample`, `build` and `report` refuse before they do anything else; a file that holds only the header is valid
and means that nothing is excluded. The optional work-folder `excluded-sources.tsv` only adds rows, so it may be absent
only because the committed record exists. One function (`load_exclusions`) reads and validates both tables and merges
them (by id and normalized URL, through the URL of the draft row), and every command gets its exclusions only through
it: a document listed by URL under another source id is not collected by `candidates`, its decided items are dropped,
and one id with two different URLs in the two tables is an error (exit code 1, nothing written) for every command, not
only for `build`. The committed record alone drops the decided items of a source. The hard tranche
(`shapes_dev.py --tranche hard`) is selected by a rule that is independent of the PartOfSpeech model: the numbers of an
earlier DEMA Consulting Basic tagger (HMM tagger plus cue model), produced outside this repository with a pinned DLL
(the file `hmm.tsv`, whose header records the source commit and the DLL SHA-256), the lexicon and the text. Its quota
gate is a set of floors and caps per shape instead of exact counts. The rule and its record are in
`data/eval/shapes-dev/README.md`. The three single-shape tranches (`tools/data/shapes_dev_extra.py`) follow the same
discipline: the `compound-head` tranche uses the pinned numbers of the same classifier (the SHA-256 of `hmm.tsv` and
`tokens.tsv` are constants of the tool, so edited mass cells are refused), the `headings` and `named-state` tranches use
position and lexicon only, the heading lines are extracted from the text by a deterministic filter, no held-out set is
read by the tool (the opaque hashed keys of `shapes_dev.LeakageFilter` only), a top-up round of a tranche is written
down before its labels exist, and the quota gate is a floor and a cap per stratum. The gold of a heading item is an
exact tag, which the decision rule of `shapes_dev.py` checks for the heading shapes (`EXACT_TAGS`). The two follow-up
tranches and the two follow-up training sources `compound2` and `headings2` come from one more builder,
`tools/data/followup_data.py`. Its rule and every constant of it are in the tool, among them the SHA-256 pins of its
inputs (`candidates` refuses an input whose bytes differ) and the caps and floors of the quota gates; it uses the same
frozen blind-labeling commands of `shapes_dev.py` and obeys the same discipline (no PartOfSpeech model, no held-out set
except through the opaque keys, the numbers of the contested band of `compound-head-2` from the pinned earlier DEMA
Consulting Basic tagger, a quota gate of floors and caps per group). The leakage helpers take an optional
`skip_tranches` argument, which the builder uses to skip its own two tranches, so that a rebuild never sees its own
output. The four technical tranches and the four technical training sources `deverbal`, `terms`, `steps` and `clauses`
come from one more tool, `tools/data/technical_data.py` (its frames are in `technical_frames.py`, and
`term_divergence.py` counts the runs that the convention of the capitalized defined terms changes in the other sources).
It uses the same frozen blind-labeling commands of `shapes_dev.py`. The frames select by position and lexicon only, the
contested band of the development products of the deverbal heads, step lines and clause verbs comes from the pinned
earlier DEMA Consulting Basic tagger, its inputs (the draft document list, the tokens, the classifier mass and
`data/CONVENTIONS.md`) are pinned by SHA-256 constants of the tool, the tool names no PartOfSpeech weights, decoder or
tagger and no probe file, and a build refuses below a floor unless `--allow-short` is given and never waives a cap. The
rule and its record are in `data/technical/README.md` and the trainer run log.

The training sources of `training.json` are the open corpus, MASC, the silver corpus, the imperative source
(`data/imperative/imperative.tsv`, weight 1), the compound sources `compound` and `compound2`
(`data/compound/compound.tsv` and `data/compound/compound-2.tsv`, weight 1: the compound sources are in the mix of the
embedded weights, see *Selection of the Shipped Model*), the headings sources `headings` and `headings2`
(`data/headings/headings.tsv` and `data/headings/headings-2.tsv`, weight 0, so they are committed and not read by a
default run) and the technical sources `deverbal`, `terms`, `steps` and `clauses` (`data/technical/deverbal.tsv`,
`terms.tsv`, `steps.tsv` and `clauses.tsv`, weight 1: the technical sources are in the mix of the embedded weights too).
A source can only be added to a run through the configuration: `--source NAME:WEIGHT` changes the weight of a source
that the configuration names and refuses an unknown name, and a source of weight 0 is not read
(`CorpusReader.LoadSources` skips it), so `--source imperative:0` trains the model without the imperative source and
`--source headings:1` trains with the headings source. The targeted files are ordinary training files under `data/`, so
the training guard admits them (the deny-list names no part of their path); they are disjoint from every evaluation set,
and the builders `tools/data/imperative_data.py` and `tools/data/compound_heading_data.py` reuse the opaque-key
discipline of `shapes_dev.py`: the held-out sets reach them only through `leakage.held_out_overlap_keys()`, and they
name no weights file, decoder or tagger. The rule of each source and its record are in its `README.md` under `data/`.

### Confidence Thresholds

A consumer who wants to avoid confident noun-verb mistakes needs a threshold below which it abstains. The `thresholds`
command measures that on **development data only**, with a rule that is written in the protocol section of `RUN-LOG.md`.

- **Decisions and rates.** A decision is a token whose gold label is a noun or a verb and for which both were candidates
  (the existing `Outcome.NounVerb`). It is answered at a threshold t when the confidence of the chosen tag is at least
  t, and a harmful error is an answered decision with the other one of the two tags. The curve gives, for every
  threshold of the grid, the answered decisions, the coverage, the harmful errors, the harmful errors per 1,000 answered
  and per 1,000 decisions (the 0.45 row of the last column is the figure of the freeze table of the run log: 92, 8 and
  100 harmful errors on open dev, gold v2 dev and pooled for the embedded model). The constants of the command are the
  development figures of the embedded model; the command refuses to write when its own 0.45 row differs from them
  (`RUN-LOG.md`, "Imperative training data: adoption", records how they were fixed). The reliability table groups the
  decisions by confidence.
- **Rule `nv-pooled-dev-v1`.** On the pooled development decisions the first grid threshold with at most 5.0 harmful
  errors per 1,000 answered and a coverage of at least 60% is the `strict` point, the first with at most 10.0 and at
  least 85% is the `balanced` point. If no grid threshold qualifies the point is recorded as none; neither target nor
  grid is relaxed.
- **Output.** `docs/evaluation/operating-points.json` (the artifact read by `evaluate`: rule id, model image hash,
  temperature, development file hashes, grid, points with their pooled development figures) and
  `docs/evaluation/confidence-thresholds.md` (curves of both development sets and of the pooled set, reliability table,
  rule, points with bootstrap intervals over documents). Both are written by the command and committed; the command
  refuses to write when the 0.45 row does not reproduce the frozen figures or when the embedded weights are not the
  model of `training.json`.
- **Technical operating point.** The script `beta3-tech/technical_points.py` (standard library only) turns the
  `eval-arm` result of the embedded weights (the confidence curve under `shapesTechnical.calibration`) into the
  technical operating point of the rule `nv-technical-dev-v1`: on the judged words (targets and controls) of the four
  technical development tranches pooled, the first grid threshold with at most 10 wrong answers per 1,000 answers and
  a coverage of at least 25% of the
  judged words (integer comparisons, so a point at exactly 10 per 1,000 or 25% qualifies). If no threshold has both, the
  point is none and the lowest error rate at a coverage of at least 25% is reported with its interval; the point, the
  curve (wrong answers, Wilson interval, answered noun-verb decisions and harmful errors per threshold) and the
  caveats are written to `docs/evaluation/technical-operating-points.json`, and the same table is a section of
  `confidence-thresholds.md`. The artifact names the weights file by its SHA-256 and the four tranche files by
  theirs; it is development data only, read by no other command, and the held-out evaluation applies the general
  points only. The documentation states the point as a measured fact (with its interval and coverage), not as a
  recommended gate.
- **Limitation.** A threshold chosen on development data is optimistic, and the gold v2 development set has few harmful
  errors; the held-out run reports what the thresholds do on data that played no part in choosing them.

### Held-Out Evaluation

The held-out sets (open test split, gold v2 test split, shape probe, challenge set and the external treebank, which is
fetched into a git-ignored cache) are evaluated **once**, by the `evaluate` command, for the frozen model. The order
"selection first, test once" is enforced by code:

- **The gate.** `evaluate` loads `operating-points.json` through `OperatingPointsFile.Load`, which validates it
  (`SelectedOperatingPoints.Validate`) strictly: schema version, rule id, the model image hash must equal the hash of
  the embedded weights and the `imageSha256` of `training.json`, the development files of the artifact must be exactly
  the set of development files of `data/MANIFEST.tsv` (each once, with its manifest hash; none missing, none extra), the
  grid must be the registered grid, the points must be exactly `strict` and `balanced` (each once, with the registered
  target and coverage floor), and every threshold must be on the grid. The gate then **fails closed** on the development
  data: the expectation of the run (`OperatingPointsFile.Expect`) refuses a development file that is missing or whose
  bytes do not have the hash of the manifest, and `Validate` refuses an expectation without the development derivation.
  The gate derives the pooled development curve and the accuracy on the open development split of the embedded model
  once (`DevDerivation`, development data only, no bootstrap) and requires that the points of the artifact, the number
  of development decisions and the recorded `devOpenAccuracyPercent` (the baseline of the accuracy stop condition) equal
  what the data gives; nothing in the artifact that the evaluation uses is trusted. The held-out resolver and every
  held-out reader take the validated object as a required parameter, so no held-out file can be opened without it.
  `evaluate` has no weights, data path or threshold option.
- **Verification before parsing.** `HeldOutReader` compares the SHA-256 of each repository file with `data/MANIFEST.tsv`
  and checks its header (the open, gold and challenge files announce their split or set; the probe has its column row);
  the treebank source file is compared with its pin in `tools/data/pins`, and the mapped table is read from the cache
  that the fetch script of the data tools writes and compared with its pinned SHA-256 (`DataGuard.UdMappedSha256`, the
  hash that the committed `test-results.json` records for the mapped table), so a stale or edited cache is refused. A
  mismatch is a data error (exit code 2) before any line is parsed.
- **Run once.** `evaluate` refuses to start when `docs/evaluation/test-results.json` or its lock file
  `docs/evaluation/test-results.json.running` exists. There is no `--force`: a repeat needs that committed file to be
  deleted, a deliberate change that must be recorded in the run log (the run log, "Context-feature
  experiment", has the procedure). Immediately before
  the first held-out
  token is scored, `evaluate` creates the lock file with `FileMode.CreateNew` (`DataGuard.AcquireRunLock`), so of two
  concurrent runs exactly one proceeds. The results file is written last, exclusively, and only then is the lock file
  removed. A run that is aborted after scoring began leaves the lock file behind on purpose; a stale lock blocks every
  later run until it is deleted by hand, and the deletion and its reason must be recorded in the run log.
- **Disclosure notice.** Both generated Markdown reports (`confidence-thresholds.md` and `test-results.md`) carry,
  directly after their introduction, the one-paragraph disclosure that `EvaluationReport.ReadDisclosure` reads from the
  committed file `docs/evaluation/disclosure.md` (the line breaks of the file collapse to single spaces; a missing or
  blank file means no notice, and `RenderDev` and `RenderResults` take the text as an optional `disclosure` argument, so
  the renderer itself holds no claim about any model). For the embedded model the text is the disclosure about the sets
  that its held-out evaluation used, so that the record is not read as a first look at unseen data, with a link to the
  run log and the evaluation overview. The text describes one model and one evaluation: it must be revised or removed
  (the file deleted or emptied) before the evaluation of a different model is rendered, so that no record inherits a
  stale claim. The notice is in the Markdown only; the JSON artifacts, and so the pinned selection hash, do not carry
  it. The held-out report needs the judged tokens, so it cannot be re-rendered without reading held-out files; the
  committed `test-results.md` therefore holds the notice at the position of the generator (a unit test pins it against
  the committed file), and `confidence-thresholds.md` is re-rendered from the development sets by `thresholds`.
- **Pre-flight.** `evaluate --preflight` performs the gate and the verification, parses every input and prints only
  counts (sentences, tokens, documents, rows) next to the documented ones; it prints no tag, prediction or metric and
  writes nothing. If a count differs, both modes stop with exit code 2 (a stop condition of the protocol).
- **Per-token dump.** `--dump-dir DIR` receives one TSV per set with the gold label, the chosen tag, the confidence
  and the
  17 probabilities of every token (for the comparison with other taggers outside the repository). The folder must lie
  outside the repository, links resolved, because the treebank words are third-party text.
- **Scoring.** The embedded model is created with all 16 alternatives (the candidates of a token decide what a decision
  is) and every set is judged with `Metrics.Judge`, exactly as on development data. Gold v2 reports its `to` and `not`
  targets separately and a subset whose labelers agreed fully; the probe is reported per shape; the challenge set per
  sentence and never merged into a headline number. The treebank is judged once and reported in two views: the tags
  after the convention mapping of `data/CONVENTIONS.md` (primary) and the raw tags. The throughput of the default tagger
  is measured separately (one warm-up pass, then the median of three passes over the open test sentences).
- **Statistics.** Each set and view gets accuracy, ambiguous-token accuracy, noun-verb confusion, harmful errors,
  calibration error, log-likelihood and the precision and recall of every tag that has a gold token or was chosen, with
  95% percentile intervals over documents (rows or sentences where a set has none) for each of them except the confusion
  counts, and each operating point gets its coverage, its harmful rate per 1,000 answered with an interval and the
  paired difference of the harmful errors per 1,000 decisions against 0.45 on the same decisions. All statistics are
  evaluated on the same bootstrap draws, so the number of statistics does not change any interval. A precision or recall
  that is undefined (a tag never chosen, or without a gold token) is 0, in the figure and in every resample. The
  Markdown report and `test-results.json` are written from the same summary (`SetRecord`), so the JSON holds every
  figure of the report for every set, including the tag tables and the six cells of the noun-verb confusion.
- **Stop conditions.** The protocol lists the conditions that declare a model or data defect (count mismatch, gold
  outside the candidates for more than 1% of a set, open test accuracy more than 2.0 points below development with an
  interval that excludes it, a point whose harmful rate on the open test split is more than twice its development rate,
  more than 5% harmful errors on the probe, calibration error above 3% on the open test split). `evaluate` evaluates
  them and the report names every one that fired; the exit code is then 1 and the response is to stop and report, not to
  tune.
- **Reports.** `docs/evaluation/test-results.md` and `.json` are generated, deterministic and committed as produced; the
  treebank appears only as aggregate figures and tag-level confusion. `docs/evaluation/README.md` is written by hand: it
  explains how to read the two reports, the mapping of the evaluation sets to the library conventions, the limits of the
  measurement and the commands that reproduce it, and states no figure that is not in a generated file or in its
  "Earlier Model" table (a test compares the few it states; the figures of that table are copied from the trainer
  `RUN-LOG.md`, which is their record). The figures that the package documentation and the user guide
  quote are verified against the committed JSON by the system tests, not by this unit. The root `README.md` repeats the
  held-out results and the threshold figures of the generated reports in two tables, checked by a system test, and links
  to the evaluation record.

### Selection of the Shipped Model

The committed `training.json` (`RUN-LOG.md` has every run and the analysis):

| Setting | Value | Decided by |
| --- | --- | --- |
| Sources | open x2, MASC, silver (probability at least 80%) | +0.57 points over open alone |
| Imperative source | `imperative` at weight 1 (900 sentences) | the imperative-data experiment (`RUN-LOG.md`) |
| Compound sources | `compound` (742), `compound2` (1,100) at weight 1 | the follow-up re-test (`RUN-LOG.md`) |
| Headings sources | `headings` (374), `headings2` (247) at weight 0 | committed data, not in the mix |
| Technical sources | `deverbal` 637, `terms` 373, `steps` 531, `clauses` 310 at weight 1 | technical-mix experiment |
| `disputed` tokens | trained, not masked | accuracy +0.2 points, harmful errors tied |
| Restriction, history | mode B (`History`), predicted history | fully restricted training (C) failed the floor |
| Epochs | 6 | tied with 10 epochs, fewest within 0.05 points of the best |
| Hash bits | 19 | 18 was borderline, 19 is tied with 22 |
| Pruning | minimum count 1, magnitude threshold 8 units | largest tied threshold; the next is not tied |
| Quantization | `quantScale` 8 (scale 1/8) | tied with the unpruned scale 16; scale 4 is not tied |
| Temperature | 9.514 | minimum log-likelihood on open development data |
| Feature groups | `clauseCues` | the context-feature experiment (`RUN-LOG.md`): fixed rule, five seeds |

The settings above the last row are selected on the base feature set and are not selected
again for the clause cues: the experiment compares the groups at those settings, and only the temperature is refit.
The result is a file of 129,882 rows and 324,906 weights, 1,234,530 bytes uncompressed and 553,641 bytes compressed;
training takes about 5 to 14 seconds on one thread (6,751,308 steps), and the check about 15 seconds. Development
results through the real decoder: open development 96.69% accuracy (96.07% on lexicon-ambiguous tokens), gold
development 95.24% (without the `to` and `not` targets, which follow another convention and are reported
separately), harmful errors 19.8 per 1,000 noun-verb decisions pooled, calibration error 0.22% (open) and 2.17% (gold).
These are development figures; they say nothing about held-out data.

### Glossary Decision

The glossary mode (`TokenConstraint.Prefer`) applies a score boost; the model does not learn how far to trust a
glossary. The reason is an experiment on development data with thresholds fixed in `RUN-LOG.md` (E8): a model M1 with
trained "glossary says X" features (trained with simulated hints on 30% of the lexicon-ambiguous tokens, 10% of them
wrong) against the shipped model M0 with a score boost on type-level simulated glossaries. M1 loses more accuracy
without a glossary than the rule allows and does not beat the boost on covered tokens or on the neighbors of covered
tokens. (The eligibility of a training token for a hint uses the allowed tags of the token as written, the same mask as
the runtime decoder, so a capitalized token also allows PROPN and X.) **Decision: boost only.** The library's extractor
and decoder are not extended by it. The measured boost curve is the basis of the calibration of the boosts: up to about
two temperatures (a log-odds shift of 2) give most of the benefit of right entries and cost at most 0.5 points on wrong
entries at 10% wrong; larger boosts cost more on wrong entries, and eight or more behave like a hard constraint. This
curve does not fix the default: the strength that the library ships as `GlossaryOptions.DefaultSoftStrength` is fixed by
the evaluation of the real glossary (see *Glossary Evaluation* and section E9 of `RUN-LOG.md`) with the rule
`ChooseSoftStrength`; the cost of that choice on wrong entries is also recorded there. The experiment code
(`glossary-probe`, `glossary-experiment`, `GlossaryFeatures`, and the optional `glossary` parameter of the trainer,
which is `null` for the shipped model and does not change its pinned hash) stays in the tool so that the decision can be
reproduced. The experiment's own decoder takes the feature groups of the configuration (it configures its workspace and
advances the clause state exactly as the trainer's predictor does) and sizes its bucket buffer for the group capacity
plus the two glossary buckets; it does not support the right preview group and refuses a configuration with it before
anything is trained. The probe and the evaluation tag through the real `Tagger`, which handles every group.

### Glossary Evaluation

The glossary that the library ships (see *Glossary Design*) is measured with the command `glossary-eval`. The evaluation
tags the development data through the real `Tagger` with real `Glossary` objects, so
what is measured is what a caller gets. It reads only the two development sets, through `DevSets` and `DataGuard`, and
has no path parameter at all (a test checks that the sources contain no file API and no data file name), so it cannot
open a held-out set. Its protocol, the simulated glossaries and the two decision rules are in `RUN-LOG.md`,
and the results and decisions are in section E9 of the same file; this design does
not repeat any measured figure.

- **Simulated glossaries**, all reproducible from a seed (`DeterministicRandom`, types sorted before they are shuffled):
  noun compounds taken from runs of gold tags in the open development set (with an at-risk subset whose first word the
  lexicon also lists as a verb), single technical words (the phase 3 eligibility), lemmas of the gold development
  targets for inflection, all-capital acronyms against their lower-case homographs for letter case, the target forms of
  the gold development set for the head effect, and two-word phrasal verbs for the rule for the second word. A share of
  the entries is made wrong by replacing the head tag with another allowed class. A term that cannot be an entry (no
  letter or digit, or split by the tokenizer) is skipped.
- **Systems** compared on identical tokens: no glossary, hard mode and soft mode at each strength of a grid; the
  default soft strength of the library must be a member of the grid (a test checks it).
- **Metrics**: accuracy over all tokens and over categories (every scored token is in exactly one: head right, head
  wrong, non-head, neighbor, uncovered), harmful errors as in the model selection but with the baseline's decision count
  as denominator, and confident noun-verb swaps counted even when a hard constraint leaves one candidate (so the cost of
  a wrong hard entry is visible), each with a paired bootstrap by document. A parity check proves that the real glossary
  path gives the tags of the hand-built constraint path of the phase 3 probe, and an invariant check proves that the
  tokens before the first match of a sentence are unchanged.
- **Decision rules**, implemented as functions of the result tables (`ChooseSoftStrength`, `ChooseNonHeadRule`) and
  tested on synthetic tables: `ChooseSoftStrength` is the rule that fixes the default soft strength of the library (the
  largest strength of the grid whose paired accuracy interval in the scenario AB at full coverage with 30% wrong entries
  does not lie below zero and whose confident swaps do not rise); a test applies it to the recorded cells and requires
  the shipped default. A second rule (`ChooseFirstRunSoftStrength`, the strength chosen among the admissible strengths
  of one fixed scenario) does not decide the default; the report prints its choice next to the decision, so that both
  readings of the same result tables stay visible. The particle rule for the second word of a two-word verb term with
  the head first is adopted because its bar was met; the shipped scope of that rule is the measured shape (two-token
  verb terms, head first), and other shapes were not measured.

### Shapes Development Evaluation

The held-out error analysis found the noun-verb errors concentrated in four word-in-context shapes (the head of a noun
compound, a noun that starts a sentence, the verb that starts an instruction, a noun in a measurement); the development
set adds a fifth, the base verb after a modal. The set holds items for exactly those shapes, each with one judged word
that the lexicon lists as both noun and verb, plus controls (the same spelling in the other class), so that a change to
the decoder or the features can be selected on the shapes without touching a held-out figure. The command `eval-shapes`
scores a weights file on it:

- **Parser** (`ShapesDevSets.Parse`): one grammar for the tokens, tags and status cells (`CorpusReader.Parse`), plus the
  comments `shape` (one of the five ids), `role` (`target` or `control`), `target` (token index), `lemma` and `origin`
  (`real` or `authored`; authored sentences belong to the pseudo-document `shapes-dev-authored` and only they do). The
  judged word must be tagged NOUN, PROPN or VERB, must be in the class its role asks for (the class of the shape for a
  target, the other class for a control) and must not be `disputed`; any other state is an `InvalidDataException` that
  names the sentence.
- **Scoring** (`ShapesDevEvaluator`): the same path as the other development sets (`Tagger.Load`, all 16 alternatives,
  `Metrics.Judge` with the classes Noun and Verb), so a noun-verb decision and a harmful error mean what they mean
  elsewhere. Per shape: target-token accuracy, noun-verb decisions, harmful errors and harmful errors per 1,000
  decisions (targets only), and the accuracy of the controls of the shape; plus a pooled row. A shape without items has
  zero counts and prints dashes.
- **Report** (`ShapesDevReport`): Markdown with a Wilson 95% interval of the target accuracy, the SHA-256 of the
  development file and of the weights file; no time stamp or machine name, so the same model and file give the same
  bytes. The command appends no run-log row; a baseline is pasted into `RUN-LOG.md` by hand.
- **Tranches** (`ShapesDevEvaluator.SummarizeTranches`, `ShapesDevReport.RenderTranches`): every item is judged once;
  the results are summed for the items of the standard tranche, of the hard tranche and of both. `eval-shapes` (default
  `--tranche both`) prints the standard section exactly as `Render` writes it for the standard tranche, then the hard
  section (heading `..., hard tranche`) and the combined section; a hard file that is not present is noted in one line
  and not scored, `--tranche standard` prints the standard section alone and `--tranche hard` needs the file. A shape
  without items in a tranche (n-measure has none in the hard tranche) prints dashes, never a score.
- **Single-shape tranches** (`ShapesDevTrancheEvaluator`, `ShapesDevReport.RenderTranche`):
  `eval-shapes --tranche compound-head|headings|named-state|compound-head-2|headings-2|deverbal-heads|defined-terms|step-lines|clause-verbs`
  prints one section for that tranche, `--tranche new` the three of the first generation, `--tranche followup` the two
  follow-up tranches, `--tranche technical` the four technical tranches and `--tranche all-single` all nine, in the
  order of the generations (a missing file of a group is noted in one line and not scored; an explicit request for a
  missing file is an error with exit code 2); `new` and `followup` never include the technical tranches, so their output
  is independent of the technical files. A section has one table with the target items, the target accuracy and its
  Wilson interval, the noun-verb decisions, the harmful errors (the definition of the other sections), the harmful
  errors per 1,000 decisions, the target items wrong at a confidence of at least 0.95, and the control items and
  accuracy; the headings section adds a row per kind (noun targets, imperative targets, PROPN controls), scored by the
  exact tag, where a common noun that is answered PROPN is wrong but not harmful, and a PROPN control is never a
  noun-verb decision. The sections of the technical tranches add a row per kind in the same way; the deverbal-head shape
  is scored by class, the other three by the exact tag, so a capitalized adjective answered NOUN or PROPN, an imperative
  answered PROPN, and an adjective or noun control answered VERB are wrong and never harmful. A selection that includes
  a technical tranche ends with the counts table (`ShapesDevReport.RenderCounts`): per tranche and kind the target items
  and accuracy, the noun-verb decisions, the harmful errors at a confidence of at least 0.45, the target items wrong at
  a confidence of at least 0.90 and 0.95, and the control items with the controls wrong at 0.90 and 0.95.
  `--calibration` appends the calibration section (below).
- **Tokens**: the file stores tokens made by the library `Tokenizer`; the command `shapes-tokenize` runs it over a text
  file for `tools/data/shapes_dev.py`, which builds the set from sentences that two blind model taggers labeled.

### Calibration of the Single-Shape Tranches

`ShapesDevCalibration` measures what the confidence of the shipped decoder is worth on the single-shape tranches, as a
function of the outcomes of the judged words (every target and every control, each under the scoring of its tranche; an
answer is wrong when it is not the gold label, whatever the kind of error). For the thresholds 0.90 and 0.95 it counts
the answers with a confidence of at least the threshold and the wrong answers among them, and gives the errors per 1,000
answers with the 95% Wilson score interval of that share (the formula of `ShapesDevReport.Interval`, as numbers). The
reliability table has the bins below 0.5, 0.5 to 0.6, 0.6 to 0.7, 0.7 to 0.8, 0.8 to 0.9, 0.9 to 0.95 and 0.95 to 1.0
(the lower edge belongs to its bin, 1.0 to the last), and for each bin the count, the mean confidence, the correct share
and the harmful errors (`ReliabilityRow`). The scopes are all judged words of the selected tranches pooled and each
tranche alone. `eval-shapes --calibration` prints the section after the tranche sections (it is refused for `standard`,
`hard` and `both`), and `eval-arm` writes the scopes of the four technical tranches pooled, of all nine single-shape
tranches pooled and of each technical tranche under `shapesTechnical.calibration`. The measurement chooses, changes and
proposes no threshold: it reports what the model does at the thresholds that other documents define.

`MeasureCurve` extends the measurement to the grid of the operating points (`ConfidenceCurve.Grid`: 0.45 to 0.95 in
steps of 0.05, then 0.96 to 0.99, 15 thresholds). A `CalibrationCurveRow` has the answers at or above the threshold,
their share of the judged words, the wrong answers, the errors per 1,000 answers with the Wilson interval, the noun-verb
decisions among the answers, the harmful errors and the harmful errors per 1,000 answered decisions, counted with the
same comparison (`Confidence >= threshold`) as `EvalTally`. Only `eval-arm` uses it: it appends `curve` to the pooled
technical scope and `nounVerbPooled` (the target items of the deverbal-heads, step-lines and clause-verbs tranches,
with `judged`, `decisions` and `curve`) after `tranches`. Both are additional members; the thresholds, bins and every
other member are written as before, and the rendered report of `eval-shapes` does not change.

### Context-Feature Experiment

The context feature groups (position cues F1, clause cues F2, right preview F3, inflection F4, title-case line F5; their
definitions are in `feature-extractor.md` and in the protocol section of `RUN-LOG.md`) are switches of the shared
`FeatureExtractor`. The trainer is the side that trains them and measures them; the protocol (arms, seeds, metrics,
guards and the selection rule) is recorded in `RUN-LOG.md`, and the harness that runs it is
`tools/DemaConsulting.PartOfSpeech.Trainer/context-features/` (`arms.json`, `run_arms.ps1`, `analyze_arms.py`; frozen by
the hashes in the run log, resumable: a run is complete when its JSON exists).

- **Arms and rule.** Ten arms of five seeds each (the base feature set, each group alone, all four groups, and all four
  minus one), every arm with the settings of `training.json` and only the groups and the seed different. The primary
  measure is the mean over the seeds of the pooled harmful noun-verb errors per 1,000 decisions on the hard tranche of
  the shapes development set; guards on the standard tranche, the open and the treebank development sets, the size of
  the file and the throughput must hold. Among the arms that pass the guards, the arm with the fewest groups within
  10% of the best primary measure is the candidate, and it is adopted only if the Welch 95% interval of its primary
  measure minus that of the base arm lies entirely below zero; there is no fallback to another arm. The word-cluster
  group of the plan was not built (it needs a new resource and format).
- **Outcome.** The rule selects the clause cues. The all-groups arm has the lowest primary measure but is not the
  candidate, because the clause cues are within the window and have fewer groups. `training.json` therefore selects
  `clauseCues`, the temperature is refit, the two thresholds are selected on development data, and the model is
  evaluated once on held-out data (see *Held-Out Evaluation*). The groups that are not
  selected remain switches of the shared extractor, the trainer, the loader and the decoder, off in `training.json`;
  the run log states the caveats of the evidence (development data only, one set that the groups were designed
  against, nine candidate arms, seeds that measure training noise only, and a shipped seed that is worse than the
  base feature set (the BASE arm) on two development measures).
- **Training with groups** (`PerceptronTrainer.Train`): the workspace is configured with the groups and the lexicon
  (`DecoderWorkspace.Configure`) before a sentence is prepared, the buckets of a token are the base ones, the static
  buckets of the groups and the history buckets (`BucketCapacity` elements), and `FeatureExtractor.Advance` is called
  after every decision with the tag that becomes the history of the next token, exactly as the decoder does. The minimum
  count and the pruning treat the static group features like the base ones; the history features of the groups are never
  dropped. `QuantizedPredictor` takes the groups and decodes like `TagDecoder`, including the first and the second pass
  of the right preview group, and the tests prove the equality for every group.
- **Right preview** (`PerceptronTrainer`, `Jackknife`): every sentence is trained in two passes on one weight table, the
  first without the preview features, the second with the preview tags of the sentence (the pass-2 history is its own),
  so the table serves the first pass of the decoder as well and the file keeps the size of an arm without the group. The
  preview tags are the **jackknife** tags: the distinct sentences are split into `PreviewFolds` folds from groups of
  documents (`source_id`, or the sentence id when there is none). Two documents are in one group when they share a
  sentence key, the lower-case letters and numbers of the text (the Unicode categories L and N) that the leakage check
  of the data compares. The trainer computes it exactly as the Python normalizer of that check does, by code point, and
  a fixture of shared cases pins this. The parity targets the Unicode version of the Python normalizer that CI pins
  (Unicode 16.0, Python 3.14, named in the doc comments of
  `tools/DemaConsulting.PartOfSpeech.Trainer/Training/Jackknife.cs`) for the code points that it assigns; the mechanisms
  for a code point on which the runtime's tables differ from Python's are an explicit lower-case list (the letters that
  Unicode 16.0 added, which the runtimes lack) and an explicit category override (today only U+1171E), both derived from
  an exhaustive comparison of every code point. Two documents share a group directly or through other documents
  (union-find over the documents; a sentence without a letter or number joins nothing). The fold of a group is the
  FNV-1a hash of its smallest document id (ordinal order) modulo the number of folds. A document is never split, an
  exact duplicate sentence under two document ids never lands in two folds (no held-out sentence key occurs in the
  training set of its fold model), and the same sentences share a fold in every run and for every seed; a document that
  shares no key with another one has the fold of its own id. For each fold a model is trained on the other folds without
  the right preview group (the other groups, the settings and the seed of the run) and tags its fold with
  `QuantizedPredictor`, the quantized weights and the lexicon restriction, which is the first pass of the decoder. The
  first pass at run time uses the final model and the training tags come from the fold models; that mismatch is
  accepted. The tags are not cached: the fold models depend on the other groups of the arm and on the seed, so no two
  runs of the experiment share them, and a run that fails is repeated from the start.
- **`eval-arm`** (`ArmEvaluation`, `ArmEvaluationData`): scores one weights file through the real decoder (all 16
  alternatives, `Metrics.Judge`) on the standard and the hard tranche of the shapes development set (per shape and
  pooled; `items` lists `d`, `c` and `h` for every target item, which sum to the pooled decisions, correct and harmful
  counts), on the compound-head, headings and named-state tranches (the block `shapesNew`: per tranche the row of its
  shape with the target items that are wrong at a confidence of at least 0.95 as `confidentWrong`, and for the headings
  the rows of the kinds `noun`, `imperative` and `proper`; `pooledPrimary` pools the compound-head and the headings rows
  into the harmful errors per 1,000 noun-verb decisions over both and the total of their confident wrong answers; the
  three file hashes are members of `inputs`), on the follow-up tranches (the block `shapesFollowup`, after `shapesNew`,
  with the rows of `compoundHead`, `compoundHead2`, `headings` and `headings2` as above; `pooledPrimary` is the primary
  figure of the follow-up measure, the harmful errors per 1,000 noun-verb decisions over the target items of the
  enlarged compound dev and of all heading dev items, with the counts it is derived from and the target items wrong at a
  confidence of at least 0.95 summed over the four tranches as `confidentWrongTotal`; `imperativeHeadings` pools the
  `imperative` kind of both headings tranches; `compoundControls` pools the controls of both compound-head tranches; the
  two file hashes are appended to `inputs`; `shapesNew` and the other members of the object do not depend on them), on
  the four technical tranches (the block `shapesTechnical`, after `shapesFollowup`: the rows of `deverbalHeads`,
  `definedTerms`, `stepLines` and `clauseVerbs` as above with the target items wrong at 0.90 as `wrong90` and the
  controls wrong at 0.90 and 0.95 as `controlWrong90` and `controlConfidentWrong`; `pooledTechnical`, the target items,
  noun-verb decisions and harmful errors of the deverbal-heads, step-lines and clause-verbs tranches with the harmful
  errors per 1,000 decisions that follow from them and the wrong answers at 0.95 and 0.90 summed; `termError`, the
  exact-tag errors of the defined-term targets and their rate per 1,000 target items; `calibration`, the scopes of
  *Calibration of the Single-Shape Tranches*; the four file hashes of the technical tranches are members of `inputs`;
  the schema is 1), on the open and the gold v2 development splits and on the mapped development part of the external
  treebank (the file `ud_dev.tsv` of the local, git-ignored treebank cache below `tools/data/cache`, whose SHA-256 is
  pinned in `DataGuard`; a missing or changed cache is an error with the fetch recipe, and judging uses the mapped tags
  like the held-out view of the treebank), reads the size of the file and the groups from the header, and measures the
  throughput. **Throughput**: tokens per second of the default tagger (a tagger loaded from the same file with default
  options) on the calling thread only, over the tokens of the open development split followed by those of the
  development part of the treebank, one `Tag(tokens)` call per sentence, after one warm-up pass that is not counted, as
  the median of five timed passes over all sentences; it excludes tokenization, loading and the judged pass. The result
  is one JSON object (schema 1, hand-written and deterministic except for the throughput) whose members are listed in
  the interface contract at the top of `run_arms.ps1`; the command records the commit and a dirty flag from git. The
  command has no data option; `--weights` and `--json` must lie outside `data/` and `tools/data/`
  (`DataGuard.EnsureArmFile`), so no held-out file can be read as weights or overwritten by a result, and a test pins
  that every held-out file is refused by the guards that the command uses and that its sources do not mention the
  held-out readers.

### Imperative-Data Experiment

The training source `imperative` (`data/imperative/imperative.tsv`) has weight 1 in `training.json` and is part of the
shipped model; `--source imperative:0` trains without it, so the same trainer trains with and without it. The protocol
(arms F2, F2+IMP and ALL+IMP, the reference arm ALL, five seeds, the primary measure on the hard tranche, the guards
against the F2 mean with a size limit of 1.5 x F2, the selection rule without a fallback, and the acceptance tests) is
recorded in `RUN-LOG.md`. The harness is the frozen driver of the context-feature experiment, with two runners in
`tools/DemaConsulting.PartOfSpeech.Trainer/imperative-data/` (`runner-base.cmd`, and `runner-imp.cmd`, which appends the
source option to the `train` command) and the analysis script `analyze_imperative.py`, which takes only the Welch
interval from the frozen `analyze_arms.py` and is frozen by the hashes in the run log. The experiment reads development
files only, like `eval-arm`.

### Error Handling

Invalid configuration (an unknown member, an out-of-range value, no source, a source with weight above 16, a corpus line
with an unknown tag) throws `InvalidDataException` with the setting or the file and line, and the command line turns it
into exit code 2 with the message. A held-out or development file given as a training source, and an evaluation input
that is not a development file, throw `InvalidOperationException` before any file is opened (so does a training source
that lies outside the `data` folder after resolution, and a link cycle). A gold development row with a negative,
non-numeric or out-of-sentence target index throws `InvalidDataException`. A shapes development item whose judged word
is missing, outside its sentence, disputed, not a noun or verb or in the wrong class for its shape and role, a header
without `dev split`, and a missing file throw as well (`InvalidDataException`, `FileNotFoundException`), and a path
other than the two shapes development files given to its guard throws `InvalidOperationException`. `eval-arm` refuses a
weights or result file inside `data/` or `tools/data/` (`InvalidOperationException`), a missing, changed or
non-development treebank table and a weights file that is not valid (`InvalidDataException`), all exit code 2. A
held-out gate failure (no selection artifact, an artifact for another model, rule or development file, a held-out file
that differs from its recorded hash or announces another set, a missing or unpinned treebank cache or a mapped table
that differs from its pin, a malformed probe or treebank row, a missing development file or one that differs from the
manifest hash, an artifact whose points or recorded development accuracy differ from the development derivation, a count
that differs from the documented one) throws `InvalidDataException`; an existing results file, an existing run lock file
and a dump folder inside the repository throw `InvalidOperationException`; all of these are exit code 2 and none of them
opens or evaluates a held-out file further. A weights file that is not valid for this build (damaged, or built for
another feature set) makes the check report `Invalid`. A stale or missing committed file is reported with exit code 1
and the command that regenerates it. An integer sum of the averaging that exceeds its range (`checked` arithmetic,
practically unreachable: the product of epochs, repeats, tokens and scale would have to exceed 2^63) throws
`InvalidOperationException` with that formula in the message. Nothing is caught inside the engine; `Program.cs` is the
only place that maps exceptions to exit codes.

### Dependencies

- **FeatureExtractor**, **DecoderWorkspace** and **Lexicon** (the same extraction, the same feature groups and the same
  `AllowedTags` rules as at run time), **PerceptronModel** (`Load`, `FeatureGroups`, `ToUncompressedImage`),
  **PerceptronModelWriter** (with the group mask), **BinaryFormat**
  (header patching for the temperature), **Upos**; **Tagger**, **TagDecoder** and **TokenConstraint** for the evaluation
  and the glossary experiment through the real decoder; **Glossary** (with its builder, entry, options and match types)
  for the glossary evaluation through the real tagger. All of these are internal and reached through
  `InternalsVisibleTo` (the assembly name `DemaConsulting.PartOfSpeech.Trainer` is reserved there).
- The base class library and, for `training.json`, `operating-points.json` and `test-results.json`, System.Text.Json
  (net10.0 only; the engine does not use it).
- The committed corpora `data/open/train.tsv`, `data/masc/masc.tsv`, `data/silver/silver.tsv`,
  `data/imperative/imperative.tsv`, `data/compound/compound.tsv` and `data/compound/compound-2.tsv` and the four
  technical sources `data/technical/deverbal.tsv`, `terms.tsv`, `steps.tsv` and `clauses.tsv` (all ten with a
  positive weight), `data/headings/headings.tsv` and `data/headings/headings-2.tsv` (weight 0), and the two
  development files plus the hard-shape development files `data/eval/shapes-dev/dev.tsv` (standard tranche),
  `data/eval/shapes-dev/hard.tsv` (hard tranche) and `compound-head.tsv`, `headings.tsv`, `named-state.tsv`,
  `compound-head-2.tsv`, `headings-2.tsv`, `deverbal-heads.tsv`, `defined-terms.tsv`, `step-lines.tsv` and
  `clause-verbs.tsv` of the same
  folder (for `eval-shapes` and `eval-arm`); for
  `evaluate` the held-out files of `data/`, `data/MANIFEST.tsv`, and the pinned local cache of the
  external treebank that the data tools fetch (the tool itself uses no network); `eval-arm` reads the mapped development
  table of the same cache.

### Callers

The developer (the commands above), `build.ps1` and the CI build (`train --check`), and the test project, which compiles
the engine files and calls them directly. Nothing in the library calls this unit. `build.ps1` and CI never run
`thresholds` or `evaluate`, so CI never reads a held-out file through the evaluation code.
