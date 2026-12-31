# What the two photographs tell us

The [OPenn catalogue](https://openn.library.upenn.edu/Data/0002/html/mscodex1102.html) pairs the front and back of each leaf in Penn Ms. Codex 1102. The [TEI](https://openn.library.upenn.edu/Data/0002/mscodex1102/data/mscodex1102_TEI.xml) lists the same identifications. OPenn marks the photographs public domain and the catalogue description CC BY 4.0. See NOTICE.

## Scored quantity

Only one directed sequence of 16 leaf IDs is graded. With the true IDs supplied, random ordering has probability 1/16! of success. The visible strips come from one consecutive run of leaves. Grouping, offsets and orientation help link each back to the following front. All placement counts, reflection codes and 42 px diagnostics below concern the internal reconstruction only. No per-strip condition enters the judge. The [historical replay](history/README.md) drops all geometry from two earlier answers. Both sequences are correct.

## Reproduce the materials

Save the catalogue as mscodex1102.html, the TEI as mscodex1102_TEI.xml and all 32 JPEGs listed in records.csv in one directory. Append each file name to `https://openn.library.upenn.edu/Data/0002/mscodex1102/data/web/`. From the task root, using NumPy, OpenCV and SciPy, run the following commands with an empty rebuild destination.

```sh
python authoring/rebuild.py /path/to/archive /tmp/rebuilt
diff tests/gt.json /tmp/rebuilt/tests/gt.json
python authoring/source_check.py /path/to/archive
python authoring/evidence.py > /tmp/diagnostics.json
python authoring/controls.py > /tmp/controls.csv
python authoring/sequence.py > /tmp/sequence.json
```

The sample is the complete run of first-work folios 20–35, modern foliation 24–39. Earlier studies used 26 leaves and a preliminary fixed-pitch version. The earlier irregular version used these same 128 crops but supplied one upright reference per leaf and permitted half-turns only. Two sessions recovered all 128 placements on that version. This revision retains every original rectangle. It removes the references, remixes the strips and allows independent horizontal and vertical reflections, as when looking at transparent reproductions from either side. These transformations are applied to the real photographs digitally. All selection and transformation parameters are in freeze.json. The search was developed on this fixed collection.

The older random draws in rebuild.py preserve the crop coordinates. New identities and mountings are sampled separately. Sampling four sorted starts on a contracted interval and adding 107 times rank gives a minimum start separation of 108 pixels. The measured gaps range from 28 to 509 pixels on the front and 25 to 215 on the back. The catalogue, recorded rectangles and reflections determine the answer. The source checker recomputes it independently from the TEI and boxes.csv and verifies every published pixel against its source JPEG.

## Solving without reference strips

The solver masks ink and its edges, subtracts the local paper tone and compares residual marks with a blurred ink layer from the other face. It mirrors the back horizontally to compare both faces in front view. Faint marks may include transferred ink or adjacent leaves as well as transmission.

For each of 64 × 64 pairs and four relative reflections it keeps six response peaks on a three-pixel grid. A front moves right when its crossings with the same back move left. A lower front moves those crossings down the back. Two distinct backs predicting the same translation and parity support grouping the fronts. The algorithm chooses provisional groups, fits all backs jointly, then searches the full translation maps for uncertain front strips. If two placements conflict, it explores both exclusions in order of the best remaining assignment score.

A simultaneous reflection of both faces is unobservable in this geometry. The smallest H ID defines a reproducible coordinate system for each leaf. The flip needed for a strip is its mounting code XOR the key's mounting code. The corresponding coordinate signs change on both faces. The half-width tolerance preserves overlap along each axis and accommodates photographic tilt, paper bending and three-pixel sampling. Even opposing 42-pixel errors cannot reverse the order of two actual cuts.

## A misleading neighbor

See alternatives_H in diagnostics.json. H006 scores 0.800 when placed at y = 282 in the provisional H009 group, above 0.688 at its genuine location. But H040 already occupies y = 330. The proposed separation of 48 pixels is smaller than the 84-pixel strip itself. The constrained fit restores H055 to this group. These leaves are neighboring folios 25 and 26. The reported intermediate coordinates use the provisional reference strip, before conversion to the final key.

Without spacing, two pieces change groups, also changing the canonical framing of both leaves. With spacing, all 128 placements agree within the internal diagnostic tolerance. Median absolute errors in x and y are 1 and 2 pixels and maximum errors are 26 and 24. Reoptimizing after forbidding each selected leaf assignment or reflection gives minimum score losses of 0.001975 on H and 0.060866 on V. These margins hold for the final fixed candidate matrices. They do not certify uniqueness over every possible optical model. The minimum H margin is small.

The diagnostics list strip numbers without prefixes within each face. Each margin row gives ID, loss when forbidding the whole pairing and loss when forbidding only its selected reflection. Each crossing gives V number, horizontal and vertical crossing coordinates in the provisional front view and local score. Recovery counts give memberships by best overlap per group, exact slots with reflection and complete placements. Two of eight dense-response caps, 0.19 and the reference 0.20, recover all records. All outcomes are retained.

## Which leaves faced each other?

A false signal during grouping can be evidence of a different relationship. The back of leaf 25 faced the front of leaf 26. Marks common to these faces can help reconstruct the binding. The catalogue fixes the target order independently of the strength or physical origin of these marks. A single ink match does not establish how it got there.

For each proposed adjacency, compare all 16 crossings of the recovered front and preceding back. Test four relative orientations. A single translation must explain the whole pair of faces. To allow curvature, take a small local maximum around each predicted crossing. Score the peak of their summed response above its spatial mean. Use one dummy leaf for the two open ends, solve the directed assignment and check that removing the dummy gives a single path. An assignment can in general fragment into cycles.

[The radius experiment](sequence.json) uses only submitted images for reconstruction and reads the target afterwards. It requires about 3.5 GB for the correlation array. At zero local adjustment, the path has 13/15 correct links. At one and two three-pixel steps it recovers all 15 links. At three steps the assignment has only 12 correct links and splits into cycles. At the reference two steps the best competing assignment loses 0.005037 in summed score. This is a small margin, conditional on the recovered geometry and response function. Radius choices and the use of facing-page evidence were developed with access to the catalogue.

## Controls and limitations

The previous shortcut used local contrast enhancement, independent correlation maxima and repeated assignment. This revision of that control estimates provisional groups by similarity of their back-match profiles and tries all four reflection states. A separate optimistic comparison gives the baseline the sixteen correct key IDs. In controls.csv, memberships are aligned by maximum total overlap. Other counts use the required canonical keys. Refinements from the same setting are dependent.

One of 16 CLAHE settings recovers all 128 placements without supplied keys (clip 20 with 16 × 16 tiles). These controls stop before reconstructing the sequence. Another reaches 127/128 complete records. This is a shortcut risk even though it requires reconstructing the missing groups, relative orientations and geometry. Gray intensity, high-pass, thresholding, JPEG recompression residuals at two qualities, names, file sizes and independent peaks of the ink fields all fail. The prompt and image files contain no auxiliary position tables. The answer never requests strip positions.

Unlike [#498](https://github.com/vision-last-exam/vision-last-exam/pull/498) there are no mating edges. [#511](https://github.com/vision-last-exam/vision-last-exam/pull/511) concerns reading superimposed receipts. The two stages here require telling marks on the same leaf from those on its neighbors.

## Current offline evaluation

[Two independent attempts on this instruction](pilot/README.md) include raw responses, scores, diagnostics and a replay script.
