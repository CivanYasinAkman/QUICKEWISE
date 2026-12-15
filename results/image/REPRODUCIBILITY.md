# Final Image Model Reproducibility Report

Verification date: 2026-12-15

## 1. Repository and Checkpoint

Repository:
https://github.com/beyzanurmusul/QUICKEWISE

Original pull request: #9

Originally reviewed commit:
1bb361297148f382b9e21a636679f4e5e69b6bbb

Documentation update:
03a0c93bd052e315525d91c5e0ec1f97d355ab62

Base commit used for reproduction:
ff74b7da3a3ad0836f07bc661bbbc0ff3f6adb8a

Verification branch:
beyza-final-test-verification

Checkpoint:
models/resnet18_finetuned.pt

Checkpoint SHA256:
bbfc97c8ee394fe12698dd6124b388e50f8c59b7a3492732c1b2bed20a1b77ea

The checkpoint matches the original fine-tuned
ResNet18 checkpoint according to SHA256 verification.

No model retraining was performed.

## 2. Dataset Verification

Split file:
results/image/QUAKEWISE_image_splits_1000.csv

Dataset partition:

- Training: 750
- Validation: 75
- Test: 75
- Final holdout: 100

Final holdout verification:

- Unique filenames: 100
- Unique building IDs: 100
- Filename overlap with other splits: 0
- Building ID overlap with other splits: 0
- Missing photographs: 0
- Incorrect relative paths: 0

Class order and sample counts:

| ID | Class | Samples |
|---|---|---:|
| 0 | no_visible_damage | 20 |
| 1 | minor | 20 |
| 2 | moderate | 20 |
| 3 | severe_or_collapse | 40 |

The original 75-image test partition was not used.

## 3. Image Location and Access

Local image root used during verification:

/mnt/c/Users/HP/Desktop/QUAKEWISE_egitim_pilotu_son

Windows equivalent:

C:/Users/HP/Desktop/QUAKEWISE_egitim_pilotu_son

Required directory structure:

    IMAGE_ROOT/
      QUAKEWISE_ek_500/
        images/
          <original_filename>.jpg

Example photograph:

    QUAKEWISE_ek_500/images/02e15a8c-066f-4063-9db3-6d729bbcd498.jpg

The exact 100 filenames and relative paths are
available in the split CSV.

Team members must restore the original photographs
under an equivalent directory structure.

All 100 files were available on the verification
computer. An independently verified download source
for all 100 photographs is not yet available.

Image access and redistribution must respect the
applicable rights and source requirements.

## 4. Execution Environment

- Python: 3.8.10
- PyTorch: 2.4.1+cu121
- Torchvision: 0.19.1+cu121
- Operating environment: WSL Ubuntu
- Available GPU: NVIDIA GeForce MX250
- CUDA available: Yes
- Verification inference device: CPU

The verification script uses the checkpoint class
order, ResNet18 architecture, stored weights and
the torchvision pretrained-weight transformations.

## 5. Reproduction Command

Run from the repository root:

    python3 -m src.image.evaluate_final_holdout \
      --image-root "/mnt/c/Users/HP/Desktop/QUAKEWISE_egitim_pilotu_son" \
      --out final-holdout-output

For another computer, replace --image-root with
the parent directory of QUAKEWISE_ek_500.

## 6. Metric Comparison

| Metric | Published | Reproduced |
|---|---:|---:|
| Test samples | 100 | 100 |
| Correct predictions | 35 | 35 |
| Accuracy | 0.35 | 0.35 |
| Macro-F1 | 0.3176498970142234 | 0.3176498970142234 |
| Macro recall | 0.33125 | 0.33125 |
| Macro precision | 0.3541856060606061 | 0.3541856060606061 |
| Severe recall | 0.425 | 0.425 |

All reported metrics matched.

## 7. Confusion Matrix

Rows represent actual classes and columns represent
predicted classes, using the class order in Section 2.

    [[7, 3, 7, 3],
     [6, 1, 12, 1],
     [2, 4, 10, 4],
     [1, 3, 19, 17]]

All 16 cells matched the published confusion matrix.

## 8. Row-Level Prediction Verification

Predictions were matched using filename and building_id.

- Published prediction rows: 100
- Reproduced prediction rows: 100
- Matched records: 100
- Unmatched records: 0
- Actual label mismatches: 0
- Predicted label mismatches: 0
- Maximum absolute confidence difference:
  8.940696715753482e-07
- Mean absolute confidence difference:
  2.238154411310367e-07
- Absolute numerical tolerance: 0.00001
- Confidence differences exceeding tolerance: 0

Minor confidence differences are consistent with
floating-point numerical variation.

All predicted class labels matched exactly.

## 9. Reproduced Output Files

The verification outputs were generated separately:

- final-holdout-output/final_predictions.csv
- final-holdout-output/final_confusion_matrix.csv
- final-holdout-output/final_metrics.json

The published results under results/image/
were not overwritten.

## 10. Licensing

Reference dataset:
StEER Haiti FAST-3269

DOI:
https://doi.org/10.17603/ds2-6ptj-4c37

Reported database license:
Open Data Commons Attribution License 1.0 (ODC-BY)

License text:
https://opendatacommons.org/licenses/by/1-0/

Database attribution is required.

Individual photograph rights and complete image
provenance remain unverified.

The database license does not automatically establish
permission to redistribute every individual photograph.

Raw photographs are excluded from this submission.
Team sharing and public redistribution permissions
require further verification.

## 11. Conclusion

The final 100-image holdout evaluation was
successfully reproduced on the local computer.

All published metrics, confusion matrix entries,
actual labels and predicted labels matched.

All confidence differences were within the specified
numerical tolerance.

This confirms reproducibility of the reported
evaluation, not high classification accuracy.

Independent reproduction by another team member
still requires access to the original photographs.

No simulation modules, sensor algorithms or KPI
files were modified as part of this verification.
