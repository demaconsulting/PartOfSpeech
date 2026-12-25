# Confidence Calibration and Alternatives

Every tagged token carries a confidence and a ranked list of alternatives. This section shows how they are computed
from the scores, how the temperature that makes them meaningful is chosen, what the margin adds, and how the operating
thresholds are selected and should be read.

## From Scores to Probabilities

The scores of the perceptron rank the tags but have no meaning as numbers. To turn them into probabilities the decoder
applies a softmax with a temperature $\tau$ to the real scores $s(y)$ of the candidate tags $C$:

$$p(y) = \frac{\exp(s(y)/\tau)}{\sum_{c \in C} \exp(s(c)/\tau)}$$

The real score is the integer sum of the weights multiplied by the scale of the file, plus any adjustment from a soft
constraint. The softmax is computed relative to the best score $s_{\max}$: every exponent is $(s(c) - s_{\max})/\tau$,
which leaves the probabilities unchanged, so the best candidate always contributes the term 1 and the computation cannot
overflow. The confidence of a token is the probability of the chosen tag, and the alternatives are the other candidates
in descending order of probability.

Two properties follow directly from the formula:

- The sum is over the candidates only, that is, over the tags that the lexicon, the shape rules and the constraints
  allow. A token with one candidate has confidence 1 and no alternatives, and a word that the lexicon does not know
  spreads its probability over up to 17 tags.
- The temperature never changes which tag is best, because it divides all scores by the same number. It only changes how
  fast the probability grows with the gap between scores.

A worked example with the temperature of the current embedded model, about 9.5, makes this concrete. Suppose that two
candidates, NOUN and VERB, have the real scores 14 and 11. The terms are 1 for NOUN and exp(−3/9.5), about 0.73, for
VERB, so the confidence of NOUN is 1/1.73, about 58%, and VERB has 42% as the alternative. For two candidates whose
scores differ by the gap $\Delta$ the formula reduces to

$$p_{\text{best}} = \frac{1}{1 + \exp(-\Delta/\tau)}$$

so a confidence of 90% between two candidates needs the gap $\Delta = \tau\,\ln\,9$, about 21 score units, which is 167
integer units at the scale of 1/8. With a temperature of 1 the same gap of 3 would give 95%. The temperature is
therefore the exchange rate between the units of the perceptron and the probabilities of the output, and the value that
is stored in the weights file is what makes the confidences comparable to the observed accuracy.

The figure below draws the two-candidate formula for the temperature of the embedded model and for a temperature of 1.
Look at how far apart the curves are: the same gap that makes the model nearly certain at a temperature of 1 is only a
mild preference at the stored temperature, and the two marked points are the worked example and the 90% gap from the
text.

![How the temperature turns a score gap into a confidence.](figures/softmax-temperature.vl.json){alt="Confidence of the
best of two candidates against the score gap: with the temperature stored in the weights file (solid line) the
confidence rises slowly over the whole range of gaps, while with a temperature of 1 (dashed line) it is close to
certainty after a few score units; dots mark the worked example and the gap that gives 90% at the stored temperature."}

## Choosing the Temperature

The perceptron is trained to get the best tag right, not to give calibrated probabilities, and its scores come in
whatever scale the training produced. The library calibrates after the training with temperature scaling, a method with
one parameter that is known to work well for classifiers (see the third reference of this document). The trainer uses
the real decoder to score the open development split at each candidate temperature and chooses the temperature that
minimizes the mean negative log-likelihood of the gold tags:

$$\text{NLL}(\tau) = -\frac{1}{N} \sum_{i=1}^{N} \ln\,\max(p_{\tau}(g_i),\ 10^{-6})$$

where $N$ is the number of tokens of the split, $g_i$ is the gold tag of the token $i$ and $p_{\tau}(g_i)$ is the
probability that the decoder gives it among its candidates at the temperature $\tau$. A gold tag that is not a candidate
has the probability 0, which the floor of $10^{-6}$ keeps finite. A coarse grid $\tau = 0.125 \cdot 2^{j/4}$ for
$j = 0, 1, \ldots, 28$, that is from 0.125 to 16 in steps of a quarter octave, finds the basin, and a fine grid in steps
of a thirty-second of an octave refines it. The result is rounded to three decimals and written to the header of the
weights file.

Minimizing the log-likelihood rewards probabilities that match the observed frequencies, and it punishes confident
mistakes heavily. The trainer also reports the expected calibration error, which groups the tokens into 15 equal-width
bins of confidence and compares the average confidence of each bin with its accuracy:

$$\text{ECE} = \sum_{b=1}^{15} \frac{n_b}{N}\,\left|\text{acc}_b - \text{conf}_b\right|$$

where the bin $b$ holds the $n_b$ tokens whose confidence is at least $(b - 1)/15$ and below $b/15$ (a confidence of 1
falls in the last bin), $\text{acc}_b$ is the share of them whose chosen tag is right and $\text{conf}_b$ is their
mean confidence. The trainer reports it in percent. The error is a diagnostic and not the quantity that is minimized.

The evaluation record also reports a reliability table for the pooled development noun-verb decisions, in eight groups
of confidence that are not the 15 bins of the formula. The figure below draws that table. A point on the diagonal is a
group whose share of correct decisions equals its mean confidence; the size of a point shows how many decisions the
group holds. These are development decisions, so the figure shows the calibration on data like those the settings were
chosen on, not an independent check.

![Reliability of the pooled development noun-verb decisions.](figures/reliability.vl.json){alt="The share of correct
decisions against the mean confidence of eight confidence groups of the pooled development noun-verb decisions lies
close to the diagonal of perfect calibration, and the point sizes show that most decisions fall in the most confident
group."}

Temperature scaling has the following limits, which are worth knowing:

- One number serves every tag, genre and word. If the model is more overconfident on one kind of text than on
  another, no single temperature fits both. The run log records that the gold v2 development split is more overconfident
  than the open split that the temperature was fitted on.
- Calibration is measured on text like the development split. A different kind of text can shift it.
- The confidence is conditional on the candidate set and on the earlier tags. A confidence of 1 for a word with one
  candidate describes the restriction, not the model.

## Margin and Alternatives

The margin of a token is its confidence minus the probability of its best alternative,
$m = p(y_{\text{best}}) - p(y_{\text{alt}})$. It measures how close the call was. In the example above, NOUN has
confidence 0.58 and VERB has 0.42, so the margin is 0.16: a small margin on a token
whose confidence is not very high is a sign that the tagger had a real second choice. The margin is exact when at least
one alternative is reported, and for a token with one candidate it is 1.

The alternatives show what the competing readings are, with their probabilities, so a consumer can look at them instead
of only discarding a token. The number of alternatives is a setting of the tagger; the confidence and the alternatives
together add up to 1 when all candidates are listed.

## Operating Thresholds

A consumer that acts on a tag needs a rule for when to trust it. The simplest rule is a threshold on the confidence: a
token is answered when its confidence is at least the threshold, and treated as unknown otherwise. The library
recommends two operating points, selected on development data by a rule that was written before the thresholds were
computed.

The mistake that the selection is about is the harmful error, a noun that is tagged as a verb or a verb that is tagged
as a noun. These are the errors that change the meaning of a sentence for a consumer such as a rule checker. The
decisions that are counted are the tokens whose correct tag is a noun or a verb and for which both were candidates. For
a threshold $\theta$ the selection uses two rates:

$$\text{coverage}(\theta) = \frac{A(\theta)}{D}, \qquad \text{harmful rate}(\theta) = 1000 \cdot
\frac{H(\theta)}{A(\theta)}$$

where $D$ is the number of decisions, $A(\theta)$ is the number of them whose confidence is at least $\theta$ (the
answered decisions) and $H(\theta)$ is the number of harmful errors among those. In words, three quantities are used:

- The **coverage** at a threshold is the share of the decisions that are answered.
- The **harmful rate** at a threshold is the number of harmful errors among the answered decisions, per 1,000 answered.
- The **targets** are a limit on the harmful rate and a floor on the coverage.

The rule scans a fixed grid of thresholds from 0.45 up to 0.99 in ascending order and takes the first one that meets
both the limit and the floor on the pooled development decisions. The **strict** point has the harmful-rate limit of 5
in 1,000 and a coverage floor of 60%; the **balanced** point has the limit 10 in 1,000 and a floor of 85%. For the
current embedded model the selected thresholds are 0.90 for strict and 0.75 for balanced. Scanning in ascending order
picks the lowest threshold, and so the highest coverage, that still meets the target.

The figure below shows the selection on the pooled development decisions. Read the upper panel for the harmful rate and
the lower panel for the coverage: each selected threshold is the first point from the left that is at or below its
harmful limit and at or above its coverage floor.

![Selection of the operating thresholds on the pooled development decisions.](figures/operating-thresholds.vl.json){alt="As
the threshold rises over the grid, the harmful errors per 1,000 answered fall steadily and the coverage falls slowly at
first and then faster; the balanced point (diamond) and the strict point (square) are each the first threshold at or
below its harmful limit, a dashed line, and both lie above their coverage floors, also dashed."}

How to read a threshold:

- **A threshold is not an error rate.** A calibrated confidence of 0.90 says that the chosen tag is right with
  probability about 0.90 for tokens at that confidence. The tokens that pass the threshold are more confident than that
  on average, and the harmful rate counts only noun and verb swaps. The two numbers answer different questions.
- **A threshold trades coverage for reliability.** Raising it removes more of the doubtful decisions and answers fewer
  tokens. The tokens below it are not made right; they are only not acted upon.
- **The figures are measurements and have intervals.** The selection was made on development data, and the held-out
  evaluation then measured the same thresholds on other sets. The held-out rate can be above the target. The evaluation
  record has the numbers with their intervals, and they must be quoted from there.
- **The thresholds belong to the model.** Weights that you train or load need their own selection.
- **A confidence of 1 from a single candidate is not a measurement**, and neither is the confidence of a token that a
  hard glossary entry limits to one tag.

Technical text is harder. The evaluation record contains a development-only measurement on tokens of technical
documents, and a technical operating point derived from it. It is published as a measured fact with its caveats and not
as a recommended gate; a confident error on a term that the dictionary knows is better removed with a glossary than
with a higher threshold.
