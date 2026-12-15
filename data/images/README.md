# QUAKEWISE Image Classification

## Dataset and Licensing

Reference dataset:
StEER - M7.2 Nippes Earthquake, Haiti Field
Assessment Structural Team Dataset (FAST-3269).

Publisher: DesignSafe-CI

DOI: https://doi.org/10.17603/ds2-6ptj-4c37

Reported database license: ODC-BY 1.0
https://opendatacommons.org/licenses/by/1-0/

Attribution to the original data source is required.
Individual photograph rights have not been independently
verified. The provenance of the 25 additional scenario
images also requires further verification.

Raw photographs are therefore not included in this PR.

## Scenario Photographs

The simulation contains 30 synthetic building IDs,
from B001 to B030.

The following files define the image mapping:

- image_manifest.csv
- source_mapping.csv

To reconstruct the image folder:

1. Access the original dataset through the DOI above.
2. Obtain the original photographs where available
   and permitted by the applicable rights.
3. Match original filenames using source_mapping.csv.
4. Rename each photograph according to image_manifest.csv.
5. Place the photographs under:

   data/images/scenario_photos/

Example:

   data/images/scenario_photos/B001.jpg

The DOI is a reference source, not a verified direct
download link for all 30 photographs.

## Model Selection and Evaluation

The selected checkpoint is:

models/resnet18_finetuned.pt

It is the fine-tuned ResNet18 model developed using
the initial 500-image dataset.

Validation results (75 images):

- Accuracy: 0.5067
- Macro-F1: 0.4813

Final holdout results (100 images):

- Accuracy: 0.3500
- Macro-F1: 0.3176
- Macro-Precision: 0.3542
- Macro-Recall: 0.3313
- Severe-class recall: 0.4250

The validation and final holdout results were obtained
on different evaluation sets and should not be treated
as a direct comparison between two different models.

Checkpoint SHA256:

bbfc97c8ee394fe12698dd6124b388e50f8c59b7a3492732c1b2bed20a1b77ea

The repository checkpoint was verified against the
original fine-tuned checkpoint using SHA256.

## Simulation Integration

The prediction CSV uses the following format:

building_id,predicted_damage

Damage classes:

0 = No Visible Damage
1 = Minor
2 = Moderate
3 = Severe or Collapse

Existing predictions are available in:

data/images/image_predictions.csv
data/sensor/image_predictions.csv

The simulation can use the existing prediction CSV
without downloading the original photographs.

To regenerate image predictions from the repository
root after restoring the required photographs:

python3 src/image/predict_damage.py

The scenario is a demonstration, not an independent
evaluation dataset. Some scenario photographs were
selected from previously evaluated images.

The model is a research prototype and must not be used
as a standalone structural safety assessment tool.
