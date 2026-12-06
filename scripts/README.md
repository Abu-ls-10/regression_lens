# Command-line entry points

Run commands from the repository root. Lab commands use `python3`.
Each Python entry point provides `--help`. Model dependencies and local
artifacts are described in the [reproduction guide](../docs/guides/reproducing.md).

| Task | Commands |
|---|---|
| Setup and verification | `setup.sh`, `setup.ps1`, `sanity_check.py`, `verify_results.sh` |
| Shared evaluation | `score_predictions.py`, `build_diffspot_comparison.py` |
| Dataset and splits | `make_team_split.py`, `diffspot_package.py` and the [generation notebooks](../data/scripts/README.md) |
| DiffSpot preparation and scoring | `diffspot.py`, `diffspot_freeze_single.py`, `diffspot_smoke.py` |
| Shared language stage | `diffspot_kimi.py`, `diffspot_judge.py`, `openrouter.py` |
| DINO experiments | `run_dino_fullpage.py`, `dino_heads.py`, `run_dino_head_experiments.sh`, `run_dinov3_pilot.py` |
| DINO analysis and export | `summarize_dino_experiments.py`, `review_dino_heads.py`, `export_dino_boxes.py`, `report_dino_diffspot.py`, `build_dino_report.py` |
| DINO external inference | `dino_diffspot.py` |
| CLIP-family training | `train_uiclip.py`, `run_all_experiments.sh`, `run_uiclip_experiments.sh`, `run_clip_siglip_experiments.sh` |
| CLIP-family external inference | `uiclip_diffspot_predict.py` |
| FC-Siam export and benchmark | `export_fc_siam_predictions.py`, `fc_siam_diffspot_predict.py`, `fc_siam_diffspot_run.py`, `fc_siam_diffspot_lab.sh` |
| Application artifacts | `prepare_demo_models.py`, `build_demo_fixtures.py`, `build_demo_bundle.py`, `sync_demo_metrics.py` |
| Application verification | `check_demo_parity.py`, `check_demo_shared_gpu.py`, `run_demo_gpu_checks.py`, `check_demo_public.py`, `diagnose_demo_exporters.py` |
| Application packaging | `package_demo_frontend.py`, `package_demo_space.py`, `prepare_demo_space_pilot.py`, `package_demo_gpu.py` |
| Local application and GPU setup | `run_demo_local.py`, `setup_demo_gpu.sh`, `start_demo_kimi_test.sh` |
| Figures | `build_final_report_figures.py`, `plot_fc_siam_results.py`, `plot_model_comparison_overview.py`, `plot_poster_shared_architecture.py`, `plot_uiclip_architecture.py`, `plot_uiclip_findings.py` |
| Lab transfer | `prepare_lab_transfer.ps1` |

`run_all_experiments.sh` runs the CLIP-family experiments. ConvNeXt/SAM2
training is in the [team notebooks](../notebooks/convnext_sam2/README.md).
The existing command paths support earlier workflows and saved instructions.
